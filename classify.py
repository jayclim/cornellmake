import csv
import os
import math
from vpython import *

GESTURES_DIR = "gestures"

def load_csv(filepath):
    rows = []
    with open(filepath, 'r') as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            rows.append([float(v) for v in row])
    return rows

def extract_features(rows):
    gx = [r[4] for r in rows]
    gy = [r[5] for r in rows]
    gz = [r[6] for r in rows]
    ax = [r[1] for r in rows]
    ay = [r[2] for r in rows]
    az = [r[3] for r in rows]

    def rng(vals): return max(vals) - min(vals)
    def mean_abs(vals): return sum(abs(v) for v in vals) / len(vals)
    def std(vals):
        m = sum(vals) / len(vals)
        return math.sqrt(sum((v - m) ** 2 for v in vals) / len(vals))

    return {
        "gx_range": rng(gx), "gy_range": rng(gy), "gz_range": rng(gz),
        "gx_std": std(gx), "gy_std": std(gy), "gz_std": std(gz),
        "gx_abs": mean_abs(gx), "gy_abs": mean_abs(gy), "gz_abs": mean_abs(gz),
        "ax_range": rng(ax), "ay_range": rng(ay), "az_range": rng(az),
    }

def classify(feat):
    total_energy = feat["gx_abs"] + feat["gy_abs"] + feat["gz_abs"]

    if total_energy < 20:
        return "idle"

    gx_ratio = feat["gx_abs"] / total_energy
    gy_ratio = feat["gy_abs"] / total_energy
    gz_ratio = feat["gz_abs"] / total_energy

    ratios = [gx_ratio, gy_ratio, gz_ratio]
    mean_r = sum(ratios) / 3
    balance = math.sqrt(sum((r - mean_r) ** 2 for r in ratios) / 3)

    if balance < 0.12:
        return "circle"
    if gz_ratio > gy_ratio:
        return "side"

    # Both come and updown are gy-dominant, but come has much larger
    # acceleration range (the beckoning pulls the sensor forward and back)
    if feat["az_range"] > 3.2 or feat["ax_range"] > 2.2:
        return "come"
    return "updown"

GESTURE_COLORS = {
    "idle": color.white,
    "circle": color.cyan,
    "side": color.magenta,
    "updown": color.yellow,
}

# Load all gesture data and extract features
classes = {}
for label in sorted(os.listdir(GESTURES_DIR)):
    label_dir = os.path.join(GESTURES_DIR, label)
    if not os.path.isdir(label_dir):
        continue
    classes[label] = []
    for fname in sorted(os.listdir(label_dir)):
        if not fname.endswith('.csv'):
            continue
        rows = load_csv(os.path.join(label_dir, fname))
        if len(rows) < 5:
            continue
        feat = extract_features(rows)
        classes[label].append((fname, feat, rows))

# Print feature averages per class
print("=" * 70)
print("FEATURE AVERAGES PER CLASS")
print("=" * 70)
feature_names = ["gx_range", "gy_range", "gz_range", "gx_abs", "gy_abs", "gz_abs", "ax_range", "ay_range", "az_range"]
for label, samples in classes.items():
    avgs = {}
    for fn in feature_names:
        avgs[fn] = sum(s[1][fn] for s in samples) / len(samples)
    print(f"\n{label.upper()} ({len(samples)} samples):")
    for fn in feature_names:
        print(f"  {fn:12s} = {avgs[fn]:8.1f}")

# Test classifier
print("\n" + "=" * 70)
print("TESTING CLASSIFIER")
print("=" * 70)

correct = 0
total = 0
misses = []

for label, samples in classes.items():
    label_correct = 0
    for fname, feat, rows in samples:
        pred = classify(feat)
        total += 1
        if pred == label:
            correct += 1
            label_correct += 1
        else:
            misses.append((label, fname, pred))
    acc = label_correct / len(samples) * 100
    print(f"  {label:10s}: {label_correct}/{len(samples)} correct ({acc:.0f}%)")

print(f"\n  OVERALL: {correct}/{total} correct ({correct/total*100:.1f}%)")

if misses:
    print(f"\nMISCLASSIFIED ({len(misses)}):")
    for true_label, fname, pred in misses:
        print(f"  {fname} — expected {true_label}, got {pred}")

# 3D PLAYBACK of one sample per class
print("\n" + "=" * 70)
print("3D PLAYBACK — one sample per class")
print("=" * 70)

scene = canvas(title='Gesture Playback', width=800, height=600)
hand_board = box(length=6, width=4, height=0.5, color=color.cyan, make_trail=True)
label_text = label(pos=vector(0, 5, 0), text='', height=20, color=color.white, box=False)

dt = 0.02
comp_alpha = 0.98

def playback(rows, gesture_name, gesture_color):
    hand_board.clear_trail()
    hand_board.color = gesture_color
    label_text.text = gesture_name.upper()
    label_text.color = gesture_color

    vx, vy, vz = 0.0, 0.0, 0.0
    px, py, pz = 0.0, 0.0, 0.0

    first_ax, first_ay, first_az = rows[0][1], rows[0][2], rows[0][3]
    roll = math.atan2(first_ay, first_az)
    pitch = math.atan2(-first_ax, math.sqrt(first_ay**2 + first_az**2))

    for row in rows:
        rate(50)
        ax, ay, az = row[1], row[2], row[3]
        gx, gy, gz = row[4], row[5], row[6]

        gyro_roll = roll + math.radians(gx) * dt
        gyro_pitch = pitch + math.radians(gy) * dt
        accel_roll = math.atan2(ay, az)
        accel_pitch = math.atan2(-ax, math.sqrt(ay**2 + az**2))
        roll = comp_alpha * gyro_roll + (1 - comp_alpha) * accel_roll
        pitch = comp_alpha * gyro_pitch + (1 - comp_alpha) * accel_pitch

        grav_x = -math.sin(pitch)
        grav_y = math.sin(roll) * math.cos(pitch)
        grav_z = math.cos(roll) * math.cos(pitch)
        hand_board.up = vector(-grav_x, grav_z, -grav_y)

        lin_ax = (ax - grav_x) * 9.81
        lin_ay = (ay - grav_y) * 9.81
        lin_az = (az - grav_z) * 9.81

        if abs(lin_ax) < 0.3: lin_ax = 0
        if abs(lin_ay) < 0.3: lin_ay = 0
        if abs(lin_az) < 0.3: lin_az = 0

        vx = (vx + lin_ax * dt) * 0.90
        vy = (vy + lin_ay * dt) * 0.90
        vz = (vz + lin_az * dt) * 0.90

        px = (px + vx * dt) * 0.98
        py = (py + vy * dt) * 0.98
        pz = (pz + vz * dt) * 0.98

        hand_board.pos = vector(px * 10, py * 10, pz * 10)
        label_text.pos = hand_board.pos + vector(0, 5, 0)

    # Reset position for next playback
    hand_board.pos = vector(0, 0, 0)
    label_text.pos = vector(0, 5, 0)

for label_name, samples in classes.items():
    if not samples:
        continue
    fname, feat, rows = samples[len(samples) // 2]
    pred = classify(feat)
    col = GESTURE_COLORS.get(pred, color.white)
    print(f"  Playing {label_name}/{fname} — predicted: {pred}")
    playback(rows, f"{label_name} (pred: {pred})", col)
    import time
    time.sleep(1)

print("\nDone!")
