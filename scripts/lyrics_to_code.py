#!/usr/bin/env python3
"""
lyrics_to_code.py - ubah lirik jadi config JSON untuk render_video.py.

Dua sumber lirik:
  1) File LRC berstempel waktu:   --lrc lagu.lrc
  2) Teks biasa (bait dipisah baris kosong), waktu dibagi rata: --text lirik.txt --start 1.0 --end 22.0

Contoh:
  python scripts/lyrics_to_code.py --lrc lagu.lrc --title pulang --audio lagu.mp3 -o config.json
  python scripts/lyrics_to_code.py --text lirik.txt --start 0.8 --end 21 --keywords rain,walk,lamp,stay -o config.json

Keyword tiap bait SENGAJA dibuat placeholder (TODO_1, TODO_2, ...) kalau --keywords tidak diberikan.
Isi dengan kata kunci Inggris yang mewakili isi bait (lihat references/lyric-mapping.md).
render_video.py menolak render selama masih ada TODO_*.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TS = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\]")
META = re.compile(r"^\[[a-zA-Z]+:.*\]\s*$")


def parse_lrc(path: Path):
    """Return list of (time, text). text kosong = jeda/pemisah bait."""
    items = []
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        raw = raw.strip()
        if not raw or META.match(raw):
            continue
        stamps = TS.findall(raw)
        if not stamps:
            continue
        text = TS.sub("", raw).strip()
        for m, s in stamps:
            items.append((int(m) * 60 + float(s), text))
    items.sort(key=lambda x: x[0])
    return items


def group_lrc(items, per_stanza: int, gap: float):
    """Kelompokkan baris LRC jadi bait. Pemisah: baris kosong, jeda > gap detik, atau tiap per_stanza baris."""
    lines = [(t, x) for t, x in items if x]
    if not lines:
        sys.exit("LRC tidak berisi lirik.")
    blanks = [t for t, x in items if not x]
    stanzas, cur = [], []
    for i, (t, x) in enumerate(lines):
        if cur:
            prev_t = cur[-1][0]
            sep = any(prev_t < b <= t for b in blanks)
            if sep or (t - prev_t) > gap or (not blanks and len(cur) >= per_stanza):
                stanzas.append(cur)
                cur = []
        cur.append((t, x))
    if cur:
        stanzas.append(cur)

    out = []
    for si, st in enumerate(stanzas):
        nxt_start = stanzas[si + 1][0][0] if si + 1 < len(stanzas) else None
        lines_json = []
        for j, (t, x) in enumerate(st):
            if j + 1 < len(st):
                end = st[j + 1][0] - 0.15
            elif nxt_start is not None:
                end = min(nxt_start - 0.9, t + 8.0)
            else:
                end = t + max(1.6, 0.09 * len(x))
            lines_json.append({"text": x, "start": round(t, 2), "end": round(max(end, t + 0.5), 2)})
        out.append({"lines": lines_json})
    return out


def parse_plain(path: Path):
    blocks = re.split(r"\n\s*\n", path.read_text(encoding="utf-8").strip())
    return [[ln.strip() for ln in b.splitlines() if ln.strip()] for b in blocks if b.strip()]


def time_plain(stanzas_text, start: float, end: float, gap: float = 1.3):
    n_gaps = len(stanzas_text) - 1
    total_chars = sum(len(x) for st in stanzas_text for x in st) or 1
    avail = max(end - start - gap * n_gaps, 1.0)
    t = start
    out = []
    for st in stanzas_text:
        lines_json = []
        for x in st:
            dur = avail * len(x) / total_chars
            lines_json.append({"text": x, "start": round(t, 2), "end": round(t + dur, 2)})
            t += dur
        out.append({"lines": lines_json})
        t += gap
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--lrc")
    src.add_argument("--text")
    ap.add_argument("--start", type=float, default=0.8, help="(teks biasa) detik mulai lirik pertama")
    ap.add_argument("--end", type=float, help="(teks biasa) detik selesai lirik terakhir")
    ap.add_argument("--lines-per-stanza", type=int, default=2, help="(LRC tanpa baris kosong) isi per bait")
    ap.add_argument("--gap", type=float, default=3.5, help="(LRC) jeda > N detik = bait baru")
    ap.add_argument("--keywords", help="daftar keyword dipisah koma, urut per bait")
    ap.add_argument("--title", default="lyrics", help="nama fungsi/skrip di baris pertama")
    ap.add_argument("--style", choices=["terminal", "code"], default="terminal")
    ap.add_argument("--user", default="root")
    ap.add_argument("--host", default="xiobaii")
    ap.add_argument("--handle", default="")
    ap.add_argument("--theme", default="ember")
    ap.add_argument("--audio")
    ap.add_argument("--audio-offset", type=float, default=0.0)
    ap.add_argument("-o", "--out", default="config.json")
    a = ap.parse_args()

    if a.lrc:
        stanzas = group_lrc(parse_lrc(Path(a.lrc)), a.lines_per_stanza, a.gap)
    else:
        if a.end is None:
            sys.exit("--text butuh --end (detik selesai lirik terakhir).")
        stanzas = time_plain(parse_plain(Path(a.text)), a.start, a.end)

    kws = [k.strip() for k in a.keywords.split(",")] if a.keywords else []
    if kws and len(kws) != len(stanzas):
        print(f"PERINGATAN: {len(kws)} keyword untuk {len(stanzas)} bait; sisanya jadi TODO.", file=sys.stderr)
    for i, st in enumerate(stanzas):
        st["keyword"] = kws[i] if i < len(kws) and kws[i] else f"TODO_{i+1}"

    cfg = {
        "style": a.style, "title": a.title, "user": a.user, "host": a.host,
        "handle": a.handle, "theme": a.theme, "audio": a.audio, "audio_offset": a.audio_offset,
        "stanzas": stanzas,
    }
    Path(a.out).write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(stanzas)} bait -> {a.out}")
    for i, st in enumerate(stanzas):
        print(f"  [{st['keyword']}] " + " / ".join(l["text"] for l in st["lines"]))
    if any(st["keyword"].startswith("TODO") for st in stanzas):
        print("\nIsi keyword TODO_* di config.json sebelum render (lihat references/lyric-mapping.md).")


if __name__ == "__main__":
    main()
