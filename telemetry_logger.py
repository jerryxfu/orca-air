"""
Telemetry Logger - Handles telemetry data collection and logging.
"""

import asyncio
import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

from mavsdk import System

logger = logging.getLogger(__name__)


class TelemetryLogger:
    """Telemetry data collection and logging."""

    def __init__(self, log_dir: str = "logs"):
        """Initialize telemetry logger."""
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        self.is_logging = False
        self.log_interval = 1.0  # seconds

        # Create timestamped log files
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.csv_file = self.log_dir / f"telemetry_{timestamp}.csv"
        self.json_file = self.log_dir / f"flight_log_{timestamp}.json"

        self.flight_data = []
        self.csv_writer = None
        self.csv_file_handle = None

    async def start_logging(self, drone: System):
        """Start telemetry logging."""
        self.is_logging = True
        logger.info(f"Starting telemetry logging to {self.csv_file}")

        # Initialize CSV file
        self.csv_file_handle = open(self.csv_file, 'w', newline='')
        fieldnames = [
            'timestamp', 'latitude', 'longitude', 'altitude_rel', 'altitude_abs',
            'velocity_north', 'velocity_east', 'velocity_down',
            'battery_voltage', 'battery_percent', 'battery_current',
            'armed', 'in_air', 'gps_satellites', 'gps_fix_type'
        ]
        self.csv_writer = csv.DictWriter(self.csv_file_handle, fieldnames=fieldnames)
        self.csv_writer.writeheader()

        try:
            while self.is_logging:
                telemetry_data = await self.collect_telemetry(drone)
                if telemetry_data:
                    self.log_to_csv(telemetry_data)
                    self.flight_data.append(telemetry_data)

                await asyncio.sleep(self.log_interval)
        except Exception as e:
            logger.error(f"Telemetry logging error: {e}")
        finally:
            self.stop_logging()

    def stop_logging(self):
        """Stop telemetry logging and save data."""
        self.is_logging = False

        if self.csv_file_handle:
            self.csv_file_handle.close()

        # Save flight data to JSON
        if self.flight_data:
            with open(self.json_file, 'w') as f:
                json.dump({
                    'flight_start': self.flight_data[0]['timestamp'] if self.flight_data else None,
                    'flight_end': self.flight_data[-1]['timestamp'] if self.flight_data else None,
                    'total_data_points': len(self.flight_data),
                    'telemetry_data': self.flight_data
                }, f, indent=2, default=str)

        logger.info(f"Telemetry logging stopped. {len(self.flight_data)} data points saved")

    async def collect_telemetry(self, drone: System) -> Dict[str, Any]:
        """Collect current telemetry data."""
        telemetry = {
            'timestamp': datetime.now().isoformat()
        }

        try:
            # Position data
            async for position in drone.telemetry.position():
                telemetry.update({
                    'latitude': position.latitude_deg,
                    'longitude': position.longitude_deg,
                    'altitude_rel': position.relative_altitude_m,
                    'altitude_abs': position.absolute_altitude_m
                })
                break

            # Velocity data
            async for velocity in drone.telemetry.velocity_ned():
                telemetry.update({
                    'velocity_north': velocity.north_m_s,
                    'velocity_east': velocity.east_m_s,
                    'velocity_down': velocity.down_m_s
                })
                break

            # Battery data
            async for battery in drone.telemetry.battery():
                telemetry.update({
                    'battery_voltage': battery.voltage_v,
                    'battery_percent': battery.remaining_percent,
                    'battery_current': getattr(battery, 'current_a', 0.0)
                })
                break

            # Flight status
            async for armed in drone.telemetry.armed():
                telemetry['armed'] = armed
                break

            async for in_air in drone.telemetry.in_air():
                telemetry['in_air'] = in_air
                break

            # GPS data
            async for gps_info in drone.telemetry.gps_info():
                telemetry.update({
                    'gps_satellites': gps_info.num_satellites,
                    'gps_fix_type': gps_info.fix_type.name
                })
                break

        except Exception as e:
            logger.error(f"Error collecting telemetry: {e}")

        return telemetry

    def log_to_csv(self, data: Dict[str, Any]):
        """Write telemetry data to CSV file."""
        if self.csv_writer:
            # Fill missing fields with None
            row = {field: data.get(field) for field in self.csv_writer.fieldnames}
            self.csv_writer.writerow(row)
            self.csv_file_handle.flush()

    def get_flight_summary(self) -> Dict[str, Any]:
        """Generate flight summary statistics."""
        if not self.flight_data:
            return {}

        summary = {
            'flight_duration': None,
            'max_altitude': 0,
            'max_speed': 0,
            'distance_traveled': 0,
            'min_battery': 100,
            'max_satellites': 0
        }

        # Calculate flight duration
        if len(self.flight_data) > 1:
            start_time = datetime.fromisoformat(self.flight_data[0]['timestamp'])
            end_time = datetime.fromisoformat(self.flight_data[-1]['timestamp'])
            summary['flight_duration'] = str(end_time - start_time)

        # Calculate statistics
        for data in self.flight_data:
            if 'altitude_rel' in data and data['altitude_rel'] is not None:
                summary['max_altitude'] = max(summary['max_altitude'], data['altitude_rel'])

            if all(k in data for k in ['velocity_north', 'velocity_east', 'velocity_down']):
                speed = (data['velocity_north'] ** 2 + data['velocity_east'] ** 2 + data['velocity_down'] ** 2) ** 0.5
                summary['max_speed'] = max(summary['max_speed'], speed)

            if 'battery_percent' in data and data['battery_percent'] is not None:
                summary['min_battery'] = min(summary['min_battery'], data['battery_percent'])

            if 'gps_satellites' in data and data['gps_satellites'] is not None:
                summary['max_satellites'] = max(summary['max_satellites'], data['gps_satellites'])

        return summary
