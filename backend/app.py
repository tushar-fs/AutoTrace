"""
AutoDiag Backend - Flask API Server
Remote Vehicle Diagnostic Portal
"""
import os
import uuid
import json
from datetime import datetime
from functools import wraps
from flask import Flask, request, jsonify, g
from flask_cors import CORS
import pandas as pd

from services.analyzer import DiagnosticEngine
from services.privacy import hash_vin, anonymize_gps

app = Flask(__name__)
CORS(app, origins=["http://localhost:3000"])

# Configuration
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
DATA_FOLDER = os.path.join(os.path.dirname(__file__), 'data')
ALLOWED_EXTENSIONS = {'csv', 'json'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(DATA_FOLDER, exist_ok=True)

# In-memory session storage (would be a database in production)
sessions_db = {}


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_user_role():
    """Extract user role from request headers (simulated auth)"""
    return request.headers.get('X-User-Role', 'technician')


def requires_role(allowed_roles):
    """
    RBAC Decorator - Controls access based on user role
    Roles: 'technician' (full access), 'auditor' (anonymized data)
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            role = get_user_role()
            if role not in allowed_roles:
                return jsonify({
                    'error': 'Unauthorized',
                    'message': f'Role "{role}" is not authorized for this endpoint'
                }), 403
            g.user_role = role
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def apply_privacy_filters(data, role):
    """
    Apply privacy filters based on user role
    - technician: Full data access
    - auditor: Hashed VIN, rounded GPS coordinates
    """
    if role == 'auditor':
        if isinstance(data, list):
            for record in data:
                if 'vin' in record:
                    record['vin'] = hash_vin(record['vin'])
                if 'gps_lat' in record:
                    record['gps_lat'] = anonymize_gps(record['gps_lat'])
                if 'gps_long' in record:
                    record['gps_long'] = anonymize_gps(record['gps_long'])
        elif isinstance(data, dict):
            if 'vin' in data:
                data['vin'] = hash_vin(data['vin'])
            if 'telemetry' in data:
                for record in data['telemetry']:
                    if 'gps_lat' in record:
                        record['gps_lat'] = anonymize_gps(record['gps_lat'])
                    if 'gps_long' in record:
                        record['gps_long'] = anonymize_gps(record['gps_long'])
    return data


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'AutoDiag Backend',
        'timestamp': datetime.utcnow().isoformat()
    })


@app.route('/upload', methods=['POST'])
def upload_telemetry():
    """
    POST /upload
    Accept CSV/JSON telemetry log file and process it
    """
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Allowed: CSV, JSON'}), 400
    
    try:
        # Generate unique session ID
        session_id = str(uuid.uuid4())[:8]
        
        # Read file based on extension
        file_ext = file.filename.rsplit('.', 1)[1].lower()
        
        if file_ext == 'csv':
            df = pd.read_csv(file)
        else:  # json
            df = pd.read_json(file)
        
        # Save raw file
        filename = f"{session_id}.{file_ext}"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        df.to_csv(filepath, index=False)
        
        # Run diagnostic analysis
        engine = DiagnosticEngine(df)
        analysis_results = engine.analyze()
        
        # Extract VIN from first record
        vin = df['vin'].iloc[0] if 'vin' in df.columns else 'UNKNOWN'
        
        # Store session metadata
        session_data = {
            'id': session_id,
            'vin': vin,
            'filename': filename,
            'filepath': filepath,
            'upload_time': datetime.utcnow().isoformat(),
            'record_count': len(df),
            'duration_ms': int(df['timestamp'].max() - df['timestamp'].min()) if 'timestamp' in df.columns else 0,
            'critical_events': analysis_results['critical_events'],
            'summary': analysis_results['summary']
        }
        
        sessions_db[session_id] = session_data
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'message': 'Telemetry uploaded and analyzed successfully',
            'summary': analysis_results['summary'],
            'critical_events_count': len(analysis_results['critical_events'])
        }), 201
        
    except Exception as e:
        return jsonify({'error': f'Processing failed: {str(e)}'}), 500


@app.route('/sessions', methods=['GET'])
@requires_role(['technician', 'auditor'])
def list_sessions():
    """
    GET /sessions
    List all uploaded drive sessions
    """
    sessions_list = []
    
    for session_id, session in sessions_db.items():
        session_summary = {
            'id': session['id'],
            'vin': session['vin'],
            'upload_time': session['upload_time'],
            'record_count': session['record_count'],
            'duration_ms': session['duration_ms'],
            'critical_events_count': len(session['critical_events']),
            'has_voltage_sag': any(e['type'] == 'VOLTAGE_SAG' for e in session['critical_events']),
            'has_hard_brake': any(e['type'] == 'HARD_BRAKE' for e in session['critical_events'])
        }
        sessions_list.append(session_summary)
    
    # Apply privacy filters
    sessions_list = apply_privacy_filters(sessions_list, g.user_role)
    
    return jsonify({
        'sessions': sessions_list,
        'total': len(sessions_list)
    })


@app.route('/session/<session_id>', methods=['GET'])
@requires_role(['technician', 'auditor'])
def get_session(session_id):
    """
    GET /session/<id>
    Retrieve full telemetry and analysis for a session
    """
    if session_id not in sessions_db:
        return jsonify({'error': 'Session not found'}), 404
    
    session = sessions_db[session_id]
    
    try:
        # Load telemetry data
        df = pd.read_csv(session['filepath'])
        telemetry = df.to_dict(orient='records')
        
        response_data = {
            'id': session['id'],
            'vin': session['vin'],
            'upload_time': session['upload_time'],
            'duration_ms': session['duration_ms'],
            'record_count': session['record_count'],
            'telemetry': telemetry,
            'critical_events': session['critical_events'],
            'summary': session['summary']
        }
        
        # Apply privacy filters based on role
        response_data = apply_privacy_filters(response_data, g.user_role)
        
        return jsonify(response_data)
        
    except Exception as e:
        return jsonify({'error': f'Failed to load session data: {str(e)}'}), 500


@app.route('/session/<session_id>/events', methods=['GET'])
@requires_role(['technician', 'auditor'])
def get_session_events(session_id):
    """
    GET /session/<id>/events
    Retrieve only critical events for a session
    """
    if session_id not in sessions_db:
        return jsonify({'error': 'Session not found'}), 404
    
    session = sessions_db[session_id]
    
    return jsonify({
        'session_id': session_id,
        'critical_events': session['critical_events'],
        'total': len(session['critical_events'])
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
