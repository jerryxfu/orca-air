#!/usr/bin/env python3
"""
Main entry point for the semi-autonomous drone system.
"""

import asyncio
import logging

from config import DroneConfig
from drone_controller import DroneController

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def main():
    """Main application entry point."""
    try:
        # Load configuration
        config = DroneConfig()

        # Initialize drone controller
        drone = DroneController(config.connection_string)

        # Connect to drone
        await drone.connect()

        # Run the main mission loop
        await drone.run_mission()

    except KeyboardInterrupt:
        logger.info("Mission interrupted by user")
    except Exception as e:
        logger.error(f"Mission failed: {e}")
    finally:
        if 'drone' in locals():
            await drone.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
