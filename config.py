"""
Configuration module for drone settings.
"""

import logging
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)


class DroneConfig:
    """Configuration class for drone parameters."""

    def __init__(self, config_file: str = "config.yaml"):
        """Initialize configuration with default values."""
        self.config_file = config_file

        # Default configuration
        self.defaults = {
            'connection': {
                'string': 'udpin://0.0.0.0:14550',
                'timeout': 15
            },
            'flight': {
                'max_altitude': 50.0,
                'default_speed': 5.0,
                'takeoff_altitude': 10.0,
                'landing_speed': 1.0
            },
            'safety': {
                'min_battery_percent': 20.0,
                'max_wind_speed': 10.0,
                'geofence_radius': 100.0,
                'emergency_land_battery': 15.0,
                'max_horizontal_speed': 15.0,
                'max_vertical_speed': 5.0
            },
            'mission': {
                'waypoint_radius': 2.0,
                'hover_time': 3.0,
                'auto_continue': True
            }
        }

        self.config = self.defaults.copy()
        self.load_config()

    def load_config(self):
        """Load configuration from file if it exists."""
        config_path = Path(self.config_file)

        if config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    file_config = yaml.safe_load(f)

                    if file_config:
                        self.config.update(file_config)
                        logger.info(f"Configuration loaded from {self.config_file}")
            except Exception as e:
                logger.warning(f"Failed to load config file: {e}, using defaults")
        else:
            # Save defaults if config file does not exist
            self.save_config()

    def save_config(self):
        """Save current configuration to file."""
        try:
            with open(self.config_file, 'w') as f:
                yaml.dump(self.config, f, default_flow_style=False)
                logger.info(f"Configuration saved to {self.config_file}")
        except Exception as e:
            logger.error(f"Failed to save config file: {e}")

    @property
    def connection_string(self) -> str:
        """Get connection string."""
        return self.config['connection']['string']

    @property
    def max_altitude(self) -> float:
        """Get maximum allowed altitude."""
        return self.config['flight']['max_altitude']

    @property
    def takeoff_altitude(self) -> float:
        """Get default takeoff altitude."""
        return self.config['flight']['takeoff_altitude']

    @property
    def min_battery_percent(self) -> float:
        """Get minimum battery percentage for flight."""
        return self.config['safety']['min_battery_percent']

    @property
    def geofence_radius(self) -> float:
        """Get geofence radius in meters."""
        return self.config['safety']['geofence_radius']
