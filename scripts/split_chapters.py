#!/usr/bin/env python3
"""本文の章境界と行を保持してローカル専用断片を作る。"""
from pathlib import Path
import hashlib
import json
import re

source = Path("references/ddd.txt")
lines = source.read_text(encoding="utf-8").splitlines(keepends=True)
starts = {}
for i, line in enumerate(lines):
    match = re.fullmatch(r"evans_ch(\d\d)\.qxd", line.strip())
    if match:
        starts.setdefault(int(match.group(1)), i)
if set(starts) != set(range(1, 18)):
    raise SystemExit("17章のマーカーを確認できません")
end = next(i for i in range(starts[17] + 1, len(lines)) if lines[i].strip() == "evans_pt05.qxd")
out = Path("local-run/chunks")
out.mkdir(parents=True, exist_ok=True)
manifest = []
for chapter in range(1, 18):
    start = starts[chapter]
    stop = starts.get(chapter + 1, end)
    chunk_start = start
    chunk = []
    size = 0
    for i in range(start, stop):
        encoded = lines[i].encode("utf-8")
        if chunk and size + len(encoded) > 650:
            manifest.append((chapter, chunk_start, i, "".join(chunk)))
            chunk_start, chunk, size = i, [], 0
        chunk.append(lines[i])
        size += len(encoded)
    if chunk:
        manifest.append((chapter, chunk_start, stop, "".join(chunk)))
rows = []
for n, (chapter, start, stop, text) in enumerate(manifest, 1):
    data = text.encode("utf-8")
    name = f"ch{chapter:02d}-{n:04d}.txt"
    (out / name).write_bytes(data)
    rows.append(dict(file=name, chapter=chapter, line_start=start + 1, line_end=stop, bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
(out / "manifest.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
print(f"{len(rows)} 断片、{sum(r["bytes"] for r in rows)} バイト")
