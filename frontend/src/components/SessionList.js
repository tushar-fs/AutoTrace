import React from 'react';
import './SessionList.css';

const SessionList = ({ sessions, onSessionSelect, loading }) => {
  const formatDuration = (ms) => {
    if (!ms) return '0:00';
    const totalSeconds = Math.floor(ms / 1000);
    const minutes = Math.floor(totalSeconds / 60);
    const seconds = totalSeconds % 60;
    return `${minutes}:${seconds.toString().padStart(2, '0')}`;
  };

  const formatDate = (isoString) => {
    const date = new Date(isoString);
    return date.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  if (sessions.length === 0) {
    return (
      <div className="session-list-empty">
        <div className="empty-icon">◇</div>
        <h3>No Sessions Found</h3>
        <p>Upload telemetry data to begin diagnostic analysis</p>
      </div>
    );
  }

  return (
    <div className="session-list-container">
      <div className="session-list-header">
        <h2 className="section-title">Drive Sessions</h2>
        <span className="session-count">{sessions.length} sessions</span>
      </div>

      <div className="session-grid">
        {sessions.map((session, index) => (
          <div
            key={session.id}
            className="session-card"
            onClick={() => onSessionSelect(session.id)}
            style={{ animationDelay: `${index * 50}ms` }}
          >
            <div className="session-card-header">
              <span className="session-id mono">{session.id}</span>
              <span className="session-date">{formatDate(session.upload_time)}</span>
            </div>

            <div className="session-vin">
              <span className="vin-label">VIN</span>
              <span className="vin-value mono">{session.vin}</span>
            </div>

            <div className="session-stats">
              <div className="stat">
                <span className="stat-value">{formatDuration(session.duration_ms)}</span>
                <span className="stat-label">Duration</span>
              </div>
              <div className="stat">
                <span className="stat-value">{session.record_count.toLocaleString()}</span>
                <span className="stat-label">Records</span>
              </div>
              <div className="stat">
                <span className={`stat-value ${session.critical_events_count > 0 ? 'has-events' : ''}`}>
                  {session.critical_events_count}
                </span>
                <span className="stat-label">Events</span>
              </div>
            </div>

            <div className="session-flags">
              {session.has_voltage_sag && (
                <span className="flag flag-voltage">⚡ Voltage</span>
              )}
              {session.has_hard_brake && (
                <span className="flag flag-brake">◉ Hard Brake</span>
              )}
              {!session.has_voltage_sag && !session.has_hard_brake && (
                <span className="flag flag-clear">✓ Clear</span>
              )}
            </div>

            <div className="session-card-footer">
              <span className="view-link">
                View Analysis
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M5 12h14M12 5l7 7-7 7"/>
                </svg>
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default SessionList;
