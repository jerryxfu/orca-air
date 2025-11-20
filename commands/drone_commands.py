"""Basic drone commands with completion waiting."""
import asyncio
import logging

from mavsdk import System
from mavsdk.telemetry import FlightMode

logger = logging.getLogger(__name__)


class DroneCommands:
    """Low-level drone command primitives."""

    def __init__(self, drone: System):
        """Initialize drone commands with a drone instance."""
        self.drone = drone
        self.logger = logging.getLogger(__name__)

    async def arm(self, force: bool = False, timeout: float = 10.0) -> bool:
        """
        Arm the drone and wait for confirmation.

        Args:
            force: Whether to force arm the drone
            timeout: Maximum time to wait for arming (seconds)

        Returns:
            True if armed successfully, False otherwise
        """
        try:
            if force:
                self.logger.warning("Forcing arming...")
                await self.drone.action.arm_force()
            else:
                async for health in self.drone.telemetry.health():
                    if not health.is_armable:
                        self.logger.warning("Drone is not armable yet. Waiting...")
                        async for status in self.drone.telemetry.status_text():
                            self.logger.info(status.text)
                            break
                        await asyncio.sleep(1)
                    else:
                        break

                self.logger.info("Arming drone...")
                await self.drone.action.arm()

            # Wait for armed confirmation
            start_time = asyncio.get_event_loop().time()
            async for armed in self.drone.telemetry.armed():
                if armed:
                    self.logger.info("✓ Drone armed")
                    return True
                if asyncio.get_event_loop().time() - start_time > timeout:
                    self.logger.error("Arming timeout")
                    return False

        except Exception as e:
            self.logger.error(f"Failed to arm: {e}")
            return False
        return False

    async def disarm(self, timeout: float = 10.0) -> bool:
        """
        Disarm the drone and wait for confirmation.

        Args:
            timeout: Maximum time to wait for disarming (seconds)

        Returns:
            True if disarmed successfully, False otherwise
        """
        try:
            if await self.drone.offboard.is_active():
                logger.info("Stopping offboard mode")
                await self.drone.offboard.stop()

            self.logger.info("Disarming drone...")
            await self.drone.action.disarm()

            # Wait for disarmed confirmation
            start_time = asyncio.get_event_loop().time()
            async for armed in self.drone.telemetry.armed():
                if not armed:
                    self.logger.info("✓ Drone disarmed")
                    return True
                if asyncio.get_event_loop().time() - start_time > timeout:
                    self.logger.error("Disarming timeout")
                    return False

        except Exception as e:
            self.logger.error(f"Failed to disarm: {e}")
            return False
        return False

    async def takeoff(self, target_altitude: float = 2.5, tolerance: float = 0.1, timeout: float = 30.0) -> bool:
        """
        Take off and wait until the target altitude is reached.

        Args:
            target_altitude: Target altitude in meters (relative)
            tolerance: Altitude tolerance in meters
            timeout: Maximum time to wait for takeoff (seconds)

        Returns:
            True if takeoff successful, False otherwise
        """
        try:
            self.logger.info(f"Taking off to {target_altitude}m...")
            await self.drone.action.set_takeoff_altitude(target_altitude)
            await self.drone.action.takeoff()

            # Wait for altitude to be reached
            start_time = asyncio.get_event_loop().time()
            async for position in self.drone.telemetry.position():
                current_alt = position.relative_altitude_m
                self.logger.info(f"Altitude: {current_alt:.1f}m / {target_altitude}m")

                # Consider reached if within tolerance
                if abs(current_alt - target_altitude) < tolerance or current_alt >= target_altitude:
                    self.logger.info(f"✓ Takeoff complete at {current_alt:.1f}m")
                    return True

                if asyncio.get_event_loop().time() - start_time > timeout:
                    self.logger.error("Takeoff timeout")
                    return False

        except Exception as e:
            self.logger.error(f"Takeoff failed: {e}")
            return False
        return False

    async def land(self, timeout: float = 15.0) -> bool:
        """
        Land the drone and wait until it's on the ground.

        Args:
            timeout: Maximum time to wait for landing (seconds)

        Returns:
            True if landed successfully, False otherwise
        """
        try:
            self.logger.info("Landing...")
            await self.drone.action.land()

            # Wait for landing confirmation
            start_time = asyncio.get_event_loop().time()
            async for in_air in self.drone.telemetry.in_air():
                if not in_air:
                    self.logger.info("✓ Landed successfully")
                    return True

                if asyncio.get_event_loop().time() - start_time > timeout:
                    self.logger.error("Landing timeout")
                    return False

        except Exception as e:
            self.logger.error(f"Landing failed: {e}")
            return False
        return False

    async def hold(self, duration: float) -> None:
        """
        Hold position for a specified duration.

        Args:
            duration: Time to hold in seconds
        """
        async for flight_mode in self.drone.telemetry.flight_mode():
            if flight_mode != FlightMode.HOLD:
                await self.drone.action.hold()
            break

        self.logger.info(f"Holding position for {duration}s...")
        await asyncio.sleep(duration)
        self.logger.info("✓ Hold complete")
