#!/usr/bin/env python3
"""Galeri tema: render 1 frame per tema dari config lalu tempel jadi satu gambar kontak.

  python scripts/theme_gallery.py config.json --t 8 -o galeri.png
  python scripts/theme_gallery.py config.json --palettes -o palet.png   # galeri palet teks (tema dari config)

Dipakai sebelum render penuh supaya user bisa melihat dan memilih tema/warna.
"""
import argparse, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_video as rv  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--t", type=float, default=8.0, help="detik frame yang dipreview")
    ap.add_argument("--palettes", action="store_true", help="galeri palet teks, bukan tema")
    ap.add_argument("--width", type=int, default=288)
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("-o", "--out", default="galeri.png")
    a = ap.parse_args()

    names = list(rv.TEXT_PALETTES) if a.palettes else rv.list_themes()
    flag = "--palette" if a.palettes else "--theme"
    tiles = []
    with tempfile.TemporaryDirectory() as td:
        for n in names:
            f = Path(td) / f"{n}.png"
            subprocess.run([sys.executable, str(HERE / "render_video.py"), a.config, flag, n,
                            "--preview", str(a.t), "--width", str(a.width), "--ssaa", "1", "-o", str(f)],
                           check=True, capture_output=True)
            tiles.append((n, Image.open(f).convert("RGB")))
    w, h = tiles[0][1].size
    cols = min(a.cols, len(tiles)); rows = -(-len(tiles) // cols)
    pad, lab = 10, 30
    sheet = Image.new("RGB", (cols * (w + pad) + pad, rows * (h + lab + pad) + pad), (18, 18, 22))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    for i, (n, im) in enumerate(tiles):
        x = pad + (i % cols) * (w + pad); y = pad + (i // cols) * (h + lab + pad)
        d.text((x + 4, y + 4), n, fill=(235, 235, 240), font=font)
        sheet.paste(im, (x, y + lab))
    sheet.save(a.out)
    print("galeri ->", a.out, "|", ", ".join(names))


if __name__ == "__main__":
    main()
