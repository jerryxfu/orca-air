"""Movement commands using offboard mode."""
import asyncio
import logging

from mavsdk import System
from mavsdk.offboard import VelocityNedYaw
from mavsdk.telemetry import FlightMode

logger = logging.getLogger(__name__)


async def fly_velocity(
    drone: System,
    velocity_north: float,
    velocity_east: float,
    velocity_down: float,
    yaw_deg: float,
    duration: float
) -> bool:
    """
    Fly with specified velocities in NED frame.

    Args:
        drone: MAVSDK System instance
        velocity_north: Velocity in North direction (m/s)
        velocity_east: Velocity in East direction (m/s)
        velocity_down: Velocity in Down direction (m/s, positive = down)
        yaw_deg: Yaw angle in degrees
        duration: How long to maintain velocity (seconds)

    Returns:
        True if successful
    """
    try:
        logger.info(f"Flying with velocity [N:{velocity_north}, E:{velocity_east}, D:{velocity_down}] for {duration}s")
        await drone.offboard.set_velocity_ned(
            VelocityNedYaw(velocity_north, velocity_east, velocity_down, yaw_deg)
        )
        # Start offboard mode if not already started
        # async for flight_mode in drone.telemetry.flight_mode():
        #     if flight_mode != FlightMode.OFFBOARD:
        #         await drone.offboard.start()
        #         logger.info("✓ Offboard mode started")
        #     break
        #
        # end_time = asyncio.get_event_loop().time() + duration
        # while asyncio.get_event_loop().time() < end_time:
        #     await drone.offboard.set_velocity_ned(
        #         VelocityNedYaw(velocity_north, velocity_east, velocity_down, yaw_deg)
        #     )

        if not await drone.offboard.is_active():
            await drone.offboard.start()
            logger.info("✓ Offboard mode started")

        await asyncio.sleep(duration)
        logger.info("✓ Velocity command complete")
        return True
    except Exception as e:
        logger.error(f"Velocity command failed: {e}")
        return False


async def fly_forward(drone: System, speed: float, duration: float) -> bool:
    """Fly forward (North) at a specified speed."""
    return await fly_velocity(drone, speed, 0.0, 0.0, 0.0, duration)


async def fly_backward(drone: System, speed: float, duration: float) -> bool:
    """Fly backward (South) at a specified speed."""
    return await fly_velocity(drone, -speed, 0.0, 0.0, 0.0, duration)


async def fly_right(drone: System, speed: float, duration: float) -> bool:
    """Fly right (East) at a specified speed."""
    return await fly_velocity(drone, 0.0, speed, 0.0, 0.0, duration)


async def fly_left(drone: System, speed: float, duration: float) -> bool:
    """Fly left (West) at a specified speed."""
    return await fly_velocity(drone, 0.0, -speed, 0.0, 0.0, duration)


async def rotate(drone: System, yaw_deg: float, duration: float) -> bool:
    """
    Rotate to a specified yaw angle.

    Args:
        drone: MAVSDK System instance
        yaw_deg: Target yaw in degrees (0 = North, 90 = East)
        duration: Time to complete rotation (seconds)
    """
    return await fly_velocity(drone, 0.0, 0.0, 0.0, yaw_deg, duration)


async def fly_to_position(
    drone: System,
    latitude: float,
    longitude: float,
    altitude: float,
    tolerance: float = 2.0,
    timeout: float = 60.0
) -> bool:
    """
    Fly to GPS position and wait until reached.

    Args:
        drone: MAVSDK System instance
        latitude: Target latitude (degrees)
        longitude: Target longitude (degrees)
        altitude: Target altitude (meters, absolute)
        tolerance: Distance tolerance in meters
        timeout: Maximum time to reach position (seconds)

    Returns:
        True if position reached, False otherwise
    """
    try:
        logger.info(f"Flying to position [{latitude:.6f}, {longitude:.6f}] at {altitude}m")
        await drone.action.goto_location(latitude, longitude, altitude, 0)

        # Calculate distance and wait until close enough
        start_time = asyncio.get_event_loop().time()
        async for position in drone.telemetry.position():
            # Simple distance check (not accurate for large distances)
            lat_diff = abs(position.latitude_deg - latitude)
            lon_diff = abs(position.longitude_deg - longitude)
            alt_diff = abs(position.absolute_altitude_m - altitude)

            # Rough distance in meters (works for small distances)
            distance = ((lat_diff * 111000) ** 2 + (lon_diff * 111000) ** 2 + alt_diff ** 2) ** 0.5

            logger.info(f"Distance to target: {distance:.1f}m")

            if distance < tolerance:
                logger.info(f"✓ Position reached (within {tolerance}m)")
                return True

            if asyncio.get_event_loop().time() - start_time > timeout:
                logger.error("Position timeout")
                return False

    except Exception as e:
        logger.error(f"Goto position failed: {e}")
        return False
    return False


async def hold_position(drone: System, duration: float) -> None:
    """
    Hold position while in offboard mode by sending zero velocity.

    Args:
        drone: MAVSDK System instance
        duration: Time to hold in seconds
    """
    logger.info(f"Holding position for {duration}s (offboard)...")

    # Send zero velocity to hold position
    end_time = asyncio.get_event_loop().time() + duration
    while asyncio.get_event_loop().time() < end_time:
        await drone.offboard.set_velocity_ned(
            VelocityNedYaw(0.0, 0.0, 0.0, 0.0)
        )
        await asyncio.sleep(0.05)

    logger.info("✓ Hold complete")
