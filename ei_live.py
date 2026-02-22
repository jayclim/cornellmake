import socket
import math
import os
import subprocess
import sys
import types
from collections import deque

# ===== CONFIGURATION =====
MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model3.eim")
SAMPLE_RATE = 40
WINDOW_SIZE = 60
SLIDE_BY = 30                      # Classify every 30 samples (50% overlap)
COOLDOWN_SAMPLES = 60          # Ignore after trigger for 3s worth of samples
CONFIDENCE_THRESHOLD = 0.6
VOTES_NEEDED = 2
# ==========================

# ===== CHOOSE CLASSIFICATION MODE =====
print("Select classification mode:")
print("  1) AI Model (Edge Impulse)")
print("  2) Math (rule-based)")
choice = input("Enter 1 or 2: ").strip()

if choice == "1":
    MODE = "ai"
    import importlib.util
    _spec = importlib.util.find_spec("edge_impulse_linux")
    _dummy = types.ModuleType('edge_impulse_linux')
    _dummy.__path__ = _spec.submodule_search_locations
    sys.modules['edge_impulse_linux'] = _dummy
    from edge_impulse_linux.runner import ImpulseRunner

    runner = ImpulseRunner(MODEL_PATH)
    model_info = runner.init()
    labels = model_info["model_parameters"]["labels"]
    print(f"AI model loaded — labels: {labels}")
else:
    MODE = "math"
    print("Using rule-based classifier")

# ===== MATH CLASSIFIER =====
def math_classify(buf):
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
        return "idle", 1.0

    gx_r, gy_r, gz_r = gx_abs / total, gy_abs / total, gz_abs / total
    mean_r = (gx_r + gy_r + gz_r) / 3
    balance = math.sqrt(((gx_r - mean_r)**2 + (gy_r - mean_r)**2 + (gz_r - mean_r)**2) / 3)

    if balance < 0.12:
        return "circle", 1.0 - balance / 0.12
    if gz_r > gy_r:
        return "side", gz_r
    if rng(az) > 3.2 or rng(ax) > 2.2:
        return "come", max(rng(az) / 4.0, rng(ax) / 3.0)
    return "updown", gy_r

# ===== SETUP =====
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", 5005))

buffer = deque(maxlen=WINDOW_SIZE)
samples_since_classify = 0
cooldown = 0
vote_history = deque(maxlen=VOTES_NEEDED)

def run_applescript(script):
    subprocess.run(["osascript", "-e", script])

FACETIME_NUMBER = "+16504220090"  # <-- change this

SPOTIFY_ACTIONS = {
    "circle":  lambda: run_applescript('tell application "Spotify" to playpause'),
    "updown":  lambda: run_applescript('set volume output volume ((output volume of (get volume settings)) + 10)'),
    "side":    lambda: run_applescript('tell application "Spotify" to next track'),
    # "come":    lambda: run_applescript('set volume output volume ((output volume of (get volume settings)) - 10)'),
    "wrist":   lambda: run_applescript('set volume output volume ((output volume of (get volume settings)) - 10)'),
}

FACETIME_SHORTCUT = "Call Wonho"  # <-- name of your macOS Shortcut

def facetime_call(number):
    subprocess.Popen(["shortcuts", "run", FACETIME_SHORTCUT])

FACETIME_ACTIONS = {
    "circle":  lambda: facetime_call(FACETIME_NUMBER),
    "updown":  lambda: run_applescript('set volume output volume ((output volume of (get volume settings)) + 10)'),
    "side":    lambda: run_applescript('set volume output volume ((output volume of (get volume settings)) - 10)'),
    "wrist":   lambda: run_applescript('tell application "System Events" to keystroke "." using command down'),
}

print("\nSelect action mode:")
print("  1) Spotify (play/pause, next, volume)")
print("  2) FaceTime (call, volume)")
action_choice = input("Enter 1 or 2: ").strip()

if action_choice == "2":
    ACTIONS = FACETIME_ACTIONS
    ACTION_MODE = "FaceTime"
    num = input(f"Phone number [{FACETIME_NUMBER}]: ").strip()
    if num:
        FACETIME_NUMBER = num
        FACETIME_ACTIONS["circle"] = lambda: subprocess.run(["open", f"facetime://{num}"])
        FACETIME_ACTIONS["come"] = lambda: subprocess.run(["open", f"facetime://{num}?audio=true"])
else:
    ACTIONS = SPOTIFY_ACTIONS
    ACTION_MODE = "Spotify"

print(f"\nListening for gestures... (mode: {MODE}, actions: {ACTION_MODE})")
print("Gesture mappings:")
if ACTION_MODE == "Spotify":
    print("  circle -> play/pause")
    print("  side   -> next track")
    print("  updown -> volume up")
    print("  come   -> volume down")
else:
    print("  circle -> FaceTime video call")
    print("  come   -> FaceTime audio call")
    print("  updown -> volume up")
    print("  side   -> volume down")
print("-" * 40)

while True:
    data, addr = sock.recvfrom(1024)
    ax, ay, az, gx, gy, gz = map(float, data.decode().split(','))
    buffer.append([ax, ay, az, gx, gy, gz])
    samples_since_classify += 1

    if cooldown > 0:
        cooldown -= 1

    # Sliding window: classify every SLIDE_BY samples once the buffer is full
    if len(buffer) == WINDOW_SIZE and samples_since_classify >= SLIDE_BY:
        samples_since_classify = 0

        if MODE == "ai":
            flat = []
            for sample in buffer:
                flat.extend(sample)
            result = runner.classify(flat)
            classification = result["result"]["classification"]
            best_label = max(classification, key=classification.get)
            confidence = classification[best_label]
            scores = " | ".join(f"{k}: {v:.0%}" for k, v in sorted(classification.items()))
            print(f"  [{scores}]  ->  {best_label} ({confidence:.0%})")
        else:
            best_label, confidence = math_classify(list(buffer))
            print(f"  ->  {best_label} ({confidence:.0%})")

        if best_label != "idle" and confidence > CONFIDENCE_THRESHOLD:
            vote_history.append(best_label)
        else:
            vote_history.clear()

        if len(vote_history) == VOTES_NEEDED and len(set(vote_history)) == 1 and cooldown == 0:
            gesture = vote_history[0]
            print(f"  >>> CONFIRMED: {gesture.upper()}")
            if gesture in ACTIONS:
                ACTIONS[gesture]()
            cooldown = COOLDOWN_SAMPLES
            vote_history.clear()
