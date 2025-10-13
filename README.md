# ORCA-Air (Python)

## 🛩️ Simulation Environment Setup

This project uses **PX4 SITL** with **Gazebo** for drone simulation. Follow these steps to get started on Windows with WSL2:

### 1. Prerequisites

- **WSL2** with Ubuntu 22.04+ installed
- **Python 3** and **pip**
- **Git**

### 2. Install Dependencies

Open your WSL terminal and run:

```bash
sudo apt update && sudo apt upgrade -y

sudo apt install git python3-pip ninja-build libimage-exiftool-perl \
build-essential genromfs python3-empy python3-toml python3-numpy \
python3-yaml python3-dev python3-jinja2 python3-pygments \
python3-setuptools openjdk-17-jdk python3-packaging python3-opencv python3-pyqt5 -y
```

PX4-specific Python package

```bash
pip install pyulog
```

### 3. Clone PX4 Autopilot

```bash
git clone https://github.com/PX4/PX4-Autopilot.git --recursive
cd PX4-Autopilot
```

### 5. Launch the Simulator

For **Gazebo**:

https://docs.px4.io/main/en/sim_gazebo_gz/

```bash
make px4_sitl gz_x500_mono_cam_aruco
```

### 6. Connect a Ground Station

**Option A — QGroundControl:** Install QGroundControl on Windows. It should auto-detect the simulator.
**Option B — MAVSDK (Python):** Connect programmatically via `udp://:14540` to send commands and receive telemetry.