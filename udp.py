import socket
import csv
import time

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", 5005))

print("Recording 6-Axis Data! Perform your gesture now. Press Ctrl+C to stop.")

with open('saved_gesture.csv', mode='w', newline='') as file:
    writer = csv.writer(file)
    writer.writerow("")
    
    start_time = time.time()
    try:
        while True:
            data, addr = sock.recvfrom(1024)
            current_time = time.time() - start_time
            
            # Unpack all 6 incoming variables
            ax, ay, az, gx, gy, gz = map(float, data.decode().split(','))
            
            writer.writerow([f"{current_time:.3f}", ax, ay, az, gx, gy, gz])
            
    except KeyboardInterrupt:
        print("\nGesture saved successfully to 'saved_gesture.csv'!")