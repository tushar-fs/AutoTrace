import React, { useState, useEffect, useMemo, useCallback } from 'react';
import TelemetryChart from './TelemetryChart';
import MapView from './MapView';
import EventList from './EventList';
import PlayerControls from './PlayerControls';
import './Dashboard.css';

const Dashboard = ({ sessionData, onBack, loading }) => {
  const [currentTime, setCurrentTime] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [playbackSpeed, setPlaybackSpeed] = useState(1);

  // Calculate time range from telemetry data
  const timeRange = useMemo(() => {
    if (!sessionData?.telemetry?.length) return { min: 0, max: 0 };
    const timestamps = sessionData.telemetry.map(t => t.timestamp);
    return {
      min: Math.min(...timestamps),
      max: Math.max(...timestamps)
    };
  }, [sessionData]);

  // Initialize current time to start
  useEffect(() => {
    if (timeRange.min > 0) {
      setCurrentTime(timeRange.min);
    }
  }, [timeRange.min]);

  // Playback timer
  useEffect(() => {
    if (!isPlaying) return;

    const interval = setInterval(() => {
      setCurrentTime(prev => {
        const next = prev + (20 * playbackSpeed); // 20ms per tick (50Hz)
        if (next >= timeRange.max) {
          setIsPlaying(false);
          return timeRange.max;
        }
        return next;
      });
    }, 20);

    return () => clearInterval(interval);
  }, [isPlaying, playbackSpeed, timeRange.max]);

  // Get current data point based on time
  const currentDataIndex = useMemo(() => {
    if (!sessionData?.telemetry?.length) return 0;
    return sessionData.telemetry.findIndex(t => t.timestamp >= currentTime) || 0;
  }, [sessionData, currentTime]);

  const currentData = useMemo(() => {
    if (!sessionData?.telemetry?.length) return null;
    return sessionData.telemetry[currentDataIndex];
  }, [sessionData, currentDataIndex]);

  const handleTimeChange = useCallback((newTime) => {
    setCurrentTime(newTime);
  }, []);

  const handleEventClick = useCallback((event) => {
    setCurrentTime(event.timestamp);
    setIsPlaying(false);
  }, []);

  const handlePlayPause = useCallback(() => {
    if (currentTime >= timeRange.max) {
      setCurrentTime(timeRange.min);
    }
    setIsPlaying(prev => !prev);
  }, [currentTime, timeRange]);

  if (loading) {
    return (
      <div className="dashboard-loading">
        <div className="loading-spinner"></div>
        <p>Loading session data...</p>
      </div>
    );
  }

  if (!sessionData) {
    return (
      <div className="dashboard-error">
        <p>No session data available</p>
        <button className="btn btn-primary" onClick={onBack}>
          Back to Sessions
        </button>
      </div>
    );
  }

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <button className="btn btn-secondary back-btn" onClick={onBack}>
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M19 12H5M12 19l-7-7 7-7"/>
          </svg>
          Back
        </button>
        
        <div className="session-info">
          <h2 className="session-title">Session {sessionData.id}</h2>
          <div className="session-meta">
            <span className="meta-item">
              <span className="meta-label">VIN:</span>
              <span className="meta-value mono">{sessionData.vin}</span>
            </span>
            <span className="meta-divider">|</span>
            <span className="meta-item">
              <span className="meta-label">Duration:</span>
              <span className="meta-value">{(sessionData.duration_ms / 1000 / 60).toFixed(1)} min</span>
            </span>
            <span className="meta-divider">|</span>
            <span className="meta-item">
              <span className="meta-label">Records:</span>
              <span className="meta-value">{sessionData.record_count?.toLocaleString()}</span>
            </span>
          </div>
        </div>

        <div className="current-values">
          {currentData && (
            <>
              <div className="value-display">
                <span className="value-number">{currentData.speed_mph?.toFixed(0) || 0}</span>
                <span className="value-unit">MPH</span>
              </div>
              <div className="value-display">
                <span className="value-number">{currentData.rpm?.toFixed(0) || 0}</span>
                <span className="value-unit">RPM</span>
              </div>
              <div className={`value-display ${currentData.battery_voltage_v < 11.5 ? 'warning' : ''}`}>
                <span className="value-number">{currentData.battery_voltage_v?.toFixed(1) || 0}</span>
                <span className="value-unit">V</span>
              </div>
            </>
          )}
        </div>
      </div>

      <PlayerControls
        currentTime={currentTime}
        minTime={timeRange.min}
        maxTime={timeRange.max}
        isPlaying={isPlaying}
        playbackSpeed={playbackSpeed}
        onTimeChange={handleTimeChange}
        onPlayPause={handlePlayPause}
        onSpeedChange={setPlaybackSpeed}
      />

      <div className="dashboard-grid">
        <div className="chart-section">
          <TelemetryChart
            data={sessionData.telemetry}
            currentTime={currentTime}
            events={sessionData.critical_events}
          />
        </div>

        <div className="map-section">
          <MapView
            data={sessionData.telemetry}
            currentIndex={currentDataIndex}
            events={sessionData.critical_events}
          />
        </div>

        <div className="events-section">
          <EventList
            events={sessionData.critical_events}
            currentTime={currentTime}
            onEventClick={handleEventClick}
          />
        </div>
      </div>

      <div className="summary-section">
        <div className="summary-card">
          <h3>Analysis Summary</h3>
          <div className="summary-stats">
            <div className="summary-stat">
              <span className="summary-value">{sessionData.summary?.total_critical_events || 0}</span>
              <span className="summary-label">Critical Events</span>
            </div>
            <div className="summary-stat">
              <span className="summary-value">{sessionData.summary?.total_warnings || 0}</span>
              <span className="summary-label">Warnings</span>
            </div>
            <div className="summary-stat">
              <span className="summary-value">{sessionData.summary?.statistics?.speed?.max || 0}</span>
              <span className="summary-label">Max Speed (mph)</span>
            </div>
            <div className="summary-stat">
              <span className="summary-value">{sessionData.summary?.statistics?.voltage?.min || 0}</span>
              <span className="summary-label">Min Voltage (V)</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
