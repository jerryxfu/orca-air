"""
Safety Monitor - Handles safety checks and emergency procedures.
"""

import asyncio
import logging

from mavsdk import System

logger = logging.getLogger(__name__)


class SafetyMonitor:
    """Safety monitoring and emergency handling."""

    def __init__(self):
        """Initialize safety monitor."""
        self.is_monitoring = False
        self.safety_status = True
        self.home_position = None
        self.geofence_center = None
        self.geofence_radius = 100.0  # meters
        self.min_battery = 20.0  # percent
        self.emergency_battery = 15.0  # percent
        self.max_wind_speed = 10.0  # m/s

    async def monitor(self, drone: System):
        """Main safety monitoring loop."""
        self.is_monitoring = True
        logger.info("Safety monitoring started")

        try:
            while self.is_monitoring:
                await self.check_battery(drone)
                await self.check_position(drone)
                await self.check_weather(drone)
                await asyncio.sleep(1.0)  # Check every second
        except Exception as e:
            logger.error(f"Safety monitoring error: {e}")
        finally:
            logger.info("Safety monitoring stopped")

    def stop_monitoring(self):
        """Stop safety monitoring."""
        self.is_monitoring = False

    async def check_battery(self, drone: System):
        """Check battery levels and take action if low."""
        try:
            async for battery in drone.telemetry.battery():
                battery_percent = battery.remaining_percent

                if battery_percent <= self.emergency_battery:
                    logger.critical(f"EMERGENCY: Battery critically low ({battery_percent}%)")
                    await self.emergency_land(drone)
                    self.safety_status = False
                elif battery_percent <= self.min_battery:
                    logger.warning(f"Battery low ({battery_percent}%), consider returning to home")

                break  # Only get one reading
        except Exception as e:
            logger.error(f"Battery check failed: {e}")

    async def check_position(self, drone: System):
        """Check if drone is within geofence."""
        if not self.geofence_center:
            return

        try:
            async for position in drone.telemetry.position():
                distance = self.calculate_distance(
                    position.latitude_deg,
                    position.longitude_deg,
                    self.geofence_center[0],
                    self.geofence_center[1]
                )

                if distance > self.geofence_radius:
                    logger.warning(f"Geofence violation: {distance:.1f}m from center")
                    await self.return_to_geofence(drone)

                break  # Only get one reading
        except Exception as e:
            logger.error(f"Position check failed: {e}")

    async def check_weather(self, drone: System):
        """Check weather conditions (wind speed, etc.)."""
        try:
            # Note: Wind speed telemetry might not be available on all systems
            # This is a placeholder for weather monitoring
            pass
        except Exception as e:
            logger.error(f"Weather check failed: {e}")

    async def emergency_land(self, drone: System):
        """Execute emergency landing procedure."""
        logger.critical("Executing emergency landing")
        try:
            await drone.action.land()
        except Exception as e:
            logger.error(f"Emergency landing failed: {e}")

    async def return_to_geofence(self, drone: System):
        """Return drone to within geofence."""
        if self.geofence_center:
            logger.warning("Returning to geofence center")
            try:
                await drone.action.goto_location(
                    self.geofence_center[0],
                    self.geofence_center[1],
                    20.0,  # altitude
                    0  # yaw
                )
            except Exception as e:
                logger.error(f"Return to geofence failed: {e}")

    def set_geofence(self, center_lat: float, center_lon: float, radius: float):
        """Set geofence parameters."""
        self.geofence_center = (center_lat, center_lon)
        self.geofence_radius = radius
        logger.info(f"Geofence set: center=({center_lat}, {center_lon}), radius={radius}m")

    def set_battery_limits(self, min_battery: float, emergency_battery: float):
        """Set battery safety limits."""
        self.min_battery = min_battery
        self.emergency_battery = emergency_battery
        logger.info(f"Battery limits set: min={min_battery}%, emergency={emergency_battery}%")

    def is_safe(self) -> bool:
        """Check if current conditions are safe."""
        return self.safety_status

    @staticmethod
    def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two GPS coordinates in meters."""
        import math

        # Haversine formula
        R = 6371000  # Earth's radius in meters

        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)

        a = (math.sin(delta_lat / 2) * math.sin(delta_lat / 2) +
             math.cos(lat1_rad) * math.cos(lat2_rad) *
             math.sin(delta_lon / 2) * math.sin(delta_lon / 2))
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        return R * c
