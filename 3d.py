import csv
import time
import math
from vpython import *

scene = canvas(title='Calibrated 3D Gesture Playback', width=800, height=600)
hand_board = box(length=6, width=4, height=0.5, color=color.cyan, make_trail=True)

vx, vy, vz = 0.0, 0.0, 0.0
px, py, pz = 0.0, 0.0, 0.0
dt = 0.02
alpha = 0.98  # Complementary filter: 98% gyro, 2% accelerometer

print("Calibrating sensor baseline...")

# 1. CALIBRATION PHASE — collect gyro bias from first 100 samples
calib_gx, calib_gy, calib_gz = 0.0, 0.0, 0.0
num_calib = 0
last_ax, last_ay, last_az = 0.0, 0.0, 0.0

with open('saved_gesture.csv', 'r') as file:
    reader = csv.reader(file)
    next(reader)
    for row in reader:
        if num_calib < 100:
            calib_gx += float(row[4])
            calib_gy += float(row[5])
            calib_gz += float(row[6])
            last_ax = float(row[1])
            last_ay = float(row[2])
            last_az = float(row[3])
            num_calib += 1
        else:
            break

calib_gx /= num_calib
calib_gy /= num_calib
calib_gz /= num_calib

# Initialize orientation from accelerometer
roll = math.atan2(last_ay, last_az)
pitch = math.atan2(-last_ax, math.sqrt(last_ay**2 + last_az**2))

print(f"Calibration complete! Gyro bias: X={calib_gx:.2f}, Y={calib_gy:.2f}, Z={calib_gz:.2f}")
print("Starting playback in 3 seconds...")
time.sleep(3)

# 2. PLAYBACK PHASE
with open('saved_gesture.csv', 'r') as file:
    reader = csv.reader(file)
    next(reader)

    for i, row in enumerate(reader):
        if i < 100: continue
        rate(50)

        ax = float(row[1])
        ay = float(row[2])
        az = float(row[3])
        gx = float(row[4]) - calib_gx
        gy = float(row[5]) - calib_gy
        gz = float(row[6]) - calib_gz

        # COMPLEMENTARY FILTER — blend gyro integration with accel angles
        gyro_roll = roll + math.radians(gx) * dt
        gyro_pitch = pitch + math.radians(gy) * dt

        accel_roll = math.atan2(ay, az)
        accel_pitch = math.atan2(-ax, math.sqrt(ay**2 + az**2))

        roll = alpha * gyro_roll + (1 - alpha) * accel_roll
        pitch = alpha * gyro_pitch + (1 - alpha) * accel_pitch

        # Set rotation from filtered orientation
        grav_x = -math.sin(pitch)
        grav_y = math.sin(roll) * math.cos(pitch)
        grav_z = math.cos(roll) * math.cos(pitch)
        hand_board.up = vector(-grav_x, grav_z, -grav_y)

        # GRAVITY REMOVAL — subtract estimated gravity to isolate real movement
        lin_ax = (ax - grav_x) * 9.81
        lin_ay = (ay - grav_y) * 9.81
        lin_az = (az - grav_z) * 9.81

        # Deadband filter
        if abs(lin_ax) < 0.3: lin_ax = 0
        if abs(lin_ay) < 0.3: lin_ay = 0
        if abs(lin_az) < 0.3: lin_az = 0

        # First Integration: Velocity
        vx += lin_ax * dt
        vy += lin_ay * dt
        vz += lin_az * dt

        # Velocity damping
        vx *= 0.90
        vy *= 0.90
        vz *= 0.90

        # Second Integration: Position
        px += vx * dt
        py += vy * dt
        pz += vz * dt

        # Position damping
        px *= 0.98
        py *= 0.98
        pz *= 0.98

        hand_board.pos = vector(px * 10, py * 10, pz * 10)

print("Playback complete!")
