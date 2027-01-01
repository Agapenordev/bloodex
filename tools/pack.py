"""Puts files behind a program, for systems where sections can't hold them: pack.py PROGRAM KEY=FILE...

Layout: program, files, one "key offset size" line per file, the size of those lines in 8 digits, "BLOODEX1".
resource() in art.blood reads it back.
"""
import sys

program, *files = sys.argv[1:]
with open(program, "ab") as out:
    lines = ""
    for entry in files:
        key, path = entry.split("=", 1)
        data = open(path, "rb").read()
        lines += f"{key} {out.tell()} {len(data)}\n"
        out.write(data)
    out.write(lines.encode() + b"%08d" % len(lines) + b"BLOODEX1")
