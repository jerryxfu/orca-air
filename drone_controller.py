"""
Drone Controller - Main class for controlling semi-autonomous drone operations.
"""

import asyncio
import logging

from mavsdk import System

from mission_planner import MissionPlanner
from safety_monitor import SafetyMonitor

logger = logging.getLogger(__name__)


class DroneController:
    """Main drone controller for semi-autonomous operations."""

    def __init__(self, connection_string: str = "udp://:14540"):
        """Initialize the drone controller."""
        self.drone = System()
        self.connection_string = connection_string
        self.mission_planner = MissionPlanner()
        self.safety_monitor = SafetyMonitor()
        self.is_connected = False
        self.is_armed = False
        self.current_altitude = 0.0

    async def connect(self):
        """Connect to the drone."""
        logger.info(f"Connecting to drone at {self.connection_string}")
        await self.drone.connect(system_address=self.connection_string)

        # Wait for connection
        async for state in self.drone.core.connection_state():
            if state.is_connected:
                logger.info("Drone connected successfully")
                self.is_connected = True
                break

        # Wait for drone to be ready
        async for health in self.drone.telemetry.health():
            if health.is_global_position_ok and health.is_home_position_ok:
                logger.info("Drone is ready")
                break

    async def disconnect(self):
        """Disconnect from the drone."""
        if self.is_armed:
            await self.land()
        logger.info("Disconnecting from drone")
        self.is_connected = False

    async def arm(self) -> bool:
        """Arm the drone."""
        try:
            logger.info("Arming drone")
            await self.drone.action.arm()
            self.is_armed = True
            return True
        except Exception as e:
            logger.error(f"Failed to arm drone: {e}")
            return False

    async def disarm(self) -> bool:
        """Disarm the drone."""
        try:
            logger.info("Disarming drone")
            await self.drone.action.disarm()
            self.is_armed = False
            return True
        except Exception as e:
            logger.error(f"Failed to disarm drone: {e}")
            return False

    async def takeoff(self, altitude: float = 10.0) -> bool:
        """Take off to specified altitude."""
        try:
            if not self.is_armed:
                await self.arm()

            logger.info(f"Taking off to {altitude}m")
            await self.drone.action.set_takeoff_altitude(altitude)
            await self.drone.action.takeoff()

            # Wait for takeoff to complete
            async for position in self.drone.telemetry.position():
                self.current_altitude = abs(position.relative_altitude_m)
                if self.current_altitude >= altitude * 0.9:  # 90% of target altitude
                    logger.info(f"Takeoff complete at {self.current_altitude}m")
                    break

            return True
        except Exception as e:
            logger.error(f"Takeoff failed: {e}")
            return False

    async def land(self) -> bool:
        """Land the drone."""
        try:
            logger.info("Landing drone")
            await self.drone.action.land()

            # Wait for landing to complete
            async for in_air in self.drone.telemetry.in_air():
                if not in_air:
                    logger.info("Landing complete")
                    await self.disarm()
                    break

            return True
        except Exception as e:
            logger.error(f"Landing failed: {e}")
            return False

    async def goto_position(self, latitude: float, longitude: float, altitude: float) -> bool:
        """Fly to a specific GPS position."""
        try:
            logger.info(f"Flying to position: {latitude}, {longitude}, {altitude}m")
            await self.drone.action.goto_location(latitude, longitude, altitude, 0)
            return True
        except Exception as e:
            logger.error(f"Failed to go to position: {e}")
            return False

    async def hover(self, duration: float = 5.0):
        """Hover in place for specified duration."""
        logger.info(f"Hovering for {duration} seconds")
        await asyncio.sleep(duration)

    async def run_mission(self):
        """Run the main semi-autonomous mission."""
        logger.info("Starting semi-autonomous mission")

        # Start safety monitoring
        safety_task = asyncio.create_task(self.safety_monitor.monitor(self.drone))

        try:
            # Basic mission sequence
            if not await self.takeoff(10.0):
                return

            # Execute waypoint mission
            waypoints = self.mission_planner.get_waypoints()
            for i, waypoint in enumerate(waypoints):
                logger.info(f"Flying to waypoint {i + 1}/{len(waypoints)}")
                lat, lon, alt = waypoint
                await self.goto_position(lat, lon, alt)
                await self.hover(3.0)  # Hover at each waypoint

                # Check safety conditions
                if not self.safety_monitor.is_safe():
                    logger.warning("Safety conditions violated, aborting mission")
                    break

            # Return to home and land
            logger.info("Mission complete, returning home")
            await self.drone.action.return_to_launch()

        except Exception as e:
            logger.error(f"Mission error: {e}")
        finally:
            safety_task.cancel()
            await self.land()

    async def get_telemetry(self) -> dict:
        """Get current telemetry data."""
        telemetry = {}

        async for position in self.drone.telemetry.position():
            telemetry['position'] = {
                'lat': position.latitude_deg,
                'lon': position.longitude_deg,
                'alt': position.relative_altitude_m
            }
            break

        async for battery in self.drone.telemetry.battery():
            telemetry['battery'] = {
                'voltage': battery.voltage_v,
                'remaining': battery.remaining_percent
            }
            break

        return telemetry
