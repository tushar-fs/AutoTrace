import React from 'react';
import './PlayerControls.css';

const PlayerControls = ({
  currentTime,
  minTime,
  maxTime,
  isPlaying,
  playbackSpeed,
  onTimeChange,
  onPlayPause,
  onSpeedChange
}) => {
  const duration = maxTime - minTime;
  const progress = duration > 0 ? ((currentTime - minTime) / duration) * 100 : 0;

  const formatTime = (ms) => {
    const totalSeconds = Math.floor((ms - minTime) / 1000);
    const minutes = Math.floor(totalSeconds / 60);
    const seconds = totalSeconds % 60;
    return `${minutes}:${seconds.toString().padStart(2, '0')}`;
  };

  const handleSliderChange = (e) => {
    const value = parseFloat(e.target.value);
    const newTime = minTime + (value / 100) * duration;
    onTimeChange(newTime);
  };

  const handleSkip = (direction) => {
    const skipAmount = 5000; // 5 seconds
    const newTime = direction === 'forward'
      ? Math.min(currentTime + skipAmount, maxTime)
      : Math.max(currentTime - skipAmount, minTime);
    onTimeChange(newTime);
  };

  const speedOptions = [0.25, 0.5, 1, 2, 4, 8];

  return (
    <div className="player-controls">
      <div className="controls-left">
        {/* Skip backward */}
        <button 
          className="control-btn" 
          onClick={() => handleSkip('backward')}
          title="Skip backward 5s"
        >
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polygon points="11 19 2 12 11 5 11 19" fill="currentColor"/>
            <polygon points="22 19 13 12 22 5 22 19" fill="currentColor"/>
          </svg>
        </button>

        {/* Play/Pause */}
        <button 
          className="control-btn play-btn" 
          onClick={onPlayPause}
          title={isPlaying ? 'Pause' : 'Play'}
        >
          {isPlaying ? (
            <svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor">
              <rect x="6" y="4" width="4" height="16" rx="1"/>
              <rect x="14" y="4" width="4" height="16" rx="1"/>
            </svg>
          ) : (
            <svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor">
              <polygon points="5 3 19 12 5 21 5 3"/>
            </svg>
          )}
        </button>

        {/* Skip forward */}
        <button 
          className="control-btn" 
          onClick={() => handleSkip('forward')}
          title="Skip forward 5s"
        >
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polygon points="13 19 22 12 13 5 13 19" fill="currentColor"/>
            <polygon points="2 19 11 12 2 5 2 19" fill="currentColor"/>
          </svg>
        </button>
      </div>

      <div className="controls-center">
        <span className="time-display mono">{formatTime(currentTime)}</span>
        
        <div className="scrubber-container">
          <div className="scrubber-track">
            <div 
              className="scrubber-fill" 
              style={{ width: `${progress}%` }}
            />
            <div 
              className="scrubber-thumb" 
              style={{ left: `${progress}%` }}
            />
          </div>
          <input
            type="range"
            min="0"
            max="100"
            step="0.1"
            value={progress}
            onChange={handleSliderChange}
            className="scrubber-input"
          />
        </div>
        
        <span className="time-display mono">{formatTime(maxTime)}</span>
      </div>

      <div className="controls-right">
        <div className="speed-selector">
          <span className="speed-label">Speed</span>
          <div className="speed-buttons">
            {speedOptions.map(speed => (
              <button
                key={speed}
                className={`speed-btn ${playbackSpeed === speed ? 'active' : ''}`}
                onClick={() => onSpeedChange(speed)}
              >
                {speed}x
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default PlayerControls;
