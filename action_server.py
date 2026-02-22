import socket
import subprocess

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", 5006))

ACTIONS = {
    "circle":  lambda: run_applescript('tell application "Spotify" to playpause'),
    "updown":  lambda: run_applescript('set volume output volume ((output volume of (get volume settings)) + 10)'),
    "side":    lambda: run_applescript('tell application "Spotify" to next track'),
    "come":    lambda: run_applescript('set volume output volume ((output volume of (get volume settings)) - 10)'),
}

def run_applescript(script):
    subprocess.run(["osascript", "-e", script])

print("Action server running — waiting for gestures on port 5006...")
print("Actions:")
print("  circle -> play/pause Spotify")
print("  updown -> volume up")
print("  side   -> next track")
print("-" * 40)

while True:
    data, addr = sock.recvfrom(1024)
    gesture = data.decode().strip()
    print(f"Received: {gesture}")
    if gesture in ACTIONS:
        ACTIONS[gesture]()
        print(f"  -> Executed {gesture} action")
