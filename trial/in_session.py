r"""Run as SYSTEM: start measure.py in the console session, where Local\ and Global\ differ."""
import os, sys
import win32api, win32con, win32event, win32process, win32security, win32ts

here = os.path.dirname(os.path.abspath(__file__))
try:
    session = win32ts.WTSGetActiveConsoleSessionId()
    tok = win32security.OpenProcessToken(win32api.GetCurrentProcess(), win32con.MAXIMUM_ALLOWED)
    tok = win32security.DuplicateTokenEx(tok, win32security.SecurityImpersonation, win32con.MAXIMUM_ALLOWED,
                                         win32security.TokenPrimary, None)
    win32security.SetTokenInformation(tok, win32security.TokenSessionId, session)
    p, *_ = win32process.CreateProcessAsUser(
        tok, None, f'"{sys.executable}" -u "{os.path.join(here, "measure.py")}" {sys.argv[1]}',
        None, None, False, win32con.CREATE_NO_WINDOW, None, here, win32process.STARTUPINFO())
    win32event.WaitForSingleObject(p, win32event.INFINITE)
except BaseException as e:
    with open(os.path.join(here, sys.argv[1] + ".log"), "a") as f:
        print("RESULT error in_session:", repr(e), "\nDONE", file=f)
