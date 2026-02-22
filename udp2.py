import socket
import csv
import time
import os

# ===== EDIT THESE FOR EACH GESTURE =====
SHAPE = "wrist"
FILE_PREFIX = "wrist"
START_NUMBER = 1
RECORD_SECONDS = 1.5
FOLDER = "gestures/wrist"
# ========================================

SAMPLE_INTERVAL_MS = 20  # 50Hz = 20ms between samples

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", 5005))
sock.setblocking(False)

os.makedirs(FOLDER, exist_ok=True)

counter = START_NUMBER

print(f"Shape: {SHAPE}")
print(f"Saving to: {FOLDER}/{FILE_PREFIX}_XXX.csv")
print(f"Record duration: {RECORD_SECONDS}s")
print(f"Starting at #{counter}")
print("-" * 40)

while True:
    input(f"Press ENTER to record gesture #{counter}...")

    # Drain stale packets: keep draining for 100ms to handle bursty arrivals
    sock.setblocking(False)
    drain_end = time.time() + 0.1
    while time.time() < drain_end:
        try:
            sock.recvfrom(1024)
        except BlockingIOError:
            pass

    # Record for exactly RECORD_SECONDS using blocking reads
    sock.setblocking(True)
    sock.settimeout(0.1)

    filepath = os.path.join(FOLDER, f"{FILE_PREFIX}_{counter:03d}.csv")
    rows = []
    start_time = time.time()
    sample = 0

    while time.time() - start_time < RECORD_SECONDS:
        try:
            data, addr = sock.recvfrom(1024)
            ax, ay, az, gx, gy, gz = map(float, data.decode().split(','))
            timestamp_ms = int((time.time() - start_time) * 1000)
            rows.append([timestamp_ms, ax, ay, az, gx, gy, gz])
        except socket.timeout:
            pass

    with open(filepath, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["timestamp", "accX", "accY", "accZ", "gyrX", "gyrY", "gyrZ"])
        writer.writerows(rows)

    print(f"  Saved {len(rows)} samples -> {filepath}")
    counter += 1
