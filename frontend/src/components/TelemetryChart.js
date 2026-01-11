import React, { useMemo } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine,
  ReferenceArea
} from 'recharts';
import './TelemetryChart.css';

const TelemetryChart = ({ data, currentTime, events }) => {
  // Downsample data for performance (show every Nth point)
  const chartData = useMemo(() => {
    if (!data?.length) return [];
    
    // For 30k points, show every 10th point = 3000 points
    const sampleRate = Math.max(1, Math.floor(data.length / 3000));
    
    return data
      .filter((_, index) => index % sampleRate === 0)
      .map(point => ({
        ...point,
        time: (point.timestamp - data[0].timestamp) / 1000, // Convert to seconds
        timestamp: point.timestamp
      }));
  }, [data]);

  // Find event timestamps for markers
  const eventMarkers = useMemo(() => {
    if (!events?.length || !data?.length) return [];
    const startTime = data[0].timestamp;
    return events.map(event => ({
      ...event,
      time: (event.timestamp - startTime) / 1000
    }));
  }, [events, data]);

  // Current time marker position
  const currentTimeSec = useMemo(() => {
    if (!data?.length) return 0;
    return (currentTime - data[0].timestamp) / 1000;
  }, [currentTime, data]);

  const CustomTooltip = ({ active, payload, label }) => {
    if (!active || !payload?.length) return null;

    return (
      <div className="chart-tooltip">
        <p className="tooltip-time">{label?.toFixed(1)}s</p>
        {payload.map((entry, index) => (
          <p key={index} className="tooltip-value" style={{ color: entry.color }}>
            {entry.name}: {entry.value?.toFixed(1)} {getUnit(entry.dataKey)}
          </p>
        ))}
      </div>
    );
  };

  const getUnit = (key) => {
    const units = {
      speed_mph: 'mph',
      rpm: 'rpm',
      battery_voltage_v: 'V',
      brake_pressure_bar: 'bar'
    };
    return units[key] || '';
  };

  if (!chartData.length) {
    return (
      <div className="chart-empty">
        <p>No telemetry data available</p>
      </div>
    );
  }

  return (
    <div className="telemetry-chart">
      <div className="chart-header">
        <h3 className="chart-title">Telemetry Data</h3>
        <div className="chart-legend-custom">
          <span className="legend-item speed">● Speed</span>
          <span className="legend-item rpm">● RPM</span>
          <span className="legend-item voltage">● Voltage</span>
        </div>
      </div>
      
      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={chartData} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
          <CartesianGrid 
            strokeDasharray="3 3" 
            stroke="rgba(255,255,255,0.06)" 
            vertical={false}
          />
          
          <XAxis 
            dataKey="time" 
            stroke="rgba(255,255,255,0.3)"
            tick={{ fill: 'rgba(255,255,255,0.5)', fontSize: 11 }}
            tickFormatter={(value) => `${value.toFixed(0)}s`}
            axisLine={{ stroke: 'rgba(255,255,255,0.1)' }}
          />
          
          <YAxis 
            yAxisId="speed"
            orientation="left"
            stroke="rgba(255,255,255,0.3)"
            tick={{ fill: 'rgba(255,255,255,0.5)', fontSize: 11 }}
            domain={[0, 'auto']}
            axisLine={{ stroke: 'rgba(255,255,255,0.1)' }}
          />
          
          <YAxis 
            yAxisId="rpm"
            orientation="right"
            stroke="rgba(255,255,255,0.3)"
            tick={{ fill: 'rgba(255,255,255,0.5)', fontSize: 11 }}
            domain={[0, 'auto']}
            axisLine={{ stroke: 'rgba(255,255,255,0.1)' }}
          />
          
          <Tooltip content={<CustomTooltip />} />
          
          {/* Voltage warning zone */}
          <ReferenceArea 
            yAxisId="speed"
            y1={0} 
            y2={11.5} 
            fill="rgba(245, 158, 11, 0.1)" 
            fillOpacity={0.3}
          />
          
          {/* Current time marker */}
          <ReferenceLine 
            x={currentTimeSec} 
            stroke="#00d4ff" 
            strokeWidth={2}
            strokeDasharray="4 4"
          />
          
          {/* Event markers */}
          {eventMarkers.map((event, index) => (
            <ReferenceLine
              key={index}
              x={event.time}
              stroke={event.type === 'VOLTAGE_SAG' ? '#f59e0b' : '#ef4444'}
              strokeWidth={1}
              strokeDasharray="2 2"
            />
          ))}
          
          <Line
            yAxisId="speed"
            type="monotone"
            dataKey="speed_mph"
            name="Speed"
            stroke="#00d4ff"
            strokeWidth={1.5}
            dot={false}
            activeDot={{ r: 4, fill: '#00d4ff' }}
          />
          
          <Line
            yAxisId="rpm"
            type="monotone"
            dataKey="rpm"
            name="RPM"
            stroke="#7c3aed"
            strokeWidth={1.5}
            dot={false}
            activeDot={{ r: 4, fill: '#7c3aed' }}
          />
          
          <Line
            yAxisId="speed"
            type="monotone"
            dataKey="battery_voltage_v"
            name="Voltage"
            stroke="#10b981"
            strokeWidth={1.5}
            dot={false}
            activeDot={{ r: 4, fill: '#10b981' }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

export default TelemetryChart;
