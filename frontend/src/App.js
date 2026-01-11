import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import Dashboard from './components/Dashboard';
import SessionList from './components/SessionList';
import FileUpload from './components/FileUpload';
import './styles/App.css';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000';

function App() {
  const [sessions, setSessions] = useState([]);
  const [selectedSession, setSelectedSession] = useState(null);
  const [sessionData, setSessionData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [userRole, setUserRole] = useState('technician');

  const fetchSessions = useCallback(async () => {
    try {
      const response = await axios.get(`${API_URL}/sessions`, {
        headers: { 'X-User-Role': userRole }
      });
      setSessions(response.data.sessions);
    } catch (err) {
      console.error('Failed to fetch sessions:', err);
    }
  }, [userRole]);

  useEffect(() => {
    fetchSessions();
  }, [fetchSessions]);

  const handleSessionSelect = async (sessionId) => {
    setLoading(true);
    setError(null);
    try {
      const response = await axios.get(`${API_URL}/session/${sessionId}`, {
        headers: { 'X-User-Role': userRole }
      });
      setSelectedSession(sessionId);
      setSessionData(response.data);
    } catch (err) {
      setError('Failed to load session data');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleUploadSuccess = (result) => {
    fetchSessions();
    if (result.session_id) {
      handleSessionSelect(result.session_id);
    }
  };

  const handleBackToList = () => {
    setSelectedSession(null);
    setSessionData(null);
  };

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-left">
          <div className="logo">
            <span className="logo-icon">◈</span>
            <span className="logo-text">AutoDiag</span>
          </div>
          <span className="header-subtitle">Remote Vehicle Diagnostic Portal</span>
        </div>
        <div className="header-right">
          <div className="role-selector">
            <label>Access Level:</label>
            <select 
              value={userRole} 
              onChange={(e) => setUserRole(e.target.value)}
              className="role-select"
            >
              <option value="technician">Technician</option>
              <option value="auditor">Auditor</option>
            </select>
          </div>
          <div className="status-indicator">
            <span className="status-dot"></span>
            <span>System Online</span>
          </div>
        </div>
      </header>

      <main className="app-main">
        {error && (
          <div className="error-banner">
            {error}
            <button onClick={() => setError(null)}>×</button>
          </div>
        )}

        {!selectedSession ? (
          <div className="session-view">
            <FileUpload 
              apiUrl={API_URL} 
              onUploadSuccess={handleUploadSuccess} 
            />
            <SessionList 
              sessions={sessions}
              onSessionSelect={handleSessionSelect}
              loading={loading}
            />
          </div>
        ) : (
          <Dashboard 
            sessionData={sessionData}
            onBack={handleBackToList}
            loading={loading}
          />
        )}
      </main>

      <footer className="app-footer">
        <span>AutoDiag v0.1.0</span>
        <span>|</span>
        <span>Diagnostic Data Classification: INTERNAL</span>
      </footer>
    </div>
  );
}

export default App;
