import asyncio
from mavsdk import System
import logging

import commands.commands as commands
import commands.offboard as offboard

logging.basicConfig(level=logging.INFO)

"""
What works (PX4 in WSL2, Python script on Windows):
1. In WSL: make px4_sitl gz_x500 (_baylands)
make px4_sitl gz_x500_baylands
2. In PX4 console: mavlink stop-all
3. Get Windows host IP: cat /etc/resolv.conf | grep nameserver
4. In PX4 console: mavlink start -x -u 14550 -r 4000000 -t <WINDOWS_IP> -o 14550 -p
mavlink start -x -u 14550 -r 4000000 -t 172.26.128.1 -o 14550 -p
5. In Windows PowerShell (as Admin):
   New-NetFirewallRule -DisplayName "MAVSDK UDP 14550" -Direction Inbound -Protocol UDP -LocalPort 14550 -Action Allow
6. Run the script (udpin://0.0.0.0:14550 to listen for PX4)
"""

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

    await commands.arm(drone)
    await commands.takeoff(drone)
    await asyncio.sleep(1)
    await offboard.fly_forward(drone, speed=1.0, duration=2.0)
    await offboard.fly_right(drone, speed=1.0, duration=2.0)
    await offboard.fly_backward(drone, speed=1.0, duration=2.0)
    await offboard.fly_left(drone, speed=1.0, duration=2.0)
    await asyncio.sleep(1)
    await commands.land(drone)
    # await commands.disarm(drone)


if __name__ == "__main__":
    asyncio.run(run())
