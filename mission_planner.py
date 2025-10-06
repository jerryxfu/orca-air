"""
Mission Planner - Handles waypoint generation and mission planning.
"""

import json
import logging
from pathlib import Path
from typing import List, Tuple

logger = logging.getLogger(__name__)


class MissionPlanner:
    """Mission planning and waypoint management."""

    def __init__(self, mission_file: str = "mission.json"):
        """Initialize mission planner."""
        self.mission_file = mission_file
        self.waypoints = []
        self.home_position = None
        self.load_mission()

    def load_mission(self):
        """Load mission from file or create default."""
        mission_path = Path(self.mission_file)
        if mission_path.exists():
            try:
                with open(mission_path, 'r') as f:
                    mission_data = json.load(f)
                    self.waypoints = mission_data.get('waypoints', [])
                    self.home_position = mission_data.get('home_position')
                    logger.info(f"Mission loaded: {len(self.waypoints)} waypoints")
            except Exception as e:
                logger.error(f"Failed to load mission: {e}")
                self.create_default_mission()
        else:
            self.create_default_mission()

    def create_default_mission(self):
        """Create a simple default mission for testing."""
        # Default square pattern (relative to home)
        self.waypoints = [
            (47.398039859999997, 8.5455725400000002, 15.0),  # Point 1
            (47.398139859999997, 8.5455725400000002, 15.0),  # Point 2
            (47.398139859999997, 8.5456725400000002, 15.0),  # Point 3
            (47.398039859999997, 8.5456725400000002, 15.0),  # Point 4
        ]
        logger.info("Created default square mission pattern")
        self.save_mission()

    def save_mission(self):
        """Save current mission to file."""
        try:
            mission_data = {
                'waypoints': self.waypoints,
                'home_position': self.home_position,
                'created_by': 'MAVSDK Semi-Autonomous Drone',
                'description': 'Waypoint mission for semi-autonomous flight'
            }
            with open(self.mission_file, 'w') as f:
                json.dump(mission_data, f, indent=2)
                logger.info(f"Mission saved to {self.mission_file}")
        except Exception as e:
            logger.error(f"Failed to save mission: {e}")

    def get_waypoints(self) -> List[Tuple[float, float, float]]:
        """Get list of waypoints (lat, lon, alt)."""
        return self.waypoints.copy()

    def add_waypoint(self, latitude: float, longitude: float, altitude: float):
        """Add a new waypoint to the mission."""
        self.waypoints.append((latitude, longitude, altitude))
        logger.info(f"Added waypoint: {latitude}, {longitude}, {altitude}m")

    def clear_waypoints(self):
        """Clear all waypoints."""
        self.waypoints.clear()
        logger.info("All waypoints cleared")

    def generate_survey_pattern(self,
                                center_lat: float,
                                center_lon: float,
                                width: float,
                                height: float,
                                altitude: float,
                                spacing: float = 20.0):
        """Generate a survey/lawnmower pattern."""
        self.clear_waypoints()

        # Convert meters to degrees (approximate)
        lat_deg_per_m = 1.0 / 111320.0
        lon_deg_per_m = 1.0 / (111320.0 * abs(center_lat))

        # Calculate corners
        half_width = width / 2
        half_height = height / 2

        start_lat = center_lat - (half_height * lat_deg_per_m)
        end_lat = center_lat + (half_height * lat_deg_per_m)
        start_lon = center_lon - (half_width * lon_deg_per_m)
        end_lon = center_lon + (half_width * lon_deg_per_m)

        # Generate lawnmower pattern
        current_lat = start_lat
        going_right = True

        while current_lat <= end_lat:
            if going_right:
                self.add_waypoint(current_lat, start_lon, altitude)
                self.add_waypoint(current_lat, end_lon, altitude)
            else:
                self.add_waypoint(current_lat, end_lon, altitude)
                self.add_waypoint(current_lat, start_lon, altitude)

            current_lat += spacing * lat_deg_per_m
            going_right = not going_right

        logger.info(f"Generated survey pattern: {len(self.waypoints)} waypoints")

    def generate_orbit_pattern(self,
                               center_lat: float,
                               center_lon: float,
                               radius: float,
                               altitude: float,
                               num_points: int = 8):
        """Generate a circular orbit pattern."""
        import math

        self.clear_waypoints()

        # Convert radius from meters to degrees
        lat_deg_per_m = 1.0 / 111320.0
        lon_deg_per_m = 1.0 / (111320.0 * abs(center_lat))

        for i in range(num_points):
            angle = (2 * math.pi * i) / num_points
            lat = center_lat + (radius * math.sin(angle) * lat_deg_per_m)
            lon = center_lon + (radius * math.cos(angle) * lon_deg_per_m)
            self.add_waypoint(lat, lon, altitude)

        logger.info(f"Generated orbit pattern: {num_points} waypoints")

    def set_home_position(self, latitude: float, longitude: float, altitude: float = 0.0):
        """Set the home position for the mission."""
        self.home_position = (latitude, longitude, altitude)
        logger.info(f"Home position set: {latitude}, {longitude}, {altitude}m")
