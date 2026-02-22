import csv
import time
from vpython import *

accel_graph = graph(title='Accelerometer Playback', xtitle='Time (s)', ytitle='Acceleration (g)',
                    width=800, height=300, ymin=-2, ymax=2)
ax_curve = gcurve(color=color.red, label='Accel X')
ay_curve = gcurve(color=color.green, label='Accel Y')
az_curve = gcurve(color=color.blue, label='Accel Z')

gyro_graph = graph(title='Gyroscope Playback', xtitle='Time (s)', ytitle='Angular Velocity (°/s)',
                   width=800, height=300, ymin=-250, ymax=250)
gx_curve = gcurve(color=color.red, label='Gyro X')
gy_curve = gcurve(color=color.green, label='Gyro Y')
gz_curve = gcurve(color=color.blue, label='Gyro Z')

print("Starting playback in 3 seconds...")
time.sleep(3)

with open('saved_gesture.csv', 'r') as file:
    reader = csv.reader(file)
    next(reader)

    for row in reader:
        rate(50)
        t = float(row[0])
        ax = float(row[1])
        ay = float(row[2])
        az = float(row[3])
        gx = float(row[4])
        gy = float(row[5])
        gz = float(row[6])

        ax_curve.plot(t, ax)
        ay_curve.plot(t, ay)
        az_curve.plot(t, az)

        gx_curve.plot(t, gx)
        gy_curve.plot(t, gy)
        gz_curve.plot(t, gz)

print("Playback complete!")
