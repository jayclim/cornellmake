import socket
import math
from collections import deque
from vpython import *

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", 5005))

scene = canvas(title='Live 3D Hand Tracking + Gesture Classification', width=800, height=600)
hand_board = box(length=6, width=4, height=0.5, color=color.orange, make_trail=True)
label_text = label(pos=vector(0, 5, 0), text='Calibrating...', height=20, color=color.white, box=False)

WINDOW = 50
buffer = deque(maxlen=WINDOW)
dt = 0.02
alpha = 0.98

GESTURE_COLORS = {
    "idle": color.white,
    "circle": color.cyan,
    "side": color.magenta,
    "updown": color.yellow,
    "come": color.green,
}

def classify(buf):
    ax = [r[0] for r in buf]
    az = [r[2] for r in buf]
    gx = [r[3] for r in buf]
    gy = [r[4] for r in buf]
    gz = [r[5] for r in buf]

    mean_abs = lambda vals: sum(abs(v) for v in vals) / len(vals)
    rng = lambda vals: max(vals) - min(vals)
    gx_abs, gy_abs, gz_abs = mean_abs(gx), mean_abs(gy), mean_abs(gz)
    total = gx_abs + gy_abs + gz_abs

    if total < 20:
        return "idle"

    gx_r, gy_r, gz_r = gx_abs / total, gy_abs / total, gz_abs / total
    mean_r = (gx_r + gy_r + gz_r) / 3
    balance = math.sqrt(((gx_r - mean_r)**2 + (gy_r - mean_r)**2 + (gz_r - mean_r)**2) / 3)

    if balance < 0.12:
        return "circle"
    if gz_r > gy_r:
        return "side"
    if rng(az) > 3.2 or rng(ax) > 2.2:
        return "come"
    return "updown"

# CALIBRATION PHASE
print("Calibrating... hold the sensor still!")
calib_gx, calib_gy, calib_gz = 0.0, 0.0, 0.0
num_calib = 100
last_ax, last_ay, last_az = 0.0, 0.0, 0.0

for i in range(num_calib):
    data, addr = sock.recvfrom(1024)
    ax, ay, az, gx, gy, gz = map(float, data.decode().split(','))
    calib_gx += gx
    calib_gy += gy
    calib_gz += gz
    last_ax, last_ay, last_az = ax, ay, az

calib_gx /= num_calib
calib_gy /= num_calib
calib_gz /= num_calib

roll = math.atan2(last_ay, last_az)
pitch = math.atan2(-last_ax, math.sqrt(last_ay**2 + last_az**2))

vx, vy, vz = 0.0, 0.0, 0.0
px, py, pz = 0.0, 0.0, 0.0

print(f"Calibration complete! Gyro bias: X={calib_gx:.2f}, Y={calib_gy:.2f}, Z={calib_gz:.2f}")
label_text.text = "IDLE"

# LIVE TRACKING PHASE
while True:
    rate(50)
    data, addr = sock.recvfrom(1024)
    ax, ay, az, gx, gy, gz = map(float, data.decode().split(','))

    raw_gx, raw_gy, raw_gz = gx, gy, gz
    gx -= calib_gx
    gy -= calib_gy
    gz -= calib_gz

    # Complementary filter
    gyro_roll = roll + math.radians(gx) * dt
    gyro_pitch = pitch + math.radians(gy) * dt
    accel_roll = math.atan2(ay, az)
    accel_pitch = math.atan2(-ax, math.sqrt(ay**2 + az**2))
    roll = alpha * gyro_roll + (1 - alpha) * accel_roll
    pitch = alpha * gyro_pitch + (1 - alpha) * accel_pitch

    # Rotation from filtered orientation
    grav_x = -math.sin(pitch)
    grav_y = math.sin(roll) * math.cos(pitch)
    grav_z = math.cos(roll) * math.cos(pitch)
    hand_board.up = vector(-grav_x, grav_z, -grav_y)

    # Gravity removal for position tracking
    lin_ax = (ax - grav_x) * 9.81
    lin_ay = (ay - grav_y) * 9.81
    lin_az = (az - grav_z) * 9.81

    if abs(lin_ax) < 0.3: lin_ax = 0
    if abs(lin_ay) < 0.3: lin_ay = 0
    if abs(lin_az) < 0.3: lin_az = 0

    vx += lin_ax * dt
    vy += lin_ay * dt
    vz += lin_az * dt

    vx *= 0.90
    vy *= 0.90
    vz *= 0.90

    px += vx * dt
    py += vy * dt
    pz += vz * dt

    px *= 0.98
    py *= 0.98
    pz *= 0.98

    hand_board.pos = vector(px * 10, py * 10, pz * 10)
    label_text.pos = hand_board.pos + vector(0, 5, 0)

    # Classify using raw gyro values (before bias removal)
    buffer.append((ax, ay, az, raw_gx, raw_gy, raw_gz))
    if len(buffer) == WINDOW:
        gesture = classify(buffer)
        label_text.text = gesture.upper()
        label_text.color = GESTURE_COLORS.get(gesture, color.white)
        hand_board.color = GESTURE_COLORS.get(gesture, color.orange)
