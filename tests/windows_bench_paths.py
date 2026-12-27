"""Compare bench file access via raw UCI input and native command-line arguments."""

import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

exe = Path(sys.argv[1]).resolve()
print(platform.system(), platform.release(), platform.machine())
if os.name == "nt":
    import ctypes

    print("ANSI code page", ctypes.windll.kernel32.GetACP())

fen = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1\n"
for name in ("ascii.fen", "棋_ж.fen"):
    for stdin in (True, False):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / name).write_bytes(fen)
            cmd = ["bench", "16", "1", "1", name, "perft"]
            result = subprocess.run(
                [exe] if stdin else [exe, *cmd],
                input=(" ".join(cmd) + "\nquit\n").encode("utf-8") if stdin else b"",
                cwd=tmp, capture_output=True, timeout=30,
            )
            ok = (
                result.returncode == 0
                and result.stdout.splitlines().count(b"Nodes searched: 20") == 1
                and b"Nodes searched  : 20" in result.stderr.splitlines()
            )
            print(ascii(name), "stdin" if stdin else "argv", result.returncode, ok)
            if not ok:
                print(repr(result.stderr[:190]))
            if name == "ascii.fen" or "--strict" in sys.argv:
                assert ok

# Debug Log File already uses path_from_utf8 on Windows.
with tempfile.TemporaryDirectory() as tmp:
    logfile = "棋_ж.log"
    cmd = f"setoption name Debug Log File value {logfile}\nisready\nquit\n"
    result = subprocess.run(
        [exe], input=cmd.encode("utf-8"), cwd=tmp, capture_output=True, timeout=30
    )
    assert result.returncode == 0 and b"readyok" in result.stdout
    assert (Path(tmp) / logfile).is_file()
    print("UTF-8 stdin Debug Log File passed")
