import React from 'react';
import './EventList.css';

const EventList = ({ events, currentTime, onEventClick }) => {
  const formatTimestamp = (ms) => {
    const totalSeconds = Math.floor(ms / 1000);
    const minutes = Math.floor(totalSeconds / 60);
    const seconds = totalSeconds % 60;
    const milliseconds = ms % 1000;
    return `${minutes}:${seconds.toString().padStart(2, '0')}.${milliseconds.toString().padStart(3, '0')}`;
  };

  const getEventIcon = (type) => {
    const icons = {
      VOLTAGE_SAG: '⚡',
      HARD_BRAKE: '◉',
      ENGINE_STALL: '⊘',
      RPM_REDLINE: '↑',
      RAPID_STEERING: '↺'
    };
    return icons[type] || '●';
  };

  const getSeverityClass = (severity) => {
    const classes = {
      CRITICAL: 'severity-critical',
      HIGH: 'severity-high',
      MEDIUM: 'severity-medium',
      WARNING: 'severity-warning'
    };
    return classes[severity] || 'severity-warning';
  };

  const isEventActive = (event) => {
    return currentTime >= event.timestamp && currentTime <= (event.end_timestamp || event.timestamp);
  };

  if (!events?.length) {
    return (
      <div className="event-list">
        <div className="event-list-header">
          <h3 className="event-list-title">Critical Events</h3>
        </div>
        <div className="event-list-empty">
          <span className="empty-icon">✓</span>
          <p>No critical events detected</p>
        </div>
      </div>
    );
  }

  return (
    <div className="event-list">
      <div className="event-list-header">
        <h3 className="event-list-title">Critical Events</h3>
        <span className="event-count">{events.length} events</span>
      </div>

      <div className="event-list-content">
        {events.map((event, index) => (
          <div
            key={index}
            className={`event-item ${isEventActive(event) ? 'active' : ''}`}
            onClick={() => onEventClick(event)}
            style={{ animationDelay: `${index * 30}ms` }}
          >
            <div className={`event-icon ${event.type.toLowerCase().replace('_', '-')}`}>
              {getEventIcon(event.type)}
            </div>

            <div className="event-content">
              <div className="event-header">
                <span className="event-type">{event.type.replace(/_/g, ' ')}</span>
                <span className={`event-severity ${getSeverityClass(event.severity)}`}>
                  {event.severity}
                </span>
              </div>
              
              <p className="event-description">{event.description}</p>
              
              <div className="event-details">
                {event.details && Object.entries(event.details).slice(0, 3).map(([key, value]) => (
                  <span key={key} className="detail-item">
                    <span className="detail-label">{key.replace(/_/g, ' ')}:</span>
                    <span className="detail-value mono">
                      {typeof value === 'number' ? value.toLocaleString() : value}
                    </span>
                  </span>
                ))}
              </div>
            </div>

            <div className="event-time">
              <span className="time-value mono">{formatTimestamp(event.timestamp)}</span>
              <span className="time-label">timestamp</span>
            </div>

            <div className="event-action">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M9 18l6-6-6-6"/>
              </svg>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default EventList;
