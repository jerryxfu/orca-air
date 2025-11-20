import asyncio
from mavsdk import System
import logging

from commands.drone_commands import DroneCommands
from commands.offboard import OffboardCommands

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

    # Initialize command objects
    cmds = DroneCommands(drone)
    offboard = OffboardCommands(drone)

    # Execute flight commands using the new class-based structure
    await cmds.arm(force=False)
    await cmds.takeoff()
    await cmds.hold(2)
    await offboard.fly_forward(speed=1.0, duration=3.0)
    await offboard.hold_position(2)
    await offboard.fly_right(speed=1.0, duration=3.0)
    await offboard.hold_position(2)
    await offboard.fly_backward(speed=1.0, duration=3.0)
    await offboard.hold_position(2)
    await offboard.fly_left(speed=1.0, duration=3.0)
    await cmds.hold(2)
    await cmds.land()
    await cmds.disarm()


if __name__ == "__main__":
    asyncio.run(run())
