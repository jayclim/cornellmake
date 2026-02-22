# Biggies123 — IMU Gesture Recognition & Control

A gesture recognition system that uses a Raspberry Pi Zero 2W with an MPU6050 IMU sensor to detect hand gestures over Wi-Fi and trigger actions on a Mac (Spotify control, FaceTime calls, etc.).

The Pi reads 6-axis accelerometer + gyroscope data and streams it over UDP. The Mac receives the data, classifies the gesture using either a rule-based algorithm or an Edge Impulse neural network, and executes the mapped action.

## Architecture

```
Raspberry Pi Zero 2W          Wi-Fi (UDP)            Mac
┌──────────────────┐         ──────────►      ┌──────────────────┐
│  MPU6050 sensor   │    ax,ay,az,gx,gy,gz    │  Classification  │
│  → Python script  │      port 5005          │  → Action trigger│
└──────────────────┘                          └──────────────────┘
```

## Gestures

| Gesture  | Motion                         |
|----------|--------------------------------|
| circle   | Draw a circle in the air       |
| updown   | Move hand up and down          |
| side     | Swipe hand left and right      |
| come     | Beckoning "come here" motion   |
| wrist    | Flick wrist                    |
| idle     | No movement                    |

## Files

### Core — Live Inference & Control

**`ei_live.py`** — The main application. Receives live IMU data over UDP, classifies gestures, and triggers actions. Prompts to choose between AI model (Edge Impulse) or rule-based (math) classification, and between Spotify or FaceTime action modes. Uses a sliding window with a voting system to reduce false positives.

**`classify.py`** — Batch classifier that tests accuracy against all recorded gesture CSVs in the `gestures/` folder. Prints feature averages per class, runs the rule-based classifier against every sample, and reports accuracy with a confusion breakdown. Also includes a 3D playback visualization of one sample per class.

**`action_server.py`** — Standalone action server that listens on UDP port 5006 for gesture labels and triggers Spotify actions. Intended for use when classification runs on the Pi itself.

### Data Collection

**`udp.py`** — Simple recorder. Listens for IMU data on UDP port 5005 and saves everything to `saved_gesture.csv` until you press Ctrl+C. Used for recording long free-form gestures.

**`udp2.py`** — Batch gesture recorder for building training datasets. Press Enter to start a 1.5-second recording window, saves each sample as a separate CSV in `gestures/<shape>/`. Configurable gesture name, file prefix, starting number, and output folder at the top of the file. Drains stale UDP packets before each recording for clean data.

### 3D Visualization

**`live_3d.py`** — Real-time 3D visualization with gesture classification. Shows a rotating/translating box in the browser (via vpython) driven by live IMU data. Uses a complementary filter (gyroscope + accelerometer fusion) for smooth rotation, gravity removal for position tracking, and displays the classified gesture label above the box. Color changes per gesture.

**`live_3d_calibrated.py`** — Real-time 3D visualization focused on positional tracking. Runs a calibration phase on startup (hold the sensor still), then uses the complementary filter to properly separate rotation from translation. No classification overlay.

**`3d.py`** — Plays back a recorded gesture from `saved_gesture.csv` with the same complementary filter, gravity removal, and double integration pipeline as the live versions. Includes calibration from the first 100 samples of the CSV.

**`saved_3d.py`** — Simple 3D playback from `saved_gesture.csv`. Maps accelerometer data directly to box rotation without the complementary filter or position tracking.

### 2D Visualization

**`live_2d.py`** — Real-time 2D graphs in the browser (via vpython). Shows accelerometer and gyroscope data as scrolling line charts from live UDP data.

**`saved_2d.py`** — Plays back a recorded gesture from `saved_gesture.csv` as 2D accelerometer and gyroscope graphs.

### Models

**`model.eim`** / **`model2.eim`** / **`model3.eim`** — Edge Impulse compiled models (Mach-O arm64 binaries for Apple Silicon). These are the neural network classifiers exported from Edge Impulse Studio. Must be `chmod +x` before use.

## Setup

### Prerequisites

- Raspberry Pi Zero 2W with MPU6050 sensor, running a Python script that reads the IMU and sends `ax,ay,az,gx,gy,gz` over UDP to port 5005
- Mac on the same Wi-Fi network
- Python 3.12+

### Installation

```bash
python3 -m venv venv
source venv/bin/activate
pip install vpython
pip install 'setuptools<81'       # needed for vpython's pkg_resources
pip install edge_impulse_linux    # only needed for AI model mode
```

### Running

```bash
# Main app — gesture recognition with actions
python3 ei_live.py

# Record training data
python3 udp2.py

# Test classifier accuracy
python3 classify.py

# 3D visualization with live classification
python3 live_3d.py
```

## How the Rule-Based Classifier Works

The classifier analyzes the distribution of gyroscope energy across the three axes over a 1.5-second window:

1. **idle** — total gyroscope energy below threshold (sensor not moving)
2. **circle** — energy is *balanced* across all three axes (low standard deviation of axis ratios)
3. **side** — gyrZ (yaw) dominates over gyrY
4. **updown** — gyrY (pitch) dominates, with low accelerometer range
5. **come** — gyrY dominates, but with high accelerometer range on X/Z axes (the beckoning motion produces large linear acceleration)

This achieves 99.2% accuracy on the recorded dataset with ~10 lines of logic and zero dependencies.

## `gestures/` Folder Structure

```
gestures/
├── circle/     # circle_001.csv .. circle_053.csv
├── come/       # come_001.csv .. come_050.csv
├── idle/       # idle_001.csv .. idle_050.csv
├── side/       # side_001.csv .. side_050.csv
└── updown/     # updown_001.csv .. updown_050.csv
```

Each CSV contains a 1.5-second recording at ~40Hz with columns: `timestamp, accX, accY, accZ, gyrX, gyrY, gyrZ`.
