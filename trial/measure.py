import ctypes, os, subprocess, sys, time

here = os.path.dirname(os.path.abspath(__file__))
label = sys.argv[1]
out = open(os.path.join(here, label + ".log"), "w", encoding="utf-8", buffering=1)
env = {k: v for k, v in os.environ.items() if k != "CI"}  # test_win32trace skips itself on CI
env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env["PATH"]


def run(args, timeout):
    """Return (exit code or 'timeout', output)."""
    log = os.path.join(here, label + "-step.txt")
    with open(log, "w") as f:
        try:
            code = subprocess.run([sys.executable, "-u", *args], stdout=f, stderr=subprocess.STDOUT,
                                  env=env, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
    with open(log, errors="replace") as f:
        return code, f.read()


sid = ctypes.c_ulong()
ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(sid))
print(f"RESULT session: {sid.value}, cpus {os.cpu_count()}", file=out)
try:
    for name, args, limit in (("race", ["race.py", "60"], 150), ("issue", ["issue.py"], 120)):
        code, text = run([os.path.join(here, args[0]), *args[1:]], limit)
        print(f"--- {name}, exit {code}\n{text}", file=out)
        if name == "issue":
            for line in text.splitlines():
                if line.startswith("one writer") or "missing output" in line:
                    print("RESULT issue script:", line, file=out)
        if code != 0:
            print(f"RESULT {name}: exit {code}", file=out)
    test = os.path.join(here, "..", "win32", "test", "test_win32trace.py")
    code, text = run([test, "-v"], 60)
    print(f"--- tests, exit {code}\n{text}", file=out)
    last = text.strip().splitlines()[-1:] or [""]
    ran = [x for x in text.splitlines() if x.startswith("Ran ")]
    print(f"RESULT test_win32trace.py: exit {code}, {ran}, {last}", file=out)
    runs = hangs = other = 0
    end = time.time() + 40
    while time.time() < end:
        code, text = run([test, "TestOutofProcess"], 12)
        runs += 1
        hangs += code == "timeout"
        other += code not in (0, "timeout")
    print(f"RESULT testProcesses again: {runs} runs, {hangs} hung, {other} failed", file=out)
except BaseException as e:
    print("RESULT error:", repr(e), file=out)
finally:
    print("DONE", file=out)
    out.close()
