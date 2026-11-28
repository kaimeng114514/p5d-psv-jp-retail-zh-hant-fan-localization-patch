#!/usr/bin/env python3
"""build_mod_cpk_id.py - rebuild mod.cpk in FULL mode with the original CPK entry IDs.

The game may resolve some resources by CPK file ID instead of by filename; our first
mod.cpk was built in FILENAME mode with running IDs, so ID-based lookups fell through to
the original data.cpk (Japanese).  This version uses the same IDs as the original data.cpk
entries and -mode=FULL so both filename and ID lookups hit our files.
"""
import io
import json
import os
import subprocess
import sys

T = r"C:\dev\tmp"
STAGE = T + r"\modcpk_build\mod"
IDS = T + r"\modcpk_ids.json"
CSV = T + r"\modcpk_build\mod_id.csv"
OUT = T + r"\modcpk_build\mod_id.cpk"
CPKMAKEC = T + r"\cpkmakec\cpkmakec.exe"
MODE = sys.argv[1] if len(sys.argv) > 1 else "FULL"


def main():
    ids = json.load(open(IDS, encoding="utf-8"))
    paths = []
    for line in io.open(T + r"\map_cn.txt", encoding="utf-8"):
        line = line.rstrip("\n")
        if line:
            paths.append(line.split("\t")[0])
    paths.append("app_system/font/font.ctbl")

    lines = []
    for p in paths:
        if p not in ids:
            raise SystemExit("missing id for " + p)
        lines.append(f"{p},{p},{ids[p]},Compress")
    io.open(CSV, "w", encoding="ascii", newline="\n").write("\n".join(lines) + "\n")
    print(f"{len(lines)} files, mode={MODE}")

    r = subprocess.run([CPKMAKEC, CSV, OUT, f"-dir={STAGE}", "-align=2048", f"-mode={MODE}"],
                       cwd=os.path.dirname(CPKMAKEC), capture_output=True)
    out = r.stdout.decode("shift_jis", "replace")
    sys.stdout.write(out[-500:])
    err = r.stderr.decode("shift_jis", "replace")
    if err:
        sys.stderr.write(err[-500:])
    print("exit", r.returncode)
    if os.path.isfile(OUT):
        print(f"mod_id.cpk = {os.path.getsize(OUT)/2**20:.1f} MB")
        v = subprocess.run([CPKMAKEC, OUT], cwd=os.path.dirname(CPKMAKEC), capture_output=True)
        txt = v.stdout.decode("shift_jis", "replace")
        for line in txt.splitlines():
            if any(k in line for k in ("Content files", "Compressed files", "Filename info", "ID info", "file size")):
                print(" ", line.strip())


if __name__ == "__main__":
    main()
