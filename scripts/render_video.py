#!/usr/bin/env python3
"""
render_video.py - render lyric video "lirik diketik sebagai kode" (vertikal 9:16).

Pakai:
  python scripts/render_video.py config.json -o out.mp4 [--audio lagu.mp3]
  python scripts/render_video.py config.json --preview 6.5 -o frame.png   # cek 1 frame
  python scripts/render_video.py config.json --timeline                   # cek jadwal ketikan

Format config: lihat references/config-schema.md
Dependensi: python3, numpy, opencv-python(-headless), Pillow, ffmpeg (libx264 + aac).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SKILL_DIR = Path(__file__).resolve().parent.parent
BASE_W = 576  # semua ukuran di bawah ditulis untuk lebar 576 lalu diskalakan

# ----------------------------------------------------------------------------
# Layout (hasil ukur dari video referensi, lebar 576 px)
# ----------------------------------------------------------------------------
L = dict(
    font_size=43,        # px, font kode
    pitch=116,           # jarak antarbaris di tengah layar
    active_y=0.418,      # posisi vertikal baris aktif (fraksi tinggi)
    band_h=128,          # tinggi highlight baris aktif
    x_header=0.19,       # x kiri baris header (fraksi lebar)
    x_call=0.243,        # x kiri nama fungsi dan ');'
    x_string=0.275,      # x kiri string lirik
    follow=0.78,         # kursor tidak boleh lewat batas ini (kamera geser)
    roll_deg=-3.7,       # kemiringan bidang kode (kanan lebih tinggi)
    keystone=0.41,       # kekuatan perspektif (atas lebih besar)
    reflect_axis=0.494,  # garis cermin pantulan (fraksi tinggi)
    n_bars=20,
    intro_zoom_from=0.62,
    intro_seconds=1.2,
    cursor_lead=0.25,    # kursor pindah ke baris berikut sedikit sebelum mengetik
)

DEFAULT_THEME = "ember"
EXTRA_THEME = {  # dipakai mode terminal; boleh dioverride di theme
    "prompt_user": "#7ee787",
    "prompt_path": "#79b8ff",
    "titlebar": "#14141f",
    "titlebar_text": "#c9cbe0",
}

FONT_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeMonoBold.ttf",
    "/System/Library/Fonts/Menlo.ttc",
    "C:/Windows/Fonts/consolab.ttf",
]
FONT_REG = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeMono.ttf",
    "/System/Library/Fonts/Menlo.ttc",
    "C:/Windows/Fonts/consola.ttf",
]

IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


# ----------------------------------------------------------------------------
# Util
# ----------------------------------------------------------------------------
def hex2rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def smoothstep(a: float, b: float, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ease_out_cubic(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def load_font(paths, size):
    for p in paths:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


# Palet warna teks: menimpa warna teks tema tanpa mengubah latar. Pilih lewat
# config "text_palette" atau CLI --palette. "theme" = pakai warna bawaan tema.
TEXT_PALETTES = {
    "theme":  {},
    "cream":  {"string": "#ffe6b0", "keyword": "#ffd479", "decl": "#e0a85c", "prompt_user": "#ffd479", "prompt_path": "#f6ead2"},
    "white":  {"string": "#ffffff", "keyword": "#ffffff", "decl": "#d0d0dc", "prompt_user": "#ffffff", "prompt_path": "#c0c0d0"},
    "gold":   {"string": "#ffd24d", "keyword": "#ffc933", "decl": "#ff9f1c", "prompt_user": "#ffc933", "prompt_path": "#ff9f1c"},
    "mint":   {"string": "#9dffdc", "keyword": "#4dffc3", "decl": "#7dd3fc", "prompt_user": "#4dffc3", "prompt_path": "#7dd3fc"},
    "pink":   {"string": "#ffb0d6", "keyword": "#ff7fbf", "decl": "#c9a8ff", "prompt_user": "#ff7fbf", "prompt_path": "#c9a8ff"},
    "ice":    {"string": "#a8e0ff", "keyword": "#8fdcff", "decl": "#a8b8ff", "prompt_user": "#8fdcff", "prompt_path": "#a8b8ff"},
    "red":    {"string": "#ffa3a3", "keyword": "#ff5a5f", "decl": "#ff9a8a", "prompt_user": "#ff5a5f", "prompt_path": "#ff9a8a"},
    "lime":   {"string": "#d0ff7a", "keyword": "#b6ff3c", "decl": "#5dff8f", "prompt_user": "#b6ff3c", "prompt_path": "#5dff8f"},
}
THEMES_DIR = SKILL_DIR / "assets/themes"


def list_themes() -> list[str]:
    return sorted(p.stem for p in THEMES_DIR.glob("*.json"))


def load_theme(spec, palette=None, colors=None) -> dict:
    """spec: nama preset / path JSON / objek warna. palette: nama di TEXT_PALETTES.
    colors: dict warna bebas (#rrggbb) yang menimpa semuanya (urutan: tema < palette < colors)."""
    base = {**EXTRA_THEME, **json.loads((THEMES_DIR / f"{DEFAULT_THEME}.json").read_text())}
    if spec is None:
        th = base
    elif isinstance(spec, str):
        p = THEMES_DIR / f"{spec}.json"
        if not p.exists():
            p = Path(spec)
        if not p.exists():
            sys.exit(f"Tema '{spec}' tidak ditemukan. Tersedia: {', '.join(list_themes())}")
        th = {**base, **json.loads(p.read_text())}
    else:
        th = {**base, **spec}
    if palette:
        if palette not in TEXT_PALETTES:
            sys.exit(f"Palet teks '{palette}' tidak ada. Tersedia: {', '.join(TEXT_PALETTES)}")
        th = {**th, **TEXT_PALETTES[palette]}
    if colors:
        th = {**th, **{k: v for k, v in colors.items() if not k.startswith("_")}}
    return th


# ----------------------------------------------------------------------------
# Timeline: config -> baris kode yang diketik
# ----------------------------------------------------------------------------
class Row:
    def __init__(self, kind, segs, level, t0, t1, pre=0):
        self.kind = kind          # header | call | string | close | end
        self.segs = segs          # [(teks, role)]
        self.level = level        # 0 header, 1 call, 2 string
        self.t0, self.t1 = t0, t1
        self.pre = pre            # jumlah karakter awal yang muncul instan (prompt shell)
        self.text = "".join(t for t, _ in segs)
        self.reveal = self._reveal_times()

    def _reveal_times(self):
        n = len(self.text)
        if self.kind == "header" or self.t1 <= self.t0:
            return np.full(n, self.t0 - 10.0)
        rev = np.full(n, self.t0, dtype=np.float64)
        body = self.text[self.pre:]
        if body:
            w = [1.5 if ch == " " else 2.4 if ch in ",.;!?" else 0.6 if ch == '"' else 1.0 for ch in body]
            cum = np.concatenate([[0.0], np.cumsum(w)[:-1]])
            rev[self.pre:] = self.t0 + (self.t1 - self.t0) * cum / (cum[-1] + w[-1])
        return rev

    def count_at(self, t: float) -> int:
        return int(np.searchsorted(self.reveal, t, side="right"))

    def x_frac(self):
        return {0: L["x_header"], 1: L["x_call"], 2: L["x_string"]}[self.level]


def clean_ident(s: str, fallback: str, warn: list) -> str:
    s = (s or "").strip()
    if IDENT.match(s):
        return s
    fixed = re.sub(r"[^A-Za-z0-9_]", "_", s)
    if not fixed or not re.match(r"[A-Za-z_]", fixed[0]):
        fixed = "_" + fixed if fixed else fallback
    warn.append(f"identifier '{s}' diganti menjadi '{fixed}'")
    return fixed


def balanced_wrap(text: str, max_chars: int) -> list[str]:
    """Pecah baris panjang jadi bagian sama panjang (hindari satu kata yatim di baris akhir)."""
    if len(text) <= max_chars:
        return [text]
    n = math.ceil(len(text) / max_chars)
    target = math.ceil(len(text) / n) + 2
    return textwrap.wrap(text, width=target, break_long_words=False) or [text]


def build_rows(cfg: dict, allow_placeholders: bool):
    warns: list[str] = []
    rows: list[Row] = []
    style = cfg.get("style", "terminal")
    max_chars = int(cfg.get("max_chars", 28 if style == "code" else 30))
    title = clean_ident(cfg.get("title", "lyrics"), "lyrics", warns)

    user = cfg.get("user", "root")
    host = cfg.get("host", "xiobaii")
    cwd = cfg.get("cwd", "~")
    sigil = "# " if user == "root" else "$ "
    prompt = [(f"{user}@{host}", "p_user"), (":", "punct"), (cwd, "p_path"), (sigil, "punct")]
    plen = sum(len(t) for t, _ in prompt)

    if cfg.get("header", True):
        if style == "terminal":
            cmd = cfg.get("header_cmd", f"./{title}.sh")
            rows.append(Row("header", prompt + [(cmd, "name")], 0, -1.0, -1.0, pre=plen))
        else:
            decl = cfg.get("header_decl", "async function")
            segs = [(decl + " ", "decl"), (title, "name"), (cfg.get("header_suffix", "() {"), "punct")]
            rows.append(Row("header", segs, 0, -1.0, -1.0))

    prev_end = 0.0
    stanzas = cfg.get("stanzas", [])
    if not stanzas:
        sys.exit("Config tidak punya 'stanzas'.")

    for si, st in enumerate(stanzas):
        kw = clean_ident(st.get("keyword", ""), f"verse{si+1}", warns)
        if kw.upper().startswith("TODO") and not allow_placeholders:
            sys.exit(f"Stanza {si+1}: keyword masih placeholder ('{kw}'). Ganti dengan kata kunci "
                     f"bermakna (lihat references/lyric-mapping.md), atau pakai --allow-placeholders.")
        lines = st.get("lines", [])
        if not lines:
            sys.exit(f"Stanza {si+1} tidak punya 'lines'.")

        starts = [float(ln["start"]) for ln in lines]
        ends = []
        for j, ln in enumerate(lines):
            if "end" in ln and ln["end"] is not None:
                ends.append(float(ln["end"]))
            else:
                nxt = starts[j + 1] - 0.3 if j + 1 < len(lines) else starts[j] + max(1.2, 0.09 * len(ln["text"]))
                ends.append(max(nxt, starts[j] + 0.4))

        kw_dur = 0.05 * len(kw) + 0.2
        kw_t0 = float(st["start"]) if "start" in st else starts[0] - kw_dur - 0.15
        kw_t0 = max(kw_t0, prev_end + 0.02, 0.0)
        kw_t1 = kw_t0 + kw_dur
        if style == "terminal":
            rows.append(Row("call", prompt + [(kw, "keyword"), (" \\", "punct")], 0, kw_t0, kw_t1, pre=plen))
        else:
            rows.append(Row("call", [(kw, "keyword"), ("(", "punct")], 1, kw_t0, kw_t1))
        prev_end = kw_t1

        str_rows = []
        for ln, s0, s1 in zip(lines, starts, ends):
            text = ln["text"].strip().replace("\\", "\\\\").replace('"', '\\"')
            chunks = balanced_wrap(text, max_chars)
            tot = sum(len(c) for c in chunks)
            t = s0
            for c in chunks:
                dt = (s1 - s0) * len(c) / tot
                str_rows.append([c, t, t + dt])
                t += dt
        for k, (c, a, b) in enumerate(str_rows):
            if a < prev_end:
                if prev_end - a > 0.4:  # geseran kecil (<0.4s) wajar, tidak perlu diberi tahu
                    warns.append(f"stanza {si+1}: baris '{c[:20]}' mulai {a:.2f}s bertabrakan dengan "
                                 f"ketikan sebelumnya (selesai {prev_end:.2f}s), digeser")
                shift = prev_end + 0.02 - a
                a += shift
                b = max(b + shift, a + 0.3)
            last = k == len(str_rows) - 1
            if style == "terminal":
                segs = [("> ", "punct"), (f'"{c}"', "string")] + ([] if last else [(" \\", "punct")])
                rows.append(Row("string", segs, 0, a, b, pre=2))
            else:
                segs = [(f'"{c}"', "string")] + ([] if last else [(",", "punct")])
                rows.append(Row("string", segs, 2, a, b))
            prev_end = b

        if style == "code":
            close_t0 = prev_end + 0.08
            rows.append(Row("close", [(");", "punct")], 1, close_t0, close_t0 + 0.22))
            prev_end = close_t0 + 0.22

    if style == "terminal":
        rows.append(Row("end", prompt, 0, prev_end + 0.4, prev_end + 0.6, pre=plen))
        prev_end += 0.6
    elif cfg.get("header", True) and cfg.get("close_brace", True):
        rows.append(Row("end", [("}", "punct")], 0, prev_end + 0.15, prev_end + 0.35))
        prev_end += 0.35
    return rows, warns, prev_end


def apply_style(cfg: dict) -> str:
    """Atur layout sesuai gaya: 'terminal' (default, ala shell Linux) atau 'code' (ala video referensi)."""
    style = cfg.get("style", "terminal")
    if style == "terminal":
        L.update(font_size=34, pitch=104, band_h=112, x_header=0.085, x_call=0.085,
                 x_string=0.085, follow=0.80)
    if "font_size" in cfg:
        L["font_size"] = float(cfg["font_size"])
    return style


def current_row(rows, t, lead):
    cur = 0
    for i, r in enumerate(rows):
        if r.kind == "header":
            continue
        if t >= r.t0 - lead:
            cur = i
        else:
            break
    return cur


# ----------------------------------------------------------------------------
# Audio -> tinggi bar waveform
# ----------------------------------------------------------------------------
def audio_bands(audio: str | None, offset: float, dur: float, fps: int, n_frames: int,
                rows, n_bars: int) -> np.ndarray:
    rng = np.random.default_rng(7)
    if audio and Path(audio).exists():
        sr = 22050
        cmd = ["ffmpeg", "-v", "error", "-ss", str(offset), "-t", str(dur + 0.5), "-i", audio,
               "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
        raw = subprocess.run(cmd, stdout=subprocess.PIPE).stdout
        sig = np.frombuffer(raw, dtype=np.float32)
        if len(sig) > 2048:
            win = np.hanning(2048).astype(np.float32)
            edges = np.geomspace(60, 7500, n_bars + 1)
            freqs = np.fft.rfftfreq(2048, 1 / sr)
            idx = [np.where((freqs >= edges[i]) & (freqs < edges[i + 1]))[0] for i in range(n_bars)]
            out = np.zeros((n_frames, n_bars), np.float32)
            for f in range(n_frames):
                c = int(f / fps * sr)
                seg = sig[max(0, c - 1024): c + 1024]
                if len(seg) < 2048:
                    seg = np.pad(seg, (0, 2048 - len(seg)))
                mag = np.abs(np.fft.rfft(seg * win))
                for b in range(n_bars):
                    out[f, b] = mag[idx[b]].mean() if len(idx[b]) else 0.0
            out = np.log1p(out * 6.0)
            out /= max(np.percentile(out, 97), 1e-6)
            out = np.clip(out, 0, 1)
            sm = np.zeros_like(out)
            cur = np.zeros(n_bars, np.float32)
            for f in range(n_frames):          # naik cepat, turun pelan
                tgt = out[f]
                k = np.where(tgt > cur, 0.65, 0.18)
                cur = cur + (tgt - cur) * k
                sm[f] = cur
            return sm
    # tanpa audio: bar sintetis, bergerak mengikuti aktivitas mengetik
    out = np.zeros((n_frames, n_bars), np.float32)
    ph = rng.uniform(0, 6.28, n_bars)
    sp = rng.uniform(2.0, 5.5, n_bars)
    for f in range(n_frames):
        t = f / fps
        typing = any(r.t0 <= t <= r.t1 for r in rows if r.kind != "header")
        amp = 0.75 if typing else 0.3
        v = 0.5 + 0.5 * np.sin(sp * t + ph)
        out[f] = np.clip(amp * v * (0.6 + 0.4 * np.sin(1.3 * t + ph * 0.5) ** 2), 0, 1)
    return out


# ----------------------------------------------------------------------------
# Renderer
# ----------------------------------------------------------------------------
class Ctx:
    pass


def make_ctx(cfg, rows, duration, W, fps, ss, audio, theme, n_frames):
    c = Ctx()
    c.cfg, c.rows, c.dur, c.W, c.fps, c.ss, c.n_frames = cfg, rows, duration, W, fps, ss, n_frames
    c.style = cfg.get("style", "terminal")
    c.show_ln = cfg.get("line_numbers", c.style == "code")
    c.host_label = f'{cfg.get("user", "root")}@{cfg.get("host", "xiobaii")}: {cfg.get("cwd", "~")}'
    c.H = int(round(W * 16 / 9 / 2)) * 2
    c.s = W / BASE_W
    c.th = {k: (v if not isinstance(v, str) or not v.startswith("#") else hex2rgb(v))
            for k, v in theme.items()}
    c.th["particles"] = [hex2rgb(h) for h in theme["particles"]]
    c.th["bg_stops"] = [(p, hex2rgb(h)) for p, h in theme["bg_stops"]]
    c.fs = L["font_size"] * c.s
    c.font_b = load_font(FONT_BOLD, int(round(c.fs * ss)))
    c.font_r = load_font(FONT_REG, int(round(c.fs * ss)))
    c.font_ln = load_font(FONT_REG, int(round(c.fs * 0.46 * ss)))
    c.cw = c.font_b.getlength("M") / ss  # lebar karakter (px, 1x)
    c.pitch = L["pitch"] * c.s
    c.act_y = L["active_y"] * c.H
    c.ox = W // 2  # offset layer horizontal (layer lebarnya 2W)
    c.audio = audio
    c.bands = audio_bands(audio, cfg.get("audio_offset", 0.0), duration, fps, n_frames, rows, L["n_bars"])
    c.bg = make_background(c)
    c.band = make_band(c)
    c.particles = make_particles(c)
    c.cam = simulate_camera(c)
    return c


def make_background(c) -> np.ndarray:
    W, H = c.W, c.H
    ys = np.linspace(0, 1, H)
    stops = c.th["bg_stops"]
    col = np.zeros((H, 3), np.float32)
    for ch in range(3):
        col[:, ch] = np.interp(ys, [p for p, _ in stops], [rgb[ch] for _, rgb in stops])
    bg = np.repeat(col[:, None, :], W, axis=1)
    xs = np.linspace(-1, 1, W)[None, :, None]
    edge = np.array(c.th["edge"], np.float32)[None, None, :]
    k = np.clip(np.abs(xs) ** 2.2, 0, 1) * 0.85
    bg = bg * (1 - k) + edge * k
    return bg / 255.0


def make_band(c) -> np.ndarray:
    """Highlight baris aktif, premultiplied RGBA (uint8) di layer selebar 2W."""
    W, H, s = c.W, c.H, c.s
    LW = 2 * W
    bh = L["band_h"] * s
    y0, y1 = int(c.act_y - bh / 2), int(c.act_y + bh / 2)
    u = np.arange(LW) - c.ox
    ramp = smoothstep(-0.04 * W, 0.14 * W, u)[None, :]
    a = np.zeros((H, LW), np.float32)
    a[y0:y1, :] = 0.80 * ramp
    fill = np.array(c.th["band_fill"], np.float32)
    bord = np.array(c.th["band_border"], np.float32)
    bt = max(2, int(round(2.2 * s)))
    rgba = np.zeros((H, LW, 4), np.float32)
    rgba[..., :3] = fill[None, None, :] * a[..., None]
    rgba[..., 3] = a * 255
    for yy0, yy1 in ((y0, y0 + bt), (y1 - bt, y1)):
        ba = 0.95 * ramp
        rgba[yy0:yy1, :, :3] = bord[None, None, :] * ba[..., None] + rgba[yy0:yy1, :, :3] * (1 - ba[..., None])
        rgba[yy0:yy1, :, 3] = 255 * ba
    return np.clip(rgba, 0, 255).astype(np.uint8)


def make_particles(c):
    rng = np.random.default_rng(11)
    n = 38
    return dict(
        x=rng.uniform(0, c.W, n), y=rng.uniform(0, c.H, n), v=rng.uniform(4, 14, n) * c.s,
        r=rng.uniform(0.7, 1.8, n) * c.s, ph=rng.uniform(0, 6.28, n), fr=rng.uniform(0.3, 1.1, n),
        col=rng.choice(len(c.th["particles"]), n, p=[0.7, 0.2, 0.1][:len(c.th["particles"])] if len(c.th["particles"]) == 3 else None), a=rng.uniform(0.18, 0.6, n),
    )


def simulate_camera(c):
    rows, fps, W = c.rows, c.fps, c.W
    scroll, camx = 0.0, 0.0
    dt = 1.0 / fps
    a_s = 1 - math.exp(-dt / 0.17)
    a_x = 1 - math.exp(-dt / 0.28)
    out = []
    for f in range(c.n_frames):
        t = f * dt
        cur = current_row(rows, t, L["cursor_lead"])
        r = rows[cur]
        cx = r.x_frac() * W + r.count_at(t) * c.cw
        tx = max(0.0, cx - L["follow"] * W)
        scroll += (cur - scroll) * a_s
        camx += (tx - camx) * a_x
        out.append((scroll, camx, cur))
    return out


def homography(c, t: float) -> np.ndarray:
    """Matriks layer(1x) -> layar: geser, rotasi, perspektif, zoom intro, goyangan kamera."""
    W, s = c.W, c.s
    px, py = 0.5 * W, c.act_y
    a = math.radians(L["roll_deg"]) + 0.006 * math.sin(2 * math.pi * t / 7.0)
    z = L["intro_zoom_from"] + (1 - L["intro_zoom_from"]) * ease_out_cubic(t / L["intro_seconds"])
    z *= 1.0 + 0.006 * math.sin(2 * math.pi * t / 9.0)
    k = L["keystone"] / c.H

    def T(x, y):
        return np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], np.float64)

    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]], np.float64)
    P = np.array([[1, 0, 0], [0, 1, 0], [0, k, 1]], np.float64)
    Z = np.array([[z, 0, 0], [0, z, 0], [0, 0, 1]], np.float64)
    sway = 3.0 * s * math.sin(2 * math.pi * t / 8.0)
    return T(px + sway, py) @ Z @ P @ R @ T(-px, -py) @ T(-c.ox, 0)


def draw_text_layer(c, t, scroll, camx, cur):
    ss, W, H, s = c.ss, c.W, c.H, c.s
    LW = 2 * W
    pm = Image.new("RGB", (LW * ss, H * ss), (0, 0, 0))
    al = Image.new("L", (LW * ss, H * ss), 0)
    dp, da = ImageDraw.Draw(pm), ImageDraw.Draw(al)
    th = c.th
    role_col = {"decl": th["decl"], "name": th["name"], "keyword": th["keyword"],
                "string": th["string"], "punct": th["punct"],
                "p_user": th["prompt_user"], "p_path": th["prompt_path"]}
    role_font = {k: c.font_b for k in role_col}

    for i, r in enumerate(c.rows):
        yc = c.act_y + (i - scroll) * c.pitch
        if yc < -2.5 * c.pitch or yc > H * 0.70:
            continue
        n = r.count_at(t)
        is_cur = i == cur
        if n == 0 and not is_cur:
            continue
        d = scroll - i
        op = 1.0 if abs(d) < 0.55 else max(0.26, 0.92 - 0.15 * (abs(d) - 0.55))
        x = c.ox + r.x_frac() * W - camx
        done = 0
        for text, role in r.segs:
            if done >= n:
                break
            vis = text[: n - done]
            done += len(text)
            col = tuple(int(v * op) for v in role_col[role])
            xy = (x * ss, yc * ss)
            dp.text(xy, vis, font=role_font[role], fill=col, anchor="lm")
            da.text(xy, vis, font=role_font[role], fill=int(255 * op), anchor="lm")
            x += len(vis) * c.cw
        # nomor baris (gutter tetap, tidak ikut geser horizontal)
        if c.show_ln and (n > 0 or is_cur):
            ncol = th["lineno_active"] if is_cur else th["lineno_dim"]
            nop = 0.95 if is_cur else 0.38 * op
            gx = (c.ox + 0.035 * W) * ss
            dp.text((gx, yc * ss), str(i + 1), font=c.font_ln,
                    fill=tuple(int(v * nop) for v in ncol), anchor="lm")
            da.text((gx, yc * ss), str(i + 1), font=c.font_ln, fill=int(255 * nop), anchor="lm")
        # kursor
        if is_cur:
            idle = (t - (r.reveal[n - 1] if n > 0 else r.t0 - 1)) > 0.4
            on = (not idle) or (int(t * 1.9) % 2 == 0)
            if on:
                cx0 = (c.ox + r.x_frac() * W - camx + n * c.cw + 2 * s) * ss
                ch = 1.95 * c.fs * ss
                cw_ = max(2.0, 0.30 * c.fs * ss)
                box = [cx0, yc * ss - ch / 2, cx0 + cw_, yc * ss + ch / 2]
                dp.rounded_rectangle(box, radius=cw_ * 0.3, fill=th["cursor"])
                da.rounded_rectangle(box, radius=cw_ * 0.3, fill=255)
    return np.dstack([np.asarray(pm), np.asarray(al)])


def warp(layer, M, c, ss):
    S = np.diag([ss, ss, 1.0])
    Mss = S @ M @ np.linalg.inv(S)
    out = cv2.warpPerspective(layer, Mss, (c.W * ss, c.H * ss), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if ss > 1:
        out = cv2.resize(out, (c.W, c.H), interpolation=cv2.INTER_AREA)
    return out.astype(np.float32) / 255.0


def reflection(c, text):
    H, W, s = c.H, c.W, c.s
    ax = int(L["reflect_axis"] * H)
    below = H - ax
    top = max(0, ax - below)
    src = text[top:ax][::-1]
    refl = np.zeros((below, W, 4), np.float32)
    refl[: len(src)] = src
    b1 = cv2.GaussianBlur(refl, (0, 0), 2.2 * s)
    b2 = cv2.GaussianBlur(refl, (0, 0), 7.5 * s)
    d = (np.arange(below) / (0.34 * H)).astype(np.float32)
    w = np.clip(d, 0, 1)[:, None, None]
    out = b1 * (1 - w) + b2 * w
    fade = (np.clip(1 - d, 0, 1) ** 1.4 * 0.72)[:, None, None]
    out *= fade
    out[..., :3] *= np.array([0.85, 0.92, 1.0], np.float32)
    full = np.zeros((H, W, 4), np.float32)
    full[ax:] = out
    return full


def draw_particles(c, t):
    p, W, H, s = c.particles, c.W, c.H, c.s
    ov = np.zeros((H, W, 3), np.uint8)
    for i in range(len(p["x"])):
        y = (p["y"][i] - p["v"][i] * t) % (H * 1.05)
        x = p["x"][i] + 9 * s * math.sin(0.5 * t + p["ph"][i])
        tw = 0.55 + 0.45 * math.sin(2 * math.pi * p["fr"][i] * t + p["ph"][i])
        col = np.array(c.th["particles"][p["col"][i]], np.float32) * p["a"][i] * tw
        cv2.circle(ov, (int(x), int(y)), max(1, int(round(p["r"][i]))), tuple(int(v) for v in col),
                   -1, cv2.LINE_AA)
    glow = cv2.GaussianBlur(ov, (0, 0), 3.0 * s)
    return (ov.astype(np.float32) * 0.8 + glow.astype(np.float32) * 1.1) / 255.0


def draw_ui(c, frame_u8, f, t):
    """Waveform + progress bar + watermark. Digambar 3x supersample lalu diturunkan."""
    W, H, s = c.W, c.H, c.s
    k = 3
    y_top = int(0.86 * H)
    hh = H - y_top
    pm = Image.new("RGB", (W * k, hh * k), (0, 0, 0))
    al = Image.new("L", (W * k, hh * k), 0)
    dp, da = ImageDraw.Draw(pm), ImageDraw.Draw(al)
    xl, xr = 0.245 * W, 0.757 * W
    nb = L["n_bars"]
    pitch = (xr - xl) / nb
    bw = pitch * 0.68
    yb = 0.919 * H - y_top
    hmin, hmax = 0.008 * H, 0.04 * H
    profile = 0.55 + 0.45 * np.sin(np.linspace(0.15, math.pi - 0.15, nb))
    base, hot = np.array(c.th["wave"], np.float32), np.array(c.th["wave_hot"], np.float32)
    for b in range(nb):
        v = float(c.bands[min(f, len(c.bands) - 1), b]) * profile[b]
        h = hmin + (hmax - hmin) * v
        col = tuple(int(x) for x in base * (1 - v) + hot * v)
        x0 = xl + b * pitch + (pitch - bw) / 2
        box = [x0 * k, (yb - h) * k, (x0 + bw) * k, yb * k]
        dp.rounded_rectangle(box, radius=bw * k / 2, fill=col)
        da.rounded_rectangle(box, radius=bw * k / 2, fill=255)
    # progress
    ty = 0.9404 * H - y_top
    th_ = max(3.0, 4 * s)
    prog = min(max(t / c.dur, 0.0), 1.0)
    xp = xl + (xr - xl) * prog
    for fill, x_a, x_b, a_ in ((c.th["track"], xl, xr, 255), (c.th["progress"], xl, xp, 255)):
        box = [x_a * k, (ty - th_ / 2) * k, max(x_b, x_a + 1) * k, (ty + th_ / 2) * k]
        dp.rounded_rectangle(box, radius=th_ * k / 2, fill=fill)
        da.rounded_rectangle(box, radius=th_ * k / 2, fill=a_)
    rr = 5.4 * s
    dp.ellipse([(xp - rr) * k, (ty - rr) * k, (xp + rr) * k, (ty + rr) * k], fill=(255, 255, 255))
    da.ellipse([(xp - rr) * k, (ty - rr) * k, (xp + rr) * k, (ty + rr) * k], fill=255)
    pm = np.asarray(pm.resize((W, hh), Image.LANCZOS)).astype(np.float32)
    al = np.asarray(al.resize((W, hh), Image.LANCZOS)).astype(np.float32) / 255.0
    reg = frame_u8[y_top:H].astype(np.float32)
    frame_u8[y_top:H] = np.clip(reg * (1 - al[..., None]) + pm, 0, 255).astype(np.uint8)


def draw_titlebar(c, frame_u8):
    """Title bar jendela terminal Linux di atas layar: tiga titik + 'root@host: ~'."""
    W, H, s = c.W, c.H, c.s
    k = 3
    bh = int(0.058 * H)
    img = Image.new("RGBA", (W * k, bh * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    tb = c.th["titlebar"]
    d.rectangle([0, 0, W * k, bh * k], fill=(*tb, 235))
    d.rectangle([0, (bh - 2) * k, W * k, bh * k], fill=(255, 255, 255, 26))
    r = 6.6 * s * k
    for i, col in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        cx = (0.055 * W + i * 0.052 * W) * k
        d.ellipse([cx - r, bh * k / 2 - r, cx + r, bh * k / 2 + r], fill=(*col, 255))
    f = load_font(FONT_REG, int(round(15.5 * s * k)))
    d.text((W * k * 0.56, bh * k / 2), c.host_label, font=f, fill=(*c.th["titlebar_text"], 255), anchor="mm")
    img = img.resize((W, bh), Image.LANCZOS)
    base = Image.fromarray(frame_u8[:bh]).convert("RGBA")
    base.alpha_composite(img)
    frame_u8[:bh] = np.asarray(base.convert("RGB"))


def draw_watermark(c, frame_u8):
    handle = c.cfg.get("handle", "")
    if not handle:
        return
    img = Image.fromarray(frame_u8)
    d = ImageDraw.Draw(img, "RGBA")
    f = load_font(FONT_REG, max(8, int(round(12.5 * c.s))))
    col = c.th["watermark"]
    y = 0.085 * c.H if c.style == "terminal" else 0.0345 * c.H
    d.text((c.W / 2, y), handle, font=f, fill=(*col, 165), anchor="mm")
    frame_u8[:] = np.asarray(img)


def render_frame(c, f) -> np.ndarray:
    t = f / c.fps
    scroll, camx, cur = c.cam[f]
    M = homography(c, t)
    intro = min(1.0, 0.25 + t / 0.6)

    text = warp(draw_text_layer(c, t, scroll, camx, cur), M, c, c.ss) * intro
    band = warp(c.band, M, c, 1) * intro
    refl = reflection(c, text)

    fr = c.bg.copy()
    fr += draw_particles(c, t)
    for layer in (band, refl, text):
        fr = fr * (1 - layer[..., 3:4]) + layer[..., :3]
    glow = cv2.GaussianBlur(text[..., :3], (0, 0), 7 * c.s)
    fr += glow * 0.35

    out = np.clip(fr * 255, 0, 255).astype(np.uint8)
    draw_ui(c, out, f, t)
    if c.style == "terminal":
        draw_titlebar(c, out)
    draw_watermark(c, out)
    fo = min(1.0, max(0.0, (c.dur - t) / 0.9))  # fade-out semua elemen di akhir
    if fo < 1.0:
        out = (out.astype(np.float32) * fo).astype(np.uint8)
    return out


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def print_timeline(rows, dur):
    print(f"{'#':>3} {'mulai':>7} {'selesai':>7}  teks")
    for i, r in enumerate(rows):
        print(f"{i+1:>3} {max(r.t0,0):7.2f} {max(r.t1,0):7.2f}  {'  '*r.level}{r.text}")
    print(f"durasi video: {dur:.2f}s")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("-o", "--out", default="lyric_code_video.mp4")
    ap.add_argument("--audio", help="file audio (menimpa config.audio)")
    ap.add_argument("--width", type=int, default=BASE_W, help="lebar px (tinggi otomatis 9:16). Default 576")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--ssaa", type=int, default=None, help="supersampling teks: 1 cepat, 2 halus")
    ap.add_argument("--preview", type=float, help="render 1 frame di detik ini ke PNG (-o)")
    ap.add_argument("--timeline", action="store_true", help="cetak jadwal ketikan lalu keluar")
    ap.add_argument("--max-seconds", type=float, help="potong durasi total video (untuk tes cepat)")
    ap.add_argument("--from", dest="t_from", type=float, help="render potongan: mulai detik ini (video saja, tanpa audio)")
    ap.add_argument("--to", dest="t_to", type=float, help="render potongan: sampai detik ini; gabungkan dengan scripts/join_chunks.sh")
    ap.add_argument("--allow-placeholders", action="store_true")
    ap.add_argument("--theme", help="menimpa config.theme (nama preset)")
    ap.add_argument("--palette", help="menimpa config.text_palette: " + ", ".join(TEXT_PALETTES))
    ap.add_argument("--list-themes", action="store_true", help="cetak tema & palet teks lalu keluar")
    a = ap.parse_args()
    if a.list_themes:
        print("tema:", ", ".join(list_themes()))
        print("palet teks:", ", ".join(TEXT_PALETTES))
        return

    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    apply_style(cfg)
    rows, warns, last_end = build_rows(cfg, a.allow_placeholders)
    for w in warns:
        print("PERINGATAN:", w, file=sys.stderr)
    dur = float(cfg.get("duration") or (last_end + 1.4))
    if a.max_seconds:
        dur = min(dur, a.max_seconds)
    if a.timeline:
        print_timeline(rows, dur)
        return

    W = a.width + (a.width % 2)
    ssaa = a.ssaa or (2 if W <= 720 else 1)
    audio = a.audio or cfg.get("audio")
    if audio and not Path(audio).is_absolute():
        cand = Path(a.config).resolve().parent / audio
        audio = str(cand if cand.exists() else audio)
    if audio and not Path(audio).exists():
        print(f"PERINGATAN: audio '{audio}' tidak ditemukan, pakai bar sintetis & tanpa suara.", file=sys.stderr)
        audio = None

    theme = load_theme(a.theme or cfg.get("theme"), a.palette or cfg.get("text_palette"), cfg.get("colors"))
    n_frames = int(round(dur * a.fps)) + 1 if a.preview is None else int(a.preview * a.fps) + 1
    ctx = make_ctx(cfg, rows, dur, W, a.fps, ssaa, audio, theme, n_frames)

    if a.preview is not None:
        f = n_frames - 1
        img = render_frame(ctx, f)
        Image.fromarray(img).save(a.out)
        print(f"frame t={f/a.fps:.2f}s -> {a.out}")
        return

    total = int(round(dur * a.fps))
    f0 = int(round((a.t_from or 0.0) * a.fps))
    f1 = min(total, int(round(a.t_to * a.fps))) if a.t_to else total
    chunk = a.t_from is not None or a.t_to is not None
    if chunk:
        audio = None  # potongan hanya video; audio ditempel saat join
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{ctx.W}x{ctx.H}", "-r", str(a.fps), "-i", "-"]
    if audio:
        cmd += ["-ss", str(cfg.get("audio_offset", 0.0)), "-i", audio]
    cmd += ["-map", "0:v"]
    if audio:
        cmd += ["-map", "1:a", "-af", f"afade=t=out:st={max(dur-0.9,0):.2f}:d=0.9", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", "-t", f"{(f1 - f0) / a.fps:.3f}", a.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for f in range(f0, f1):
            proc.stdin.write(render_frame(ctx, f).tobytes())
            if (f - f0) % 60 == 0:
                print(f"  frame {f}/{f1}", file=sys.stderr, flush=True)
    finally:
        proc.stdin.close()
        proc.wait()
    print(f"selesai: {a.out} ({ctx.W}x{ctx.H}, {(f1 - f0) / a.fps:.1f}s"
          f"{', potongan ' + str(f0 / a.fps) + '-' + str(f1 / a.fps) + 's' if chunk else ''})")


if __name__ == "__main__":
    main()
