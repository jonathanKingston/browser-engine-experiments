"""Move a real mouse across the chart on a virtual screen, and record what is shown.

hover.py BINARY PAGE DISPLAY   (writes to a new temporary directory, which it prints)
"""
import os
import subprocess
import sys
import tempfile
import time

binary, page, number = sys.argv[1:4]
out = tempfile.mkdtemp(prefix="hover-")
display = f":{number}"
env = dict(os.environ, DISPLAY=display, LIBGL_ALWAYS_SOFTWARE="1", HOME=out)
env.pop("WAYLAND_DISPLAY", None)
screen = subprocess.Popen(["Xvfb", display, "-screen", "0", "1000x700x24"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
servo = None
try:
    with open(f"{out}/log", "w") as log:
        servo = subprocess.Popen([binary, "--window-size", "1000x700", *[f"--pref={p}" for p in os.environ.get("EXTRA_PREFS","").split(",") if p], f"file://{page}"],
                                 env=env, stdout=log, stderr=log)
    time.sleep(12)
    record = subprocess.Popen(["ffmpeg", "-v", "error", "-f", "x11grab", "-framerate", "30",
                               "-video_size", "1000x700", "-i", display, "-t", "9", f"{out}/v.mkv"])
    time.sleep(2)
    for i in range(41):
        subprocess.run(["xdotool", "mousemove", str(70 + i * 13), "270"], env=env)
        time.sleep(0.08)
    record.wait()
finally:
    if servo:
        servo.terminate()
        servo.wait(10)
    screen.terminate()
subprocess.run(["ffmpeg", "-v", "error", "-i", f"{out}/v.mkv", f"{out}/f%04d.png"], check=True)
print(out)
