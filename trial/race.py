"""Line up 4 writers right before the module init, so its check overlaps every round."""
import subprocess, sys, time
import win32event, win32trace

CHILD = r"""
import ctypes, importlib.util, sys, time
import pywintypes, win32event
ctypes.WinDLL(importlib.util.find_spec("win32trace").origin)  # load the DLL, don't run its init
name, char = sys.argv[1:]
go = win32event.OpenEvent(0x100000, False, name + "go")
ready = win32event.OpenSemaphore(0x100002, False, name + "ready")
win32event.ReleaseSemaphore(ready, 1)
if win32event.WaitForSingleObject(go, 20000) != 0:
    sys.exit(3)
end = (time.perf_counter_ns() // 20_000_000 + 2) * 20_000_000
while time.perf_counter_ns() < end:
    pass
import win32trace
win32trace.InitWrite(); win32trace.write(char)
"""
N = 4
win32trace.InitRead()
rounds = bad = lost = 0
failed = []
end = time.time() + float(sys.argv[1])
while time.time() < end:
    name = f"trial2894-{rounds}-"
    go = win32event.CreateEvent(None, True, False, name + "go")
    ready = win32event.CreateSemaphore(None, 0, N, name + "ready")
    ps = [subprocess.Popen([sys.executable, "-c", CHILD, name, chr(97 + i)]) for i in range(N)]
    for _ in ps:
        win32event.WaitForSingleObject(ready, 20000)
    win32event.SetEvent(go)
    codes = [p.wait() for p in ps]
    got = ""
    while s := win32trace.blockingread(100):
        got += s
    rounds += 1
    if any(codes):
        failed.append(codes)
    elif sorted(got) != list("abcd"):
        bad += 1
        lost += N - len(got)
print(f"RESULT race: {rounds} rounds of {N}, {bad} with missing output ({lost} writers lost), {len(failed)} rounds with a failed writer {failed[:2]}")
