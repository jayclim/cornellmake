import socket
import math
from vpython import *

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", 5005))

scene = canvas(title='Live Calibrated 3D Hand Tracking', width=800, height=600)
hand_board = box(length=6, width=4, height=0.5, color=color.orange, make_trail=True)

vx, vy, vz = 0.0, 0.0, 0.0
px, py, pz = 0.0, 0.0, 0.0
dt = 0.02
alpha = 0.98  # Complementary filter: 98% gyro, 2% accelerometer

# CALIBRATION PHASE — collect gyro bias while sensor is still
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

# Initialize orientation from accelerometer
roll = math.atan2(last_ay, last_az)
pitch = math.atan2(-last_ax, math.sqrt(last_ay**2 + last_az**2))

print(f"Calibration complete! Gyro bias: X={calib_gx:.2f}, Y={calib_gy:.2f}, Z={calib_gz:.2f}")
print("Move your hand!")

# LIVE TRACKING PHASE
while True:
    rate(50)
    data, addr = sock.recvfrom(1024)
    ax, ay, az, gx, gy, gz = map(float, data.decode().split(','))

    # Remove gyro bias
    gx -= calib_gx
    gy -= calib_gy
    gz -= calib_gz

    # COMPLEMENTARY FILTER — blend gyro integration (smooth) with accel angles (stable)
    gyro_roll = roll + math.radians(gx) * dt
    gyro_pitch = pitch + math.radians(gy) * dt

    accel_roll = math.atan2(ay, az)
    accel_pitch = math.atan2(-ax, math.sqrt(ay**2 + az**2))

    roll = alpha * gyro_roll + (1 - alpha) * accel_roll
    pitch = alpha * gyro_pitch + (1 - alpha) * accel_pitch

    # Set rotation from the filtered orientation
    grav_x = -math.sin(pitch)
    grav_y = math.sin(roll) * math.cos(pitch)
    grav_z = math.cos(roll) * math.cos(pitch)
    hand_board.up = vector(-grav_x, grav_z, -grav_y)

    # GRAVITY REMOVAL — subtract the estimated gravity to isolate real movement
    lin_ax = (ax - grav_x) * 9.81
    lin_ay = (ay - grav_y) * 9.81
    lin_az = (az - grav_z) * 9.81

    # Deadband filter
    # if abs(lin_ax) < 0.3: lin_ax = 0
    # if abs(lin_ay) < 0.3: lin_ay = 0
    # if abs(lin_az) < 0.3: lin_az = 0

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
