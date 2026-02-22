import csv
import time
from vpython import *

scene = canvas(title='3D Gesture Playback', width=800, height=600)
hand_board = box(length=6, width=4, height=0.5, color=color.cyan)

print("Starting playback in 3 seconds...")
time.sleep(3)

with open('saved_gesture.csv', 'r') as file:
    reader = csv.reader(file)
    next(reader) # Skip the header row
    
    for row in reader:
        rate(50) # Playback at the original 50Hz speed
        ax = float(row[1])
        ay = float(row[2])
        az = float(row[3])
        
        # Apply the exact same gravity mapping as the live version
        hand_board.up = vector(-ax, az, -ay)
        
print("Playback complete!")
