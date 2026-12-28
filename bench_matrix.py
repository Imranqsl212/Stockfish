"""Check custom bench files on native Windows, macOS and Linux."""
import ctypes
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve(strict=True)
baseline = "--baseline" in sys.argv
acp = ctypes.windll.kernel32.GetACP() if os.name == "nt" else None
print(platform.platform(), "ACP", acp, exe.name, "baseline" if baseline else "candidate")
first = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
second = b"rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"
cases = {
    "lf": b"\n\n",
    "crlf": b"\r\n",
    "blank-crlf": b"\r\n\r\n",
    "spaces": b"\n    \n",
    "tabs": b"\n\t\t\n",
    "mixed": b"\r\n\r\n \t \r\n",
    "option": b"\nsetoption name UCI_Chess960 value true\n",
    "invalid": b"\n!invalid\n",
}
count = 0


def probe(name, mode, case, encoding="utf-8"):
    global count
    with tempfile.TemporaryDirectory() as tmp:
        if case != "missing":
            content = first + cases[case] + second + b"\n"
            (Path(tmp) / name).write_bytes(content)
        args = ["bench", "16", "1", "1", name, "perft"]
        stdin = mode == "stdin"
        proc = subprocess.run(
            [exe] if stdin else [exe, *args],
            input=(" ".join(args) + "\nquit\n").encode(encoding) if stdin else b"",
            cwd=tmp, capture_output=True, timeout=45,
        )
    nodes = re.findall(rb"^Nodes searched: (\d+)\r?$", proc.stdout, re.M)
    totals = re.findall(rb"^Nodes searched +: (\d+)\r?$", proc.stderr, re.M)
    positions = re.findall(rb"^Position: (\d+/\d+) ", proc.stderr, re.M)
    # Windows text streams translate CRLF even before the whitespace fix.
    if case == "missing" or (baseline and acp not in (None, 65001) and name == "棋_ж.fen"):
        expect = "open error"
        ok = proc.returncode != 0 and b"Unable to open file" in proc.stderr and not nodes and not totals
    elif case == "invalid" or (baseline and (case in ("spaces", "tabs", "mixed")
                                           or (case == "blank-crlf" and os.name != "nt"))):
        expect = "FEN error"
        ok = proc.returncode != 0 and b"Invalid FEN" in proc.stdout and nodes == [b"20"] and not totals
    else:
        expect = "20 + 20 = 40"
        ok = (proc.returncode == 0 and nodes == [b"20", b"20"] and totals == [b"40"]
              and positions == [b"1/2", b"2/2"] and (case != "option" or b" HAha " in proc.stderr))
    print(ascii(name), mode, encoding, case, "expected", expect, "PASS" if ok else "FAIL", flush=True)
    if not ok:
        raise AssertionError((proc.returncode, proc.stdout[-500:], proc.stderr[-500:]))
    count += 1


for filename in ("ascii.fen", "棋_ж.fen"):
    for method in ("stdin", "argv"):
        for kind in (*cases, "missing"):
            probe(filename, method, kind)
if acp == 1252:
    probe("café.fen", "stdin", "lf", "cp1252")
print(count, "checks passed including expected errors")
