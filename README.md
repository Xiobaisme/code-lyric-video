# Code Lyric Video

Bikin lyric video vertikal 9:16 (TikTok/Reels/Shorts) di mana lirik DIKETIK seperti di terminal Linux (root@xiobaii:~#) atau editor kode, lengkap dengan kursor kuning, highlight baris aktif, kamera miring + pantulan blur, partikel, waveform audio, dan progress bar.

## Screenshot

![Tema dan Palet](galeri_tema.png)
![Palet Warna](galeri_palet.png)

## Fitur

- **9 tema visual**: ember, aurora, sunset, sakura, ocean, neon, matrix, ink, noir
- **9 palet warna teks**: theme, cream, white, gold, mint, pink, ice, red, lime
- **2 gaya tampilan**: terminal (root@host:~#) atau code (async function)
- **Animasi lengkap**: kursor berkedip, kamera geser, pantulan blur, partikel melayang
- **Waveform audio**: bereaksi ke ketukan atau animasi sintetis
- **Watermark**: handle akun (opsional)
- **Export**: MP4 576x1024 (30fps) dengan audio

## Persyaratan

- Python 3.8+
- numpy
- opencv-python (headless)
- Pillow (Pillow-PIL)
- ffmpeg dengan libx264 + aac
- Font monospace (DejaVu Sans Mono, auto-fallback)

Install:
```bash
pip install numpy opencv-python pillow
# ffmpeg biasanya sudah terinstall, pastikan libx264 ada
ffmpeg -version
```

## Cara Pakai

### 1. Siapkan bahan
- Lirik (file .lrc berstempel waktu ATAU teks biasa dengan jeda baris kosong)
- Audio (opsional, tapi disarankan)
- Judul pendek (1 kata Inggris)
- Handle akun (opsional)

### 2. Buat config.json
```bash
# Dari file LRC
python scripts/lyrics_to_code.py --lrc lagu.lrc --title pulang --audio lagu.mp3 -o config.json

# Dari teks biasa
python scripts/lyrics_to_code.py --text lirik.txt --start 0.8 --end 21 --keywords rain,walk,lamp,stay -o config.json
```

### 3. Pilih tema & warna
```bash
python scripts/theme_gallery.py config.json --t 8 -o galeri.png
```
Lihat galeri, pilih tema dan warna yang cocok.

### 4. Edit config.json
- Ganti "theme" (ember/aurora/sunset/sakura/ocean/neon/matrix/ink/noir)
- Ganti "text_palette" (theme/cream/white/gold/mint/pink/ice/red/lime)
- Tambahkan warna bebas di "colors"
- Atur "handle" (kosong = tanpa watermark)

### 5. Render video
```bash
python scripts/render_video.py config.json --audio lagu.mp3 -o output/lyric.mp4
```

**Untuk video >40 detik:** potong jadi beberapa bagian, lalu gabung:
```bash
python scripts/render_video.py config.json --from 0 --to 30 -o part1.mp4
python scripts/render_video.py config.json --from 30 --to 60 -o part2.mp4
bash scripts/join_chunks.sh output/lyric.mp4 lagu.mp3 0 part1.mp4 part2.mp4
```

## Struktur Folder

- `scripts/` - renderer, konversi lirik, galeri, util
- `assets/` - contoh config, 9 tema preset
- `references/` - skema config, spesifikasi visual, troubleshooting
- `galeri_*.png` - pratinjau tema/palet (auto-generate)

## Kontribusi

- Tambah tema baru: buat file JSON di `assets/themes/`
- Perbaiki bug: fork repo, buat branch, commit
- Tambah fitur: baca `references/config-schema.md`
- Tes: `python -m pytest` (belum ada, tapi skrip render_video.py punya --preview)

## Lisensi

MIT License. Lihat [LICENSE](LICENSE).

## Demo

```bash
# Buat audio demo (tanpa lagu asli)
bash scripts/make_demo_audio.sh demo.mp3 22

# Render contoh dari assets/example_config.json
python scripts/render_video.py assets/example_config.json --audio demo.mp3 -o demo.mp4
```

## Catatan

- Video referensi asli pakai font dan warna berbeda; ini versi disesuaikan
- End card TikTok dan logo bukan bagian edit (overlay platform)
- Untuk hasil terbaik, pakai audio asli lagu; waveform bereaksi ke ketukan
- Jangan submit lirik berhak cipta tanpa izin; minta user menempelkannya

---
🤖 Generated with [Claude Code](https://claude.com/claude-code)