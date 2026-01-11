import React, { useMemo, useEffect, useRef } from 'react';
import { MapContainer, TileLayer, Polyline, CircleMarker, Popup, useMap } from 'react-leaflet';
import './MapView.css';

// Component to handle map updates
const MapUpdater = ({ center, zoom }) => {
  const map = useMap();
  
  useEffect(() => {
    if (center) {
      map.setView(center, zoom, { animate: true, duration: 0.3 });
    }
  }, [center, zoom, map]);
  
  return null;
};

const MapView = ({ data, currentIndex, events }) => {
  const mapRef = useRef(null);

  // Extract GPS path from telemetry
  const path = useMemo(() => {
    if (!data?.length) return [];
    return data
      .filter(point => point.gps_lat && point.gps_long)
      .map(point => [point.gps_lat, point.gps_long]);
  }, [data]);

  // Get current position
  const currentPosition = useMemo(() => {
    if (!data?.length || currentIndex >= data.length) return null;
    const point = data[currentIndex];
    if (!point?.gps_lat || !point?.gps_long) return null;
    return [point.gps_lat, point.gps_long];
  }, [data, currentIndex]);

  // Map center (use current position or path center)
  const center = useMemo(() => {
    if (currentPosition) return currentPosition;
    if (path.length === 0) return [37.7749, -122.4194]; // Default: San Francisco
    return path[Math.floor(path.length / 2)];
  }, [currentPosition, path]);

  // Event markers on map
  const eventMarkers = useMemo(() => {
    if (!events?.length || !data?.length) return [];
    
    return events.map(event => {
      // Find the closest data point to the event timestamp
      const dataPoint = data.find(d => d.timestamp >= event.timestamp);
      if (!dataPoint?.gps_lat || !dataPoint?.gps_long) return null;
      
      return {
        ...event,
        position: [dataPoint.gps_lat, dataPoint.gps_long]
      };
    }).filter(Boolean);
  }, [events, data]);

  if (path.length === 0) {
    return (
      <div className="map-view">
        <div className="map-header">
          <h3 className="map-title">Vehicle Path</h3>
        </div>
        <div className="map-empty">
          <p>No GPS data available</p>
        </div>
      </div>
    );
  }

  return (
    <div className="map-view">
      <div className="map-header">
        <h3 className="map-title">Vehicle Path</h3>
        {currentPosition && (
          <span className="coordinates mono">
            {currentPosition[0].toFixed(5)}, {currentPosition[1].toFixed(5)}
          </span>
        )}
      </div>
      
      <div className="map-container">
        <MapContainer
          ref={mapRef}
          center={center}
          zoom={15}
          scrollWheelZoom={true}
          className="leaflet-map"
        >
          <MapUpdater center={currentPosition} zoom={15} />
          
          {/* Dark tile layer */}
          <TileLayer
            attribution='&copy; <a href="https://carto.com/">CARTO</a>'
            url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          />
          
          {/* Vehicle path */}
          <Polyline
            positions={path}
            pathOptions={{
              color: '#00d4ff',
              weight: 3,
              opacity: 0.6,
              lineCap: 'round',
              lineJoin: 'round'
            }}
          />
          
          {/* Path traveled (highlighted) */}
          {currentIndex > 0 && (
            <Polyline
              positions={path.slice(0, Math.min(currentIndex + 1, path.length))}
              pathOptions={{
                color: '#00d4ff',
                weight: 4,
                opacity: 1,
                lineCap: 'round',
                lineJoin: 'round'
              }}
            />
          )}
          
          {/* Event markers */}
          {eventMarkers.map((event, index) => (
            <CircleMarker
              key={index}
              center={event.position}
              radius={8}
              pathOptions={{
                color: event.type === 'VOLTAGE_SAG' ? '#f59e0b' : '#ef4444',
                fillColor: event.type === 'VOLTAGE_SAG' ? '#f59e0b' : '#ef4444',
                fillOpacity: 0.8,
                weight: 2
              }}
            >
              <Popup className="event-popup">
                <div className="popup-content">
                  <span className="popup-type">{event.type.replace('_', ' ')}</span>
                  <span className="popup-severity">{event.severity}</span>
                </div>
              </Popup>
            </CircleMarker>
          ))}
          
          {/* Current position marker */}
          {currentPosition && (
            <CircleMarker
              center={currentPosition}
              radius={10}
              pathOptions={{
                color: '#00d4ff',
                fillColor: '#00d4ff',
                fillOpacity: 1,
                weight: 3
              }}
            />
          )}
          
          {/* Start marker */}
          {path.length > 0 && (
            <CircleMarker
              center={path[0]}
              radius={6}
              pathOptions={{
                color: '#10b981',
                fillColor: '#10b981',
                fillOpacity: 1,
                weight: 2
              }}
            >
              <Popup>Start</Popup>
            </CircleMarker>
          )}
          
          {/* End marker */}
          {path.length > 1 && (
            <CircleMarker
              center={path[path.length - 1]}
              radius={6}
              pathOptions={{
                color: '#ef4444',
                fillColor: '#ef4444',
                fillOpacity: 1,
                weight: 2
              }}
            >
              <Popup>End</Popup>
            </CircleMarker>
          )}
        </MapContainer>
      </div>
    </div>
  );
};

export default MapView;
