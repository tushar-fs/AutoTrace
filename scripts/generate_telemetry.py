#!/usr/bin/env python3
"""
AutoDiag Telemetry Data Generator
=================================
Generates realistic vehicle telemetry data simulating a drive cycle
with injected faults for diagnostic testing.

Features:
- 50Hz sampling rate (20ms intervals)
- 10-minute drive cycle (30,000 data points)
- Realistic driving patterns with acceleration/deceleration
- GPS path simulation
- Fault injection: Voltage sag, Hard braking events

Usage:
    python generate_telemetry.py [--output output.csv] [--duration 600] [--format csv|json]
"""

import argparse
import csv
import json
import math
import random
import os
from datetime import datetime
from typing import List, Dict, Any, Tuple

# Configuration
SAMPLING_RATE_HZ = 50  # 50 Hz = 20ms per sample
DEFAULT_DURATION_SEC = 600  # 10 minutes
VIN_PREFIX = "5YJ3E1EA"  # Tesla Model 3 prefix


class TelemetryGenerator:
    """
    Generates realistic vehicle telemetry data with configurable
    drive scenarios and fault injection.
    """
    
    def __init__(self, duration_sec: int = DEFAULT_DURATION_SEC, seed: int = None):
        self.duration_sec = duration_sec
        self.sampling_rate = SAMPLING_RATE_HZ
        self.total_samples = duration_sec * SAMPLING_RATE_HZ
        self.ms_per_sample = 1000 // SAMPLING_RATE_HZ
        
        # Set random seed for reproducibility
        if seed is not None:
            random.seed(seed)
        
        # Generate a unique VIN for this session
        self.vin = f"{VIN_PREFIX}{random.randint(100000, 999999)}"
        
        # Initialize state
        self.current_speed = 0.0  # mph
        self.current_rpm = 800.0  # idle RPM
        self.current_voltage = 12.6  # nominal battery voltage
        self.current_steering = 0.0  # degrees
        self.current_brake = 0.0  # bar
        
        # GPS starting point (San Francisco area - varies slightly each run)
        self.gps_lat = 37.7749 + random.uniform(-0.01, 0.01)
        self.gps_long = -122.4194 + random.uniform(-0.01, 0.01)
        self.heading = random.uniform(0, 360)  # Initial heading in degrees
        
        # Drive state machine
        self.drive_phase = "accelerating"
        self.phase_timer = 0
        self.target_speed = 35.0
        
        # Fault injection points (will be set during generation)
        self.faults_injected = []
        
    def generate(self) -> List[Dict[str, Any]]:
        """Generate the complete telemetry dataset."""
        data = []
        
        # Pre-calculate fault injection points
        self._plan_fault_injection()
        
        for sample_idx in range(self.total_samples):
            timestamp = sample_idx * self.ms_per_sample
            
            # Update vehicle state
            self._update_drive_state(sample_idx)
            
            # Check for fault injection
            self._apply_faults(sample_idx)
            
            # Update GPS position
            self._update_gps()
            
            # Create data point
            data_point = {
                "timestamp": timestamp,
                "vin": self.vin,
                "speed_mph": round(self.current_speed, 2),
                "brake_pressure_bar": round(self.current_brake, 2),
                "steering_angle_deg": round(self.current_steering, 2),
                "battery_voltage_v": round(self.current_voltage, 2),
                "gps_lat": round(self.gps_lat, 6),
                "gps_long": round(self.gps_long, 6),
                "rpm": round(self.current_rpm, 0)
            }
            
            # Add some sensor noise
            data_point = self._add_noise(data_point)
            
            data.append(data_point)
        
        return data
    
    def _plan_fault_injection(self):
        """
        Plan when and where to inject faults.
        Ensures faults are spread throughout the drive cycle.
        """
        total_ms = self.total_samples * self.ms_per_sample
        
        # Voltage sag event: somewhere between 20% and 40% of the drive
        voltage_sag_start = int(total_ms * random.uniform(0.20, 0.35))
        voltage_sag_duration = random.randint(2000, 5000)  # 2-5 seconds
        self.faults_injected.append({
            "type": "VOLTAGE_SAG",
            "start_ms": voltage_sag_start,
            "end_ms": voltage_sag_start + voltage_sag_duration,
            "severity": random.choice(["moderate", "severe"]),
            "min_voltage": random.uniform(10.2, 11.3)
        })
        
        # Hard brake event: somewhere between 50% and 75% of the drive
        hard_brake_start = int(total_ms * random.uniform(0.50, 0.70))
        hard_brake_duration = random.randint(800, 1500)  # 0.8-1.5 seconds
        self.faults_injected.append({
            "type": "HARD_BRAKE",
            "start_ms": hard_brake_start,
            "end_ms": hard_brake_start + hard_brake_duration,
            "initial_speed": random.uniform(45, 65),  # Speed before brake
            "max_brake_pressure": random.uniform(90, 130)
        })
        
        # Optional: Add a second minor voltage fluctuation
        if random.random() > 0.5:
            voltage_dip_start = int(total_ms * random.uniform(0.60, 0.80))
            voltage_dip_duration = random.randint(500, 1500)
            self.faults_injected.append({
                "type": "VOLTAGE_DIP",
                "start_ms": voltage_dip_start,
                "end_ms": voltage_dip_start + voltage_dip_duration,
                "min_voltage": random.uniform(11.2, 11.4)
            })
    
    def _update_drive_state(self, sample_idx: int):
        """
        Update the vehicle's drive state using a simple state machine
        that simulates realistic urban/suburban driving.
        """
        self.phase_timer += 1
        samples_per_phase = self.sampling_rate * random.randint(8, 20)  # 8-20 seconds per phase
        
        # State machine transitions
        if self.phase_timer >= samples_per_phase:
            self.phase_timer = 0
            
            if self.drive_phase == "accelerating":
                if self.current_speed > 50:
                    self.drive_phase = "cruising"
                    self.target_speed = self.current_speed + random.uniform(-5, 5)
                elif random.random() > 0.7:
                    self.drive_phase = "cruising"
                    self.target_speed = self.current_speed
            
            elif self.drive_phase == "cruising":
                choice = random.random()
                if choice < 0.3:
                    self.drive_phase = "accelerating"
                    self.target_speed = min(70, self.current_speed + random.uniform(10, 25))
                elif choice < 0.6:
                    self.drive_phase = "decelerating"
                    self.target_speed = max(0, self.current_speed - random.uniform(10, 30))
                else:
                    self.target_speed = self.current_speed + random.uniform(-3, 3)
            
            elif self.drive_phase == "decelerating":
                if self.current_speed < 5:
                    self.drive_phase = "stopped"
                    self.target_speed = 0
                elif random.random() > 0.6:
                    self.drive_phase = "accelerating"
                    self.target_speed = random.uniform(25, 50)
            
            elif self.drive_phase == "stopped":
                if random.random() > 0.3:
                    self.drive_phase = "accelerating"
                    self.target_speed = random.uniform(20, 40)
        
        # Apply speed changes
        self._update_speed()
        
        # Update RPM based on speed
        self._update_rpm()
        
        # Update steering for realistic turns
        self._update_steering()
        
        # Update brake pressure
        self._update_brake_pressure()
        
        # Maintain nominal voltage (will be overridden during faults)
        if not self._is_in_fault("VOLTAGE"):
            self._recover_voltage()
    
    def _update_speed(self):
        """Update speed based on current drive phase."""
        speed_delta = 0
        
        if self.drive_phase == "accelerating":
            # Acceleration: ~0.3g max = ~6.6 mph/s = 0.132 mph per sample at 50Hz
            max_accel = 0.15  # mph per sample
            speed_delta = min(max_accel, (self.target_speed - self.current_speed) * 0.05)
            
        elif self.drive_phase == "decelerating":
            # Normal deceleration: ~0.2g = ~4.4 mph/s
            max_decel = 0.1  # mph per sample
            speed_delta = max(-max_decel, (self.target_speed - self.current_speed) * 0.05)
            
        elif self.drive_phase == "cruising":
            # Small adjustments to maintain speed
            speed_delta = (self.target_speed - self.current_speed) * 0.02
            
        elif self.drive_phase == "stopped":
            speed_delta = -self.current_speed * 0.1 if self.current_speed > 0.5 else -self.current_speed
        
        self.current_speed = max(0, self.current_speed + speed_delta)
    
    def _update_rpm(self):
        """Update RPM based on speed (simplified automatic transmission)."""
        if self.current_speed < 1:
            target_rpm = 750 + random.uniform(-50, 50)  # Idle
        elif self.current_speed < 15:
            target_rpm = 1200 + (self.current_speed * 80)  # 1st gear
        elif self.current_speed < 30:
            target_rpm = 1500 + ((self.current_speed - 15) * 100)  # 2nd gear
        elif self.current_speed < 45:
            target_rpm = 2000 + ((self.current_speed - 30) * 80)  # 3rd gear
        elif self.current_speed < 60:
            target_rpm = 2200 + ((self.current_speed - 45) * 60)  # 4th gear
        else:
            target_rpm = 2500 + ((self.current_speed - 60) * 40)  # 5th/6th gear
        
        # Smooth RPM transitions
        self.current_rpm += (target_rpm - self.current_rpm) * 0.1
    
    def _update_steering(self):
        """Simulate realistic steering inputs for turns."""
        # Random small steering adjustments (lane keeping, curves)
        steering_change = random.gauss(0, 0.5)
        
        # Occasionally make larger turns
        if random.random() < 0.002:  # ~0.2% chance per sample
            steering_change = random.gauss(0, 15)  # Turn
        
        # Apply change with smoothing
        target_steering = self.current_steering + steering_change
        target_steering = max(-45, min(45, target_steering))  # Limit range
        
        # Smooth return to center
        self.current_steering += (target_steering - self.current_steering) * 0.1
        self.current_steering *= 0.98  # Natural centering tendency
    
    def _update_brake_pressure(self):
        """Update brake pressure based on deceleration."""
        if self.drive_phase == "decelerating" and self.current_speed > 0:
            # Normal braking
            target_brake = min(40, (self.target_speed - self.current_speed) * -2)
            target_brake = max(0, target_brake)
        elif self.drive_phase == "stopped":
            target_brake = 15  # Holding brake
        else:
            target_brake = 0
        
        # Smooth brake application
        self.current_brake += (target_brake - self.current_brake) * 0.15
        self.current_brake = max(0, self.current_brake)
    
    def _update_gps(self):
        """Update GPS coordinates based on speed and heading."""
        if self.current_speed < 0.5:
            return
        
        # Convert speed from mph to degrees per sample
        # 1 degree latitude ≈ 69 miles
        # 1 degree longitude ≈ 54.6 miles at 37°N
        speed_deg_per_sample = (self.current_speed / 3600) / self.sampling_rate
        
        lat_change = speed_deg_per_sample / 69 * math.cos(math.radians(self.heading))
        long_change = speed_deg_per_sample / 54.6 * math.sin(math.radians(self.heading))
        
        self.gps_lat += lat_change
        self.gps_long += long_change
        
        # Gradually change heading based on steering
        self.heading += self.current_steering * 0.01
        self.heading = self.heading % 360
    
    def _apply_faults(self, sample_idx: int):
        """Apply any scheduled faults at this sample."""
        current_ms = sample_idx * self.ms_per_sample
        
        for fault in self.faults_injected:
            if fault["start_ms"] <= current_ms <= fault["end_ms"]:
                self._inject_fault(fault, current_ms)
    
    def _inject_fault(self, fault: Dict, current_ms: int):
        """Inject a specific fault into the current data."""
        fault_type = fault["type"]
        progress = (current_ms - fault["start_ms"]) / (fault["end_ms"] - fault["start_ms"])
        
        if fault_type in ["VOLTAGE_SAG", "VOLTAGE_DIP"]:
            # Voltage drop curve: quick drop, slow recovery
            min_v = fault["min_voltage"]
            if progress < 0.2:
                # Quick drop
                self.current_voltage = 12.6 - (12.6 - min_v) * (progress / 0.2)
            elif progress < 0.7:
                # Hold at minimum
                self.current_voltage = min_v + random.uniform(-0.1, 0.1)
            else:
                # Slow recovery
                recovery_progress = (progress - 0.7) / 0.3
                self.current_voltage = min_v + (12.6 - min_v) * recovery_progress
                
        elif fault_type == "HARD_BRAKE":
            # Hard braking event with high deceleration
            if progress < 0.1:
                # Pre-brake: set up speed
                self.current_speed = fault["initial_speed"]
                self.drive_phase = "hard_brake"
            elif progress < 0.8:
                # Active braking
                decel_rate = 0.4  # ~0.9g deceleration (mph per sample)
                self.current_speed = max(0, self.current_speed - decel_rate)
                
                # High brake pressure
                brake_progress = (progress - 0.1) / 0.7
                if brake_progress < 0.3:
                    # Quick ramp up
                    self.current_brake = fault["max_brake_pressure"] * (brake_progress / 0.3)
                else:
                    # Sustained pressure with slight variation
                    self.current_brake = fault["max_brake_pressure"] * random.uniform(0.9, 1.0)
                
                # RPM spike during hard brake (engine braking)
                self.current_rpm = min(5500, self.current_rpm * 1.02)
            else:
                # Recovery
                self.current_brake = max(0, self.current_brake - 5)
                self.drive_phase = "stopped" if self.current_speed < 5 else "decelerating"
    
    def _is_in_fault(self, fault_type_prefix: str) -> bool:
        """Check if currently in a fault of given type."""
        # This is used to prevent normal updates during fault injection
        return False  # Simplified - faults override directly
    
    def _recover_voltage(self):
        """Gradually recover voltage to nominal."""
        nominal = 12.6 + random.uniform(-0.1, 0.1)
        self.current_voltage += (nominal - self.current_voltage) * 0.01
    
    def _add_noise(self, data_point: Dict) -> Dict:
        """Add realistic sensor noise to data point."""
        noisy = data_point.copy()
        
        # Speed noise: ±0.1 mph
        if noisy["speed_mph"] > 0:
            noisy["speed_mph"] = round(noisy["speed_mph"] + random.gauss(0, 0.1), 2)
            noisy["speed_mph"] = max(0, noisy["speed_mph"])
        
        # Voltage noise: ±0.02V
        noisy["battery_voltage_v"] = round(
            noisy["battery_voltage_v"] + random.gauss(0, 0.02), 2
        )
        
        # RPM noise: ±10
        noisy["rpm"] = round(noisy["rpm"] + random.gauss(0, 10), 0)
        noisy["rpm"] = max(0, noisy["rpm"])
        
        # GPS noise: ±0.00001 degrees (~1 meter)
        noisy["gps_lat"] = round(
            noisy["gps_lat"] + random.gauss(0, 0.00001), 6
        )
        noisy["gps_long"] = round(
            noisy["gps_long"] + random.gauss(0, 0.00001), 6
        )
        
        # Steering noise: ±0.1 degrees
        noisy["steering_angle_deg"] = round(
            noisy["steering_angle_deg"] + random.gauss(0, 0.1), 2
        )
        
        # Brake pressure noise: ±0.2 bar
        if noisy["brake_pressure_bar"] > 0:
            noisy["brake_pressure_bar"] = round(
                noisy["brake_pressure_bar"] + random.gauss(0, 0.2), 2
            )
            noisy["brake_pressure_bar"] = max(0, noisy["brake_pressure_bar"])
        
        return noisy
    
    def get_fault_summary(self) -> List[Dict]:
        """Return summary of injected faults for verification."""
        return [{
            "type": f["type"],
            "start_ms": f["start_ms"],
            "end_ms": f["end_ms"],
            "duration_ms": f["end_ms"] - f["start_ms"]
        } for f in self.faults_injected]


def save_csv(data: List[Dict], filepath: str):
    """Save telemetry data to CSV file."""
    if not data:
        return
    
    fieldnames = list(data[0].keys())
    
    with open(filepath, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)
    
    print(f"✓ Saved {len(data)} records to {filepath}")


def save_json(data: List[Dict], filepath: str):
    """Save telemetry data to JSON file."""
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"✓ Saved {len(data)} records to {filepath}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate realistic vehicle telemetry data with fault injection"
    )
    parser.add_argument(
        "--output", "-o",
        default="telemetry_data.csv",
        help="Output file path (default: telemetry_data.csv)"
    )
    parser.add_argument(
        "--duration", "-d",
        type=int,
        default=DEFAULT_DURATION_SEC,
        help=f"Duration in seconds (default: {DEFAULT_DURATION_SEC})"
    )
    parser.add_argument(
        "--format", "-f",
        choices=["csv", "json"],
        default="csv",
        help="Output format (default: csv)"
    )
    parser.add_argument(
        "--seed", "-s",
        type=int,
        default=None,
        help="Random seed for reproducible output"
    )
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("AutoDiag Telemetry Generator")
    print("=" * 60)
    print(f"Duration: {args.duration} seconds")
    print(f"Sampling Rate: {SAMPLING_RATE_HZ} Hz")
    print(f"Total Samples: {args.duration * SAMPLING_RATE_HZ:,}")
    print(f"Output: {args.output}")
    print("=" * 60)
    
    # Generate telemetry
    generator = TelemetryGenerator(duration_sec=args.duration, seed=args.seed)
    data = generator.generate()
    
    # Print fault summary
    print("\nInjected Faults:")
    for fault in generator.get_fault_summary():
        print(f"  • {fault['type']}: {fault['start_ms']}ms - {fault['end_ms']}ms "
              f"(duration: {fault['duration_ms']}ms)")
    
    # Determine output path
    output_path = args.output
    if args.format == "json" and not output_path.endswith(".json"):
        output_path = output_path.rsplit(".", 1)[0] + ".json"
    elif args.format == "csv" and not output_path.endswith(".csv"):
        output_path = output_path.rsplit(".", 1)[0] + ".csv"
    
    # Ensure output directory exists
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
    
    # Save data
    print(f"\nSaving data...")
    if args.format == "csv":
        save_csv(data, output_path)
    else:
        save_json(data, output_path)
    
    # Print statistics
    speeds = [d["speed_mph"] for d in data]
    voltages = [d["battery_voltage_v"] for d in data]
    brakes = [d["brake_pressure_bar"] for d in data]
    
    print(f"\nData Statistics:")
    print(f"  VIN: {generator.vin}")
    print(f"  Speed - Max: {max(speeds):.1f} mph, Avg: {sum(speeds)/len(speeds):.1f} mph")
    print(f"  Voltage - Min: {min(voltages):.2f}V, Max: {max(voltages):.2f}V")
    print(f"  Max Brake Pressure: {max(brakes):.1f} bar")
    print(f"\n✓ Generation complete!")


if __name__ == "__main__":
    main()
