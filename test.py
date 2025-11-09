import asyncio
from mavsdk import System
import logging

logging.basicConfig(level=logging.DEBUG)
# Run `hostname -I` to get the WSL IP address
HOSTNAME = "0.0.0.0"

"""
What works so far:
1. make px4_sitl gz_x500
2. mavlink stop-all
# ~~3. (in a second terminal) socat UDP4-LISTEN:14540,bind=0.0.0.0,reuseaddr,fork UDP4:127.0.0.1:14540~~
3. discover the host ip with cat /etc/resolv.conf | grep nameserver
# 14550: PX4 sends to MAVSDK, 14540: MAVSDK sends to PX4, -t: PX4 targets the host
4. mavlink start -u 14550 -r 4000000 -t 10.255.255.254 -p -o 14540
# 4. mavlink start -u 14540 -r 4000000 -t 10.255.255.254 -p
5. run the script
"""


async def run():
    drone = System()
    print("Attempting to connect to drone via UDP...")
    await drone.connect(system_address=f"udpin://{HOSTNAME}:14540")

    print("Waiting for drone to connect...")
    async for state in drone.core.connection_state():
        if state.is_connected:
            print("Connected to drone")
            break

    print("Waiting for drone to have a global position estimate...")
    async for health in drone.telemetry.health():
        print(f"Health: {health}")
        if health.is_global_position_ok and health.is_home_position_ok:
            print("Global position estimate OK")
            break

    print("-- Arming")
    await drone.action.arm()

    print("-- Taking off")
    await drone.action.takeoff()

    await asyncio.sleep(10)

    print("-- Landing")
    await drone.action.land()


if __name__ == "__main__":
    asyncio.run(run())
