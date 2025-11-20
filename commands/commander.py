"""Basic drone commands with completion waiting."""
import asyncio
import logging

from mavsdk import System
from mavsdk.telemetry import FlightMode

logger = logging.getLogger(__name__)


async def arm(drone: System, force: bool, timeout: float = 10.0) -> bool:
    """
    Arm the drone and wait for confirmation.

    Args:
        drone: MAVSDK System instance
        timeout: Maximum time to wait for arming (seconds)

    Returns:
        True if armed successfully, False otherwise
    """
    try:
        if force:
            logger.warning("Forcing arming...")
            await drone.action.arm_force()
        else:
            async for health in drone.telemetry.health():
                if not health.is_armable:
                    logger.warning("Drone is not armable yet. Waiting...")
                    logger.info(drone.telemetry.status_text())
                    await asyncio.sleep(1)
                else:
                    break

            logger.info("Arming drone...")
            await drone.action.arm()

        # Wait for armed confirmation
        start_time = asyncio.get_event_loop().time()
        async for armed in drone.telemetry.armed():
            if armed:
                logger.info("✓ Drone armed")
                return True
            if asyncio.get_event_loop().time() - start_time > timeout:
                logger.error("Arming timeout")
                return False

    except Exception as e:
        logger.error(f"Failed to arm: {e}")
        return False
    return False


async def disarm(drone: System, timeout: float = 10.0) -> bool:
    """
    Disarm the drone and wait for confirmation.

    Args:
        drone: MAVSDK System instance
        timeout: Maximum time to wait for disarming (seconds)

    Returns:
        True if disarmed successfully, False otherwise
    """
    try:
        logger.info("Disarming drone...")
        await drone.action.disarm()

        # Wait for disarmed confirmation
        start_time = asyncio.get_event_loop().time()
        async for armed in drone.telemetry.armed():
            if not armed:
                logger.info("✓ Drone disarmed")
                return True
            if asyncio.get_event_loop().time() - start_time > timeout:
                logger.error("Disarming timeout")
                return False

    except Exception as e:
        logger.error(f"Failed to disarm: {e}")
        return False
    return False


async def takeoff(drone: System, target_altitude: float = 2.5, tolerance: float = 0.2, timeout: float = 30.0) -> bool:
    """
    Take off and wait until the target altitude is reached.

    Args:
        drone: MAVSDK System instance
        target_altitude: Target altitude in meters (relative)
        timeout: Maximum time to wait for takeoff (seconds)

    Returns:
        True if takeoff successful, False otherwise
    """
    try:
        logger.info(f"Taking off to {target_altitude}m...")
        await drone.action.set_takeoff_altitude(target_altitude)
        await drone.action.takeoff()

        # Wait for altitude to be reached
        start_time = asyncio.get_event_loop().time()
        async for position in drone.telemetry.position():
            current_alt = position.relative_altitude_m
            logger.info(f"Altitude: {current_alt:.1f}m / {target_altitude}m")

            # Consider reached if within tolerance
            if abs(current_alt - target_altitude) < tolerance or current_alt >= target_altitude:
                logger.info(f"✓ Takeoff complete at {current_alt:.1f}m")
                return True

            if asyncio.get_event_loop().time() - start_time > timeout:
                logger.error("Takeoff timeout")
                return False

    except Exception as e:
        logger.error(f"Takeoff failed: {e}")
        return False
    return False


async def land(drone: System, timeout: float = 15.0) -> bool:
    """
    Land the drone and wait until it's on the ground.

    Args:
        drone: MAVSDK System instance
        timeout: Maximum time to wait for landing (seconds)

    Returns:
        True if landed successfully, False otherwise
    """
    try:
        # if await drone.offboard.is_active():
        #     logger.info("Stopping offboard mode")
        #     await drone.offboard.stop()
        logger.info("Landing...")
        await drone.action.land()

        # Wait for landing confirmation
        start_time = asyncio.get_event_loop().time()
        async for in_air in drone.telemetry.in_air():
            if not in_air:
                logger.info("✓ Landed successfully")
                return True

            if asyncio.get_event_loop().time() - start_time > timeout:
                logger.error("Landing timeout")
                return False

    except Exception as e:
        logger.error(f"Landing failed: {e}")
        return False
    return False


async def hold(drone: System, duration: float) -> None:
    """
    Hold position for a specified duration.

    Args:
        drone: MAVSDK System instance
        duration: Time to hold in seconds
    """
    async for flight_mode in drone.telemetry.flight_mode():
        if flight_mode != FlightMode.HOLD:
            await drone.action.hold()
        break

    logger.info(f"Holding position for {duration}s...")
    await asyncio.sleep(duration)
    logger.info("✓ Hold complete")
