import socket
from vpython import *

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", 5005))

accel_graph = graph(title='Live Accelerometer', xtitle='Sample', ytitle='Acceleration (g)',
                    width=800, height=300, ymin=-2, ymax=2)
ax_curve = gcurve(color=color.red, label='Accel X')
ay_curve = gcurve(color=color.green, label='Accel Y')
az_curve = gcurve(color=color.blue, label='Accel Z')

gyro_graph = graph(title='Live Gyroscope', xtitle='Sample', ytitle='Angular Velocity (°/s)',
                   width=800, height=300, ymin=-250, ymax=250)
gx_curve = gcurve(color=color.red, label='Gyro X')
gy_curve = gcurve(color=color.green, label='Gyro Y')
gz_curve = gcurve(color=color.blue, label='Gyro Z')

print("Waiting for Raspberry Pi data...")

counter = 0
while True:
    rate(50)
    data, addr = sock.recvfrom(1024)
    ax, ay, az, gx, gy, gz = map(float, data.decode().split(','))

    ax_curve.plot(counter, ax)
    ay_curve.plot(counter, ay)
    az_curve.plot(counter, az)

    gx_curve.plot(counter, gx)
    gy_curve.plot(counter, gy)
    gz_curve.plot(counter, gz)
    counter += 1
