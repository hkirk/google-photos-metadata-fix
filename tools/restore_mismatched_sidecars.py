#!/usr/bin/env python3
"""
Restore Takeout sidecars for files whose extension does not match their contents.

Background: a first run with "fix incorrect extensions = no" leaves exiftool unable to
write to e.g. a "photo.heic" that is really a JPEG, and the sidecar JSON is consumed
anyway. This script finds such files (via exiftool), re-extracts only their sidecars
from the original Takeout zips into the merged folder, and writes the list of folders
to re-run (with "fix incorrect extensions = yes") to mismatch_folders.txt.

Usage: restore_mismatched_sidecars.py <merged_dir> <zip_glob> [out_file]
  e.g. restore_mismatched_sidecars.py ../merged '../takeout-*.zip'
"""
import glob
import os
import re
import subprocess
import sys
import unicodedata
import zipfile

# extension -> real type pairs that are normal and need no repair
NORMAL = {("mov", "mp4"), ("m4v", "mp4"), ("3gp", "mp4"), ("jpeg", "jpg"), ("tif", "tiff")}


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def find_mismatches(merged: str):
    out = subprocess.run(["exiftool", "-r", "-q", "-p", "$FileTypeExtension|$Directory/$FileName", merged],
                         capture_output=True, text=True).stdout
    found = []
    for line in out.splitlines():
        real, _, path = line.partition("|")
        if not real or not path or path.lower().endswith(".json"):
            continue
        ext = os.path.splitext(path)[1][1:].lower()
        real = real.lower()
        if ext != real and (ext, real) not in NORMAL:
            found.append((path, ext, real))
    return found


def main():
    merged, zip_glob = sys.argv[1], sys.argv[2]
    out_file = sys.argv[3] if len(sys.argv) > 3 else "mismatch_folders.txt"
    merged = os.path.abspath(merged)

    mism = find_mismatches(merged)
    print(f"Files with wrong extension: {len(mism)}")
    wanted = {}   # (nfc dir relative to merged, nfc name) -> path
    collisions = []
    for path, ext, real in mism:
        rel = nfc(os.path.relpath(path, merged))
        d, f = os.path.split(rel)
        wanted[(d, f)] = path
        stem = os.path.splitext(f)[0]
        target = os.path.join(os.path.dirname(path), stem + "." + ("jpg" if real == "jpeg" else real))
        if os.path.exists(target):
            collisions.append(path)
    if collisions:
        print(f"NOTE: {len(collisions)} file(s) cannot be renamed because the target name already exists "
              "(they will be skipped, not overwritten):")
        for c in collisions[:10]:
            print("  ", c)

    zips = sorted(glob.glob(zip_glob))
    print(f"Zips found: {len(zips)}")
    restored = 0
    folders = set()
    for z in zips:
        with zipfile.ZipFile(z) as zf:
            for member in zf.namelist():
                if not member.lower().endswith(".json"):
                    continue
                d, base = os.path.split(nfc(member))
                for (wd, wf), path in wanted.items():
                    if d != wd:
                        continue
                    stem, ext = os.path.splitext(wf)
                    no_n = re.sub(r"\(\d+\)$", "", stem) + ext   # IMG_1(1).heic -> IMG_1.heic
                    if base.startswith(wf + ".") or base.startswith(no_n + "."):
                        zf.extract(member, merged)
                        restored += 1
                        folders.add(os.path.dirname(path))
                        break
    with open(out_file, "w") as f:
        f.write("\n".join(sorted(folders)) + ("\n" if folders else ""))
    print(f"Sidecars restored: {restored}")
    print(f"Folders to re-run: {len(folders)} (listed in {out_file})")


if __name__ == "__main__":
    main()
