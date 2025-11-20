"""
Drone Controller - Main class for controlling semi-autonomous drone operations.
"""

import asyncio
import logging

from mavsdk import System

from mission_planner import MissionPlanner
from safety_monitor import SafetyMonitor
from commands.drone_commands import DroneCommands
from commands.offboard import OffboardCommands

logger = logging.getLogger(__name__)


class DroneController:
    """Main drone controller for semi-autonomous operations."""

    def __init__(self, connection_string: str = "udpin://0.0.0.0:14550"):
        """Initialize the drone controller."""
        self.drone = System()
        self.connection_string = connection_string
        self.commands = None  # initialized after connection
        self.offboard = None  # initialized after connection
        self.mission_planner = MissionPlanner()
        self.safety_monitor = SafetyMonitor()
        self.is_connected = False
        self.current_altitude = 0.0

    async def connect(self):
        """Connect to the drone."""
        logger.info(f"Connecting to drone at {self.connection_string}...")
        await self.drone.connect(system_address=self.connection_string)

        # Wait for connection
        async for state in self.drone.core.connection_state():
            if state.is_connected:
                logger.info("✓ Drone connected successfully")
                self.is_connected = True
                break

        # Wait for drone to be ready
        async for health in self.drone.telemetry.health():
            if health.is_global_position_ok and health.is_home_position_ok:
                logger.info("✓ Drone is ready")
                break

        self.commands = DroneCommands(self.drone)
        self.offboard = OffboardCommands(self.drone)

    async def disconnect(self):
        """Disconnect from the drone."""
        # Check if armed and land if needed
        async for armed in self.drone.telemetry.armed():
            if armed and self.commands:
                await self.commands.land()
            break
        logger.info("Disconnecting from drone")
        self.is_connected = False

    async def goto_position(self, latitude: float, longitude: float, altitude: float) -> bool:
        """Fly to a specific GPS position."""
        try:
            logger.info(f"Flying to position: {latitude}, {longitude}, {altitude}m")
            await self.drone.action.goto_location(latitude, longitude, altitude, 0)
            return True
        except Exception as e:
            logger.error(f"Failed to go to position: {e}")
            return False

    async def run_mission(self):
        """Run the main autonomous mission."""
        logger.info("Starting autonomous mission")

        # Start safety monitoring
        safety_task = asyncio.create_task(self.safety_monitor.monitor(self.drone))

        try:
            # Basic mission sequence
            if not await self.commands.arm():
                return

            if not await self.commands.takeoff(10.0):
                return

            # Execute waypoint mission
            waypoints = self.mission_planner.get_waypoints()
            for i, waypoint in enumerate(waypoints):
                logger.info(f"Flying to waypoint {i + 1}/{len(waypoints)}")
                lat, lon, alt = waypoint
                await self.goto_position(lat, lon, alt)
                await self.commands.hold(3.0)  # Hover at each waypoint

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
            await self.commands.land()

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
