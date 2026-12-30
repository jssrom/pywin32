import mmap, subprocess, sys, time
import win32trace

CHILD = "import sys, win32trace; win32trace.InitWrite(); win32trace.write(sys.argv[1])"

def run(n):
    """Start n writers at once; return what arrives, and their exit codes."""
    ps = [subprocess.Popen([sys.executable, "-c", CHILD, chr(97 + i)]) for i in range(n)]
    codes = [p.wait() for p in ps]
    got = ""
    while s := win32trace.blockingread(100):
        got += s
    return got, codes

win32trace.InitRead()
print("one writer:", run(1))
# What another process's check looks like, for as long as it lasts:
with mmap.mmap(-1, 0x20000, tagname="PythonTraceOutputMapping"):
    print("one writer, while the local name exists:", run(1))

rounds = bad = 0
end = time.time() + 40
while time.time() < end:
    got, codes = run(5)
    rounds += 1
    if len(got) != 5:
        bad += 1
        print("round", rounds, "read only", repr(got), "exit codes", codes)
print(rounds, "rounds of 5 writers,", bad, "with missing output")
