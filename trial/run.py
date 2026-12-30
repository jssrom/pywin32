import ctypes, glob, os, re, subprocess, sys, time, zipfile

here = os.path.dirname(os.path.abspath(__file__))
sid = ctypes.c_ulong()
ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(sid))
sys.stdout.reconfigure(errors="replace")
print("runner session:", sid.value)
ok = True
for label in ("before", "after"):
    (wheel,) = glob.glob(os.path.join(here, label, "*.whl"))
    with zipfile.ZipFile(wheel) as z:
        (pyd,) = [n for n in z.namelist() if os.path.basename(n).startswith("win32trace") and n.endswith(".pyd")]
        has = b"OpenFileMappingW" in z.read(pyd)
    print(f"::notice::{label}: {pyd} uses OpenFileMapping: {has}")
    if has != (label == "after"):
        sys.exit("wrong build")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--no-index", "--no-deps", "--force-reinstall", wheel])
    log = os.path.join(here, label + ".log")
    if sid.value:
        subprocess.call([sys.executable, os.path.join(here, "measure.py"), label], timeout=480)
    else:  # Local\ and Global\ are the same place in session 0
        cmd = f'"{sys.executable}" "{os.path.join(here, "in_session.py")}" {label}'
        subprocess.check_call(["schtasks", "/create", "/f", "/tn", "trial" + label, "/ru", "SYSTEM", "/rl", "HIGHEST",
                               "/sc", "once", "/st", "00:00", "/tr", cmd])
        subprocess.check_call(["schtasks", "/run", "/tn", "trial" + label])
        end = time.time() + 480
        while time.time() < end:
            time.sleep(3)
            if os.path.exists(log) and "DONE" in open(log, encoding="utf-8", errors="replace").read().split():
                break
        time.sleep(3)
    text = open(log, encoding="utf-8", errors="replace").read() if os.path.exists(log) else "RESULT error: no log"
    print(f"===== {label}\n{text}")
    # One notice, since GitHub keeps only ten per step
    lines = [x[7:] for x in text.splitlines() if x.startswith("RESULT ")]
    print(f"::notice::{label}: " + " | ".join(lines))
    if label == "after":
        results = "".join(x + "\n" for x in text.splitlines() if x.startswith("RESULT "))
        ok = (re.findall(r"(\d+) with missing output", results) == ["0", "0"] and "exit 0, " in results
              and " 0 hung, 0 failed" in results and "error" not in results)
sys.exit(not ok)
