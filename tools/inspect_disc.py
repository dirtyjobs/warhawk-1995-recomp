#!/usr/bin/env python3
"""Read a PS1 cue/bin set: root directory, SYSTEM.CNF, sha256 of every track.

Sector size is taken from the cue (MODE1/2352 or MODE2/2352). User data starts
at byte 16 (MODE1) or 24 (MODE2 Form 1).
"""
import hashlib
import io
import os
import re
import struct
import sys


def parse_cue(path):
    base = os.path.dirname(os.path.abspath(path))
    files, cur, tracks = [], None, []
    for raw in io.open(path, encoding="utf-8", errors="replace"):
        line = raw.strip()
        m = re.match(r'FILE\s+"(.+?)"\s+BINARY', line)
        if m:
            cur = os.path.join(base, m.group(1))
            files.append(cur)
            continue
        m = re.match(r"TRACK\s+(\d+)\s+(\S+)", line)
        if m:
            tracks.append({"num": int(m.group(1)), "mode": m.group(2), "file": cur})
    return tracks


def user_data_offset(mode):
    if mode.startswith("MODE2"):
        return 24
    if mode.startswith("MODE1"):
        return 16
    raise SystemExit("unsupported track mode: %s" % mode)


def sector(fh, lba, off):
    fh.seek(lba * 2352 + off)
    return fh.read(2048)


def walk(fh, lba, size, off, base=""):
    out, buf = [], io.BytesIO()
    total = 0
    while total < size:
        buf.write(sector(fh, lba + total // 2048, off))
        total += 2048
    data = buf.getvalue()
    pos = 0
    while pos < len(data):
        ln = data[pos]
        if ln == 0:
            break  # rest of this sector is padding; caller walks per-sector
        rec = data[pos:pos + ln]
        ext = struct.unpack("<I", rec[2:6])[0]
        sz = struct.unpack("<I", rec[10:14])[0]
        flags = rec[25]
        name = rec[33:33 + rec[32]].decode("ascii", "replace")
        if name not in ("\x00", "\x01"):
            out.append((base + name, ext, sz, flags))
        pos += ln
    return out


def main(cue):
    tracks = parse_cue(cue)
    print("cue:", cue)
    for t in tracks:
        print("  track %02d %-10s %s" % (t["num"], t["mode"], os.path.basename(t["file"])))

    t1 = tracks[0]
    off = user_data_offset(t1["mode"])
    with open(t1["file"], "rb") as fh:
        pvd = sector(fh, 16, off)
        if pvd[1:6] != b"CD001":
            raise SystemExit("no ISO9660 PVD at LBA 16 (got %r)" % pvd[1:6])
        label = pvd[40:72].decode("ascii", "replace").strip()
        root = pvd[156:156 + 34]
        root_lba = struct.unpack("<I", root[2:6])[0]
        root_size = struct.unpack("<I", root[10:14])[0]
        print("volume label: %r  root dir LBA %d size %d" % (label, root_lba, root_size))

        entries = walk(fh, root_lba, root_size, off)
        print("root entries (%d):" % len(entries))
        for name, ext, sz, flags in entries:
            print("   %-14s lba=%-7d size=%-9d %s" % (name, ext, sz, "DIR" if flags & 2 else ""))
            if flags & 2 and name not in ("." , ".."):
                for sub, sext, ssz, sflags in walk(fh, ext, sz, off, name + "/"):
                    print("     %-18s lba=%-7d size=%-9d %s" % (sub.split("/")[-1], sext, ssz, "DIR" if sflags & 2 else ""))

        cnf = [e for e in entries if e[0].split(";")[0].upper() == "SYSTEM.CNF"]
        exe = [e for e in entries
               if re.match(r"(SCUS|SLUS|SLES|SCES|SLPS|SCPS)_", e[0])]
        for name, ext, sz, _ in exe:
            print("\nboot executable: %s at LBA %d, %d bytes" % (name, ext, sz))
        if cnf:
            name, ext, sz, _ = cnf[0]
            print("\n--- SYSTEM.CNF (LBA %d, %d bytes) ---" % (ext, sz))
            sys.stdout.write(sector(fh, ext, off)[:sz].decode("ascii", "replace"))
            print("--- end ---")

    for t in tracks[:1]:
        h = hashlib.sha256()
        with open(t["file"], "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        print("\nsha256 track %02d: %s" % (t["num"], h.hexdigest()))
    h = hashlib.sha256()
    with open(cue, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    print("sha256 cue      : %s" % h.hexdigest())


if __name__ == "__main__":
    main(sys.argv[1])
