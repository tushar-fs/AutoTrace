"""
AutoDiag Diagnostic Engine
Analyzes vehicle telemetry data for anomalies and safety events
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any


class DiagnosticEngine:
    """
    Core diagnostic engine for analyzing vehicle telemetry data.
    Detects hardware anomalies, safety events, and patterns.
    """
    
    # Detection thresholds
    VOLTAGE_SAG_THRESHOLD = 11.5  # Volts - below this indicates battery/charging issue
    VOLTAGE_CRITICAL_THRESHOLD = 10.5  # Volts - critical battery failure
    HARD_BRAKE_PRESSURE_THRESHOLD = 80  # Bar - high brake pressure
    HARD_BRAKE_DECEL_THRESHOLD = 0.8  # G-force (derived from speed change)
    SPEED_CHANGE_WINDOW_MS = 200  # Time window for calculating deceleration
    
    # Sampling rate for conversion
    SAMPLE_RATE_HZ = 50  # 50Hz sampling
    MS_PER_SAMPLE = 1000 / SAMPLE_RATE_HZ  # 20ms per sample
    
    def __init__(self, df: pd.DataFrame):
        """Initialize with telemetry dataframe"""
        self.df = df.copy()
        self.critical_events: List[Dict[str, Any]] = []
        self.warnings: List[Dict[str, Any]] = []
        self._preprocess()
    
    def _preprocess(self):
        """Preprocess the dataframe for analysis"""
        # Ensure timestamp is sorted
        if 'timestamp' in self.df.columns:
            self.df = self.df.sort_values('timestamp').reset_index(drop=True)
        
        # Calculate derived metrics
        if 'speed_mph' in self.df.columns:
            # Calculate acceleration (mph/s) using rolling window
            self.df['speed_diff'] = self.df['speed_mph'].diff()
            self.df['time_diff'] = self.df['timestamp'].diff()
            
            # Convert to G-force: 1G = 21.937 mph/s
            # acceleration = (speed_change_mph / time_change_s) / 21.937
            self.df['accel_g'] = np.where(
                self.df['time_diff'] > 0,
                (self.df['speed_diff'] / (self.df['time_diff'] / 1000)) / 21.937,
                0
            )
            
            # Smooth the acceleration data
            self.df['accel_g_smooth'] = self.df['accel_g'].rolling(window=5, center=True).mean()
    
    def analyze(self) -> Dict[str, Any]:
        """
        Run full diagnostic analysis on telemetry data.
        Returns summary and list of critical events.
        """
        self._detect_voltage_sag()
        self._detect_hard_braking()
        self._detect_rpm_anomalies()
        self._detect_steering_anomalies()
        
        # Sort events by timestamp
        self.critical_events.sort(key=lambda x: x['timestamp'])
        
        return {
            'critical_events': self.critical_events,
            'warnings': self.warnings,
            'summary': self._generate_summary()
        }
    
    def _detect_voltage_sag(self):
        """
        Detect voltage drops indicating battery or charging system issues.
        - VOLTAGE_SAG: Below 11.5V (WARNING to HIGH severity)
        - VOLTAGE_CRITICAL: Below 10.5V (CRITICAL severity)
        """
        if 'battery_voltage_v' not in self.df.columns:
            return
        
        voltage_col = self.df['battery_voltage_v']
        
        # Find contiguous regions of low voltage
        sag_mask = voltage_col < self.VOLTAGE_SAG_THRESHOLD
        critical_mask = voltage_col < self.VOLTAGE_CRITICAL_THRESHOLD
        
        # Group consecutive True values
        sag_regions = self._find_contiguous_regions(sag_mask)
        
        for start_idx, end_idx in sag_regions:
            region_voltages = voltage_col.iloc[start_idx:end_idx + 1]
            min_voltage = region_voltages.min()
            
            # Determine severity
            if min_voltage < self.VOLTAGE_CRITICAL_THRESHOLD:
                severity = 'CRITICAL'
            elif min_voltage < 11.0:
                severity = 'HIGH'
            else:
                severity = 'WARNING'
            
            event = {
                'timestamp': int(self.df['timestamp'].iloc[start_idx]),
                'end_timestamp': int(self.df['timestamp'].iloc[end_idx]),
                'type': 'VOLTAGE_SAG',
                'severity': severity,
                'details': {
                    'min_voltage': round(min_voltage, 2),
                    'duration_ms': int(self.df['timestamp'].iloc[end_idx] - self.df['timestamp'].iloc[start_idx]),
                    'samples_affected': end_idx - start_idx + 1
                },
                'description': f'Battery voltage dropped to {min_voltage:.2f}V for {(end_idx - start_idx) * self.MS_PER_SAMPLE:.0f}ms'
            }
            
            self.critical_events.append(event)
    
    def _detect_hard_braking(self):
        """
        Detect hard braking events combining:
        - High brake pressure (>80 bar)
        - Rapid deceleration (>0.8g)
        """
        if 'brake_pressure_bar' not in self.df.columns:
            return
        
        brake_col = self.df['brake_pressure_bar']
        
        # Find high brake pressure events
        high_brake_mask = brake_col > self.HARD_BRAKE_PRESSURE_THRESHOLD
        
        # Also check for high deceleration if available
        if 'accel_g_smooth' in self.df.columns:
            # Negative acceleration (deceleration) exceeding threshold
            high_decel_mask = self.df['accel_g_smooth'].fillna(0) < -self.HARD_BRAKE_DECEL_THRESHOLD
            combined_mask = high_brake_mask & high_decel_mask
        else:
            combined_mask = high_brake_mask
        
        # Find contiguous regions
        brake_regions = self._find_contiguous_regions(combined_mask)
        
        for start_idx, end_idx in brake_regions:
            region_brake = brake_col.iloc[start_idx:end_idx + 1]
            max_brake = region_brake.max()
            
            # Get deceleration info if available
            decel_info = {}
            if 'accel_g_smooth' in self.df.columns:
                region_accel = self.df['accel_g_smooth'].iloc[start_idx:end_idx + 1]
                max_decel = abs(region_accel.min())
                decel_info = {'max_decel_g': round(max_decel, 2)}
            
            # Get speed change
            speed_info = {}
            if 'speed_mph' in self.df.columns:
                start_speed = self.df['speed_mph'].iloc[start_idx]
                end_speed = self.df['speed_mph'].iloc[end_idx]
                speed_info = {
                    'speed_before_mph': round(start_speed, 1),
                    'speed_after_mph': round(end_speed, 1)
                }
            
            severity = 'HIGH' if max_brake > 100 or decel_info.get('max_decel_g', 0) > 1.0 else 'MEDIUM'
            
            event = {
                'timestamp': int(self.df['timestamp'].iloc[start_idx]),
                'end_timestamp': int(self.df['timestamp'].iloc[end_idx]),
                'type': 'HARD_BRAKE',
                'severity': severity,
                'details': {
                    'max_brake_pressure_bar': round(max_brake, 1),
                    'duration_ms': int(self.df['timestamp'].iloc[end_idx] - self.df['timestamp'].iloc[start_idx]),
                    **decel_info,
                    **speed_info
                },
                'description': f'Hard braking detected: {max_brake:.1f} bar brake pressure'
            }
            
            self.critical_events.append(event)
    
    def _detect_rpm_anomalies(self):
        """Detect unusual RPM patterns (redline, stalling)"""
        if 'rpm' not in self.df.columns:
            return
        
        rpm_col = self.df['rpm']
        
        # Detect potential stall (RPM drops to 0 while speed > 0)
        if 'speed_mph' in self.df.columns:
            stall_mask = (rpm_col < 100) & (self.df['speed_mph'] > 5)
            stall_regions = self._find_contiguous_regions(stall_mask)
            
            for start_idx, end_idx in stall_regions:
                event = {
                    'timestamp': int(self.df['timestamp'].iloc[start_idx]),
                    'end_timestamp': int(self.df['timestamp'].iloc[end_idx]),
                    'type': 'ENGINE_STALL',
                    'severity': 'HIGH',
                    'details': {
                        'rpm_at_event': round(rpm_col.iloc[start_idx], 0),
                        'speed_at_event': round(self.df['speed_mph'].iloc[start_idx], 1)
                    },
                    'description': 'Potential engine stall detected while vehicle in motion'
                }
                self.critical_events.append(event)
        
        # Detect redline (RPM > 6500 for sustained period)
        redline_mask = rpm_col > 6500
        redline_regions = self._find_contiguous_regions(redline_mask)
        
        for start_idx, end_idx in redline_regions:
            duration_ms = self.df['timestamp'].iloc[end_idx] - self.df['timestamp'].iloc[start_idx]
            if duration_ms > 500:  # Only flag if sustained > 500ms
                event = {
                    'timestamp': int(self.df['timestamp'].iloc[start_idx]),
                    'end_timestamp': int(self.df['timestamp'].iloc[end_idx]),
                    'type': 'RPM_REDLINE',
                    'severity': 'WARNING',
                    'details': {
                        'max_rpm': round(rpm_col.iloc[start_idx:end_idx + 1].max(), 0),
                        'duration_ms': int(duration_ms)
                    },
                    'description': 'Engine operated at redline for extended period'
                }
                self.warnings.append(event)
    
    def _detect_steering_anomalies(self):
        """Detect rapid steering inputs (potential evasive maneuvers)"""
        if 'steering_angle_deg' not in self.df.columns:
            return
        
        steering_col = self.df['steering_angle_deg']
        
        # Calculate rate of steering change
        steering_rate = steering_col.diff().abs() / (self.MS_PER_SAMPLE / 1000)  # degrees per second
        
        # Rapid steering: > 300 deg/s
        rapid_steer_mask = steering_rate > 300
        rapid_regions = self._find_contiguous_regions(rapid_steer_mask)
        
        for start_idx, end_idx in rapid_regions:
            max_rate = steering_rate.iloc[start_idx:end_idx + 1].max()
            
            event = {
                'timestamp': int(self.df['timestamp'].iloc[start_idx]),
                'end_timestamp': int(self.df['timestamp'].iloc[end_idx]),
                'type': 'RAPID_STEERING',
                'severity': 'WARNING',
                'details': {
                    'max_steering_rate_deg_s': round(max_rate, 1),
                    'steering_angle_at_event': round(steering_col.iloc[start_idx], 1)
                },
                'description': 'Rapid steering input detected (potential evasive maneuver)'
            }
            self.warnings.append(event)
    
    def _find_contiguous_regions(self, mask: pd.Series) -> List[tuple]:
        """
        Find contiguous regions of True values in a boolean mask.
        Returns list of (start_idx, end_idx) tuples.
        """
        regions = []
        in_region = False
        start_idx = 0
        
        for i, val in enumerate(mask):
            if val and not in_region:
                in_region = True
                start_idx = i
            elif not val and in_region:
                in_region = False
                regions.append((start_idx, i - 1))
        
        # Handle region that extends to end
        if in_region:
            regions.append((start_idx, len(mask) - 1))
        
        return regions
    
    def _generate_summary(self) -> Dict[str, Any]:
        """Generate analysis summary statistics"""
        summary = {
            'total_records': len(self.df),
            'total_critical_events': len(self.critical_events),
            'total_warnings': len(self.warnings),
            'event_types': {},
            'statistics': {}
        }
        
        # Count events by type
        for event in self.critical_events + self.warnings:
            event_type = event['type']
            if event_type not in summary['event_types']:
                summary['event_types'][event_type] = 0
            summary['event_types'][event_type] += 1
        
        # Calculate statistics for key metrics
        if 'speed_mph' in self.df.columns:
            summary['statistics']['speed'] = {
                'max': round(self.df['speed_mph'].max(), 1),
                'avg': round(self.df['speed_mph'].mean(), 1),
                'min': round(self.df['speed_mph'].min(), 1)
            }
        
        if 'battery_voltage_v' in self.df.columns:
            summary['statistics']['voltage'] = {
                'max': round(self.df['battery_voltage_v'].max(), 2),
                'avg': round(self.df['battery_voltage_v'].mean(), 2),
                'min': round(self.df['battery_voltage_v'].min(), 2)
            }
        
        if 'rpm' in self.df.columns:
            summary['statistics']['rpm'] = {
                'max': round(self.df['rpm'].max(), 0),
                'avg': round(self.df['rpm'].mean(), 0)
            }
        
        if 'timestamp' in self.df.columns:
            summary['statistics']['duration_ms'] = int(
                self.df['timestamp'].max() - self.df['timestamp'].min()
            )
        
        return summary
