#!/usr/bin/env python3
"""build_mod_cpk.py - build the small mod.cpk (only the changed files) with the official
CRI cpkmakec tool, using the file list from map_cn.txt plus the rebuilt font.ctbl.
"""
import io
import os
import shutil
import subprocess
import sys

T = r"C:\dev\tmp"
ASIA = T + r"\cmp_asia"
STAGE = T + r"\modcpk_build\mod"
CSV = T + r"\modcpk_build\mod.csv"
OUT = T + r"\modcpk_build\mod.cpk"
CPKMAKEC = T + r"\cpkmakec\cpkmakec.exe"


def main():
    if os.path.isdir(os.path.dirname(STAGE)):
        shutil.rmtree(os.path.dirname(STAGE))
    os.makedirs(STAGE, exist_ok=True)

    files = []
    for line in io.open(T + r"\map_cn.txt", encoding="utf-8"):
        line = line.rstrip("\n")
        if not line:
            continue
        target, src = line.split("\t")
        sp = os.path.join(ASIA, *src.split("/"))
        if not os.path.isfile(sp):
            print("MISSING source", src)
            continue
        dst = os.path.join(STAGE, *target.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(sp, dst)
        files.append((target, os.path.getsize(sp)))

    # rebuilt font mapping table replaces the original one
    ctbl = T + r"\font_cn_final.ctbl"
    target = "app_system/font/font.ctbl"
    dst = os.path.join(STAGE, *target.split("/"))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(ctbl, dst)
    files.append((target, os.path.getsize(ctbl)))

    lines = []
    for i, (path, _size) in enumerate(files):
        lines.append(f"{path},{path},{i},Compress")
    io.open(CSV, "w", encoding="ascii", newline="\n").write("\n".join(lines) + "\n")

    total = sum(s for _p, s in files)
    print(f"{len(files)} files, {total/2**20:.1f} MB uncompressed")

    r = subprocess.run([CPKMAKEC, CSV, OUT, f"-dir={STAGE}", "-align=2048", "-mode=FILENAME"],
                       cwd=os.path.dirname(CPKMAKEC), capture_output=True)
    sys.stdout.write(r.stdout.decode("shift_jis", "replace")[-600:])
    sys.stderr.write(r.stderr.decode("shift_jis", "replace")[-800:])
    print("exit", r.returncode)
    if os.path.isfile(OUT):
        print(f"mod.cpk = {os.path.getsize(OUT)/2**20:.1f} MB")


if __name__ == "__main__":
    main()
