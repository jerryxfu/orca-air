import asyncio
import logging

from config import DroneConfig
from commands.drone_controller import DroneController

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - [%(levelname)s] - %(message)s'
)

logger = logging.getLogger(__name__)


async def hover_demo():
    """Example: Simple takeoff, hover, and land."""
    config = DroneConfig()
    drone = DroneController(config.connection_string)

    try:
        # Connect to the drone
        await drone.connect()

        # Use drone.commands for basic operations
        await drone.commands.arm(force=False)
        await drone.commands.takeoff(target_altitude=2.5)
        await drone.commands.hold(duration=5.0)
        await drone.commands.land()

    except Exception as e:
        logger.error(f"Flight error: {e}")
    finally:
        await drone.disconnect()


async def offboard_demo():
    """Example: Offboard mode flight with velocity commands."""
    config = DroneConfig()
    drone = DroneController(config.connection_string)

    try:
        # Connect to the drone
        await drone.connect()

        await drone.commands.arm(force=False)
        await drone.commands.takeoff(target_altitude=2.5)
        await drone.commands.hold(duration=2.0)

        await drone.offboard.fly_forward(speed=3.0, duration=3.0)
        await drone.commands.hold(duration=2.0)
        await drone.offboard.fly_right(speed=3.0, duration=3.0)
        await drone.commands.hold(duration=2.0)
        await drone.offboard.fly_backward(speed=3.0, duration=3.0)
        await drone.commands.hold(duration=2.0)
        await drone.commands.fly_left(speed=3.0, duration=3.0)

        await drone.commands.hold(duration=2.0)
        await drone.commands.land()

    except Exception as e:
        logger.error(f"Flight error: {e}")
    finally:
        await drone.disconnect()


async def mission_demo():
    """Example: Run a predefined mission."""
    config = DroneConfig()
    drone = DroneController(config.connection_string)

    try:
        # Connect and run mission
        await drone.connect()
        await drone.run_mission()

    except Exception as e:
        logger.error(f"Mission error: {e}")
    finally:
        await drone.disconnect()


if __name__ == "__main__":
    # asyncio.run(simple_flight_example())
    asyncio.run(offboard_demo())
    # asyncio.run(mission_example())
