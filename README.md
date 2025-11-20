# ORCA-Air (Python)

## 🛩️ Simulation Environment Setup

This project uses **PX4 SITL** with **Gazebo** for drone simulation. Follow these steps to get started on Windows with WSL2:

### 1. Prerequisites

- **WSL2** with Ubuntu installed
- **Python 3** and **pip**
- **Git**

### 2. Install Dependencies

Open your WSL terminal and run:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install git python3-pip build-essential -y
```

### 3. Clone PX4 Autopilot

```bash
git clone https://github.com/PX4/PX4-Autopilot.git --recursive
cd PX4-Autopilot
```

Install PX4 dependencies:

```
bash Tools/setup/ubuntu.sh
```

### 4. Run the simulator

**QGroundControl:** Install QGroundControl on Windows. It should auto-detect the simulator.

**MAVSDK (Python):** Connect programmatically via `udp://:14550` to send commands and receive telemetry.

https://docs.px4.io/main/en/sim_gazebo_gz/

1. In WSL, find the Windows host IP

```
ip route show | grep -i default | awk '{ print $3}'
```

2. In WSL, start the simulator:

```bash
make px4_sitl gz_x500 PX4_GZ_WORLD=baylands
or
make px4_sitl gz_x500_mono_cam PX4_GZ_WORLD=baylands
or
make px4_sitl gz_x500 HEADLESS=1
```

3. In PX4 console:

```
mavlink stop-all
```

4. In PX4 console, start mavsdk server:

```
mavlink start -x -u 14550 -r 4000000 -t <WINDOWS_IP> -o 14550 -p
```

> 172.21.160.1, 172.26.128.1
mavlink start -x -u 14550 -r 4000000 -t 172.21.160.1 -o 14550 -p
mavlink start -x -u 14550 -r 4000000 -t 172.26.128.1 -o 14550 -p

5. Run the script.

### Troubleshooting

In Windows PowerShell (as Admin):

- `New-NetFirewallRule -DisplayName "MAVSDK UDP 14550 Inbound" -Direction Inbound -Protocol UDP -LocalPort 14550 -Action Allow`
- `New-NetFirewallRule -DisplayName "MAVSDK UDP 14550 Outbound" -Direction Outbound -Protocol UDP -LocalPort 14550 -Action Allow`
- Create an Outbound rule for the mavsdk server. It is already present in Inbound