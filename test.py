import asyncio
from mavsdk import System
import logging

import commands.commands as cmds
import commands.offboard as offboard

logging.basicConfig(level=logging.INFO)

HOSTNAME = "0.0.0.0"


async def run():
    drone = System()
    print(f"Attempting to connect to drone at {HOSTNAME}:14550...")
    await drone.connect(system_address=f"udpin://{HOSTNAME}:14550")

    print("Waiting for drone to connect...")
    async for state in drone.core.connection_state():
        if state.is_connected:
            print("✓ Connected to drone")
            break

    print("Waiting for drone to have a global position estimate...")
    async for health in drone.telemetry.health():
        print(f"Health: {health}")
        if health.is_global_position_ok and health.is_home_position_ok:
            print("✓ Global position estimate OK")
            break

    await cmds.arm(drone, force=False)
    await cmds.takeoff(drone)
    await cmds.hold(drone, 2)
    await offboard.fly_forward(drone, speed=1.0, duration=3.0)
    await offboard.hold_position(drone, 2)
    await offboard.fly_right(drone, speed=1.0, duration=3.0)
    await offboard.hold_position(drone, 2)
    await offboard.fly_backward(drone, speed=1.0, duration=3.0)
    await offboard.hold_position(drone, 2)
    await offboard.fly_left(drone, speed=1.0, duration=3.0)
    await cmds.hold(drone, 2)
    await cmds.land(drone)
    await cmds.disarm(drone)


if __name__ == "__main__":
    asyncio.run(run())
