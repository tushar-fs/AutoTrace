# AutoDiag - Remote Vehicle Diagnostic Portal

A Tesla-inspired vehicle diagnostic system that ingests raw telemetry data (simulating EDR/Black Box), detects hardware and safety anomalies, and visualizes data for root-cause analysis.

![AutoDiag Dashboard](docs/dashboard-preview.png)

## 🚀 Features

- **Telemetry Ingestion**: Upload CSV/JSON vehicle data logs
- **Anomaly Detection**: Automatic detection of:
  - Voltage sag events (battery/charging issues)
  - Hard braking incidents
  - RPM anomalies (stalling, redline)
  - Rapid steering (evasive maneuvers)
- **Interactive Dashboard**:
  - Real-time synchronized playback controls
  - Multi-line telemetry charts (Speed, RPM, Voltage)
  - GPS path visualization on dark-themed map
  - Clickable event timeline
- **RBAC Privacy Controls**: Role-based data masking for auditors

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Python 3.11, Flask |
| Frontend | React 18, Recharts, Leaflet |
| Data Processing | Pandas, NumPy |
| Containerization | Docker, Docker Compose |

## 📁 Project Structure

```
AutoDiag/
├── backend/
│   ├── app.py                 # Flask API server
│   ├── services/
│   │   ├── analyzer.py        # Diagnostic engine
│   │   └── privacy.py         # RBAC & anonymization
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/        # React components
│   │   ├── hooks/             # Custom hooks
│   │   └── styles/            # CSS styles
│   ├── package.json
│   └── Dockerfile
├── scripts/
│   └── generate_telemetry.py  # Mock data generator
├── data/                      # Generated telemetry files
├── docker-compose.yml
└── README.md
```

## 🚦 Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)
- Node.js 20+ (for local development)

### Option 1: Docker Compose (Recommended)

```bash
# Clone and navigate to project
cd AutoDiag

# Start all services
docker-compose up --build

# Access the application
# Frontend: http://localhost:3000
# Backend API: http://localhost:5000
```

### Option 2: Local Development

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
python app.py
```

**Frontend:**
```bash
cd frontend
npm install
npm start
```

### Generate Test Data

```bash
# Generate 10-minute telemetry file with faults
python scripts/generate_telemetry.py --output data/test_drive.csv

# Generate JSON format
python scripts/generate_telemetry.py --output data/test_drive.json --format json

# Custom duration (5 minutes)
python scripts/generate_telemetry.py --duration 300 --output data/short_drive.csv
```

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/upload` | Upload telemetry file (CSV/JSON) |
| GET | `/sessions` | List all drive sessions |
| GET | `/session/<id>` | Get full session telemetry |
| GET | `/session/<id>/events` | Get critical events only |

### Authentication Headers

- `X-User-Role: technician` - Full data access
- `X-User-Role: auditor` - Anonymized data (hashed VIN, rounded GPS)

## 📊 Data Format

### Telemetry Fields

| Field | Type | Description |
|-------|------|-------------|
| timestamp | int | Milliseconds since start |
| vin | string | Vehicle Identification Number |
| speed_mph | float | Vehicle speed in MPH |
| brake_pressure_bar | float | Brake system pressure |
| steering_angle_deg | float | Steering wheel angle |
| battery_voltage_v | float | 12V battery voltage |
| gps_lat | float | GPS latitude |
| gps_long | float | GPS longitude |
| rpm | float | Engine/motor RPM |

### Detected Event Types

| Type | Severity | Description |
|------|----------|-------------|
| VOLTAGE_SAG | HIGH/CRITICAL | Battery voltage below 11.5V |
| HARD_BRAKE | MEDIUM/HIGH | Brake pressure >80 bar with >0.8g decel |
| ENGINE_STALL | HIGH | RPM drop while in motion |
| RPM_REDLINE | WARNING | Sustained >6500 RPM |
| RAPID_STEERING | WARNING | Steering rate >300°/s |

## 🔒 Privacy & RBAC

The system implements role-based access control:

- **Technician Role**: Full access to all data
- **Auditor Role**: 
  - VIN is hashed (SHA-256, first 8 chars)
  - GPS coordinates rounded to 2 decimal places (~1km precision)

## 🧪 Testing

```bash
# Generate test data
python scripts/generate_telemetry.py -o data/test.csv

# Upload via curl
curl -X POST -F "file=@data/test.csv" http://localhost:5000/upload

# List sessions
curl http://localhost:5000/sessions -H "X-User-Role: technician"

# Get session as auditor (anonymized)
curl http://localhost:5000/session/abc123 -H "X-User-Role: auditor"
```

## 📜 License

MIT License - See LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

Built with ❤️ for vehicle diagnostics
