---
name: code-lyric-video
description: Bikin lyric video vertikal 9:16 (TikTok/Reels/Shorts) di mana lirik DIKETIK seperti di terminal Linux (root@xiobaii:~#) atau editor kode, lengkap dengan kursor kuning, highlight baris aktif, kamera miring + pantulan blur, partikel, waveform audio, dan progress bar. Pakai skill ini setiap kali user minta lyric video ala terminal/hacker/coding, "lirik diketik", "lirik jadi kode", "edit lagu gaya terminal", "typing lyrics", "code lyric edit", "vidio lirik kayak ngoding", atau mengirim video referensi bergaya itu dan minta dibuatkan versi lain, walau user tidak menyebut kata "skill" atau "lyric video". Ada 9 tema (ember, aurora, sunset, sakura, ocean, neon, matrix, ink, noir) dan 9 palet warna teks; SELALU tampilkan kartu pilihan (AskUserQuestion) sebelum render.
compatibility: Butuh python3 + numpy + opencv-python(-headless) + Pillow, dan ffmpeg dengan libx264/aac. Font monospace (DejaVu Sans Mono, otomatis fallback). Tidak butuh internet.
---

# Code Lyric Video

Mengubah lirik + audio menjadi video vertikal: tiap baris lirik diketik huruf demi huruf dalam
jendela bergaya **terminal Linux** (default) atau **editor kode** (gaya video referensi asli).
Semua dirender oleh `scripts/render_video.py` dari satu file config JSON, jadi hasilnya konsisten
dan bisa diulang dengan tweak kecil.

Dua gaya (`"style"` di config):

| style | tampilan |
|---|---|
| `terminal` (default) | Title bar jendela terminal `root@xiobaii: ~` di atas layar. Baris pertama `root@xiobaii:~# ./judul.sh`. Tiap bait = perintah `root@xiobaii:~# keyword \` lalu baris lirik `> "teks" \`. Berakhir di prompt kosong dengan kursor berkedip. |
| `code` | Persis video referensi: `async function judul() {`, tiap bait = `keyword(` + string lirik + `);`, nomor baris, ditutup `}`. |

Kalau user tidak menyebut gaya, pakai `terminal` dengan user `root` dan host `xiobaii`
(ubah lewat `"user"`, `"host"`, `"cwd"` kalau diminta nama lain).

## Langkah 0: kartu pilihan dulu (wajib)

Setiap kali skill ini dipakai, SEBELUM menyentuh config atau render, munculkan kartu pilihan dengan
`AskUserQuestion` (satu panggilan, maksimal 4 pertanyaan). Jangan langsung merender dengan default.
Kalau user sudah menyebut pilihan itu secara eksplisit ("tema aurora", "teks emas"), lewati
pertanyaan yang sudah terjawab; kalau semuanya sudah jelas, boleh langsung jalan.

Isi kartu (urutan dari yang terpenting):

1. **Tema** (opsi: `ember`, `aurora`, `sunset`, `matrix`; di deskripsi sebut yang lain: `sakura`,
   `ocean`, `neon`, `ink`, `noir`; user bisa ketik sendiri lewat "Other"). Beri tanda "(Disarankan)"
   pada opsi pertama sesuai suasana lagu: sedih/galau -> `ember`/`noir`/`sakura`, tenang -> `aurora`/`ocean`,
   semangat -> `sunset`/`neon`, hacker -> `matrix`/`ink`.
2. **Warna teks** (opsi: `theme` = bawaan tema, `cream`, `gold`, `mint`; lainnya: `white`, `pink`,
   `ice`, `red`, `lime`, atau kode hex lewat "Other").
3. **Gaya** (opsi: `terminal` = root@host:~#, `code` = async function ala video referensi).
4. **Watermark / handle** (opsi: pakai handle yang user punya, tanpa watermark, atau ketik sendiri)
   -- ganti dengan pertanyaan resolusi (576 cepat / 1080 tajam) kalau handle sudah diketahui.

Supaya user bisa memilih sambil melihat, kalau lirik/config sudah ada, buat galeri dulu dan kirim
gambarnya sebelum menampilkan kartu:

```bash
python scripts/theme_gallery.py config.json --t 8 -o galeri_tema.png              # 9 tema
python scripts/theme_gallery.py config.json --palettes --theme ember -o palet.png  # 9 palet teks
```
(Kalau config belum ada, pakai `assets/example_config.json` untuk galeri.) Setelah user menjawab,
tulis jawaban ke config: `"theme"`, `"text_palette"`, `"style"`, `"handle"`.

Kartu juga muncul lagi untuk revisi: kalau user bilang "ganti tema", "warnanya kurang", atau
"bikin versi lain", tampilkan kartu pilihan yang relevan lagi, bukan menebak.

## Alur kerja

1. **Kumpulkan bahan.** Butuh: (a) lirik, (b) waktu tiap baris, (c) file audio (opsional tapi
   disarankan), (d) judul pendek untuk nama skrip, (e) handle akun untuk watermark (opsional),
   (f) gaya/tema kalau user punya selera. Kalau lirik atau waktunya belum ada, tanyakan satu kali
   dengan singkat. Lirik harus berasal dari user: jangan menulis ulang lirik lagu berhak cipta dari
   ingatan dan jangan mencarinya di web. Untuk contoh/tes, pakai lirik orisinal buatan sendiri
   (lihat `assets/example_config.json`).
2. **Dapatkan waktu.** Sandbox tidak punya pengenal suara, jadi waktu harus datang dari user:
   file `.lrc` (terbaik), daftar `menit:detik  baris`, atau cukup "lirik mulai detik X, selesai
   detik Y" (waktu dibagi rata menurut panjang baris). Detail di `references/lyric-mapping.md`.
3. **Konversi ke config:**
   ```bash
   python scripts/lyrics_to_code.py --lrc lagu.lrc --title judul --handle @akun --audio lagu.mp3 -o config.json
   # atau teks biasa (bait dipisah baris kosong):
   python scripts/lyrics_to_code.py --text lirik.txt --start 1.0 --end 22 --title judul -o config.json
   ```
4. **Isi keyword tiap bait.** Script menaruh `TODO_1`, `TODO_2`, ... dan renderer menolak jalan
   selama masih ada. Ganti dengan satu kata Inggris yang mewakili isi bait (`rain`, `walk`, `lamp`),
   seperti video referensi memakai `break`, `storm`, `dark`, `proud`. Panduan memilih ada di
   `references/lyric-mapping.md`. Bisa juga langsung `--keywords rain,walk,lamp,stay`.
5. **Cek jadwal dan tampilan sebelum render penuh:**
   ```bash
   python scripts/render_video.py config.json --timeline          # tabel jadwal ketikan
   python scripts/render_video.py config.json --preview 7.5 -o /tmp/cek.png   # 1 frame
   ```
   Lihat frame preview (`view` file PNG) di 2-3 titik waktu: awal, tengah, baris terpanjang.
   Perbaiki config kalau teks terpotong atau jadwal bertabrakan.
6. **Render:**
   ```bash
   python scripts/render_video.py config.json --audio lagu.mp3 -o /mnt/user-data/outputs/lyric.mp4
   ```
   Kecepatan sekitar 0,2 detik per frame (6 detik kerja per 1 detik video, 576x1024, 30 fps).
   Satu panggilan bash dibatasi 300 detik, jadi **video lebih dari ~40 detik wajib dipotong**:
   ```bash
   python scripts/render_video.py config.json --from 0  --to 30 -o /tmp/p1.mp4
   python scripts/render_video.py config.json --from 30 --to 60 -o /tmp/p2.mp4
   bash scripts/join_chunks.sh /mnt/user-data/outputs/lyric.mp4 lagu.mp3 0 /tmp/p1.mp4 /tmp/p2.mp4
   ```
   (argumen ketiga `join_chunks.sh` = detik awal pemotongan audio; pakai `none` kalau tanpa audio.)
7. **Serahkan** file `.mp4` dengan `SendUserFile` (atau `present_files`). Satu kalimat ringkasan cukup: gaya, durasi,
   resolusi, dan hal yang diasumsikan (misal waktu dibagi rata).

## Hal-hal yang sering salah

- **Keyword harus identifier valid** (huruf/angka/underscore, tanpa spasi). Renderer memperbaiki
  otomatis dan memberi peringatan, tapi lebih baik benar sejak config.
- **Baris panjang** dipecah otomatis jadi beberapa argumen (`max_chars`, default 30 terminal / 28 code).
  Kamera menggeser ke kanan mengikuti kursor, sama seperti video referensi, jadi baris agak panjang
  boleh keluar layar sebentar.
- **Waktu mepet.** Nama fungsi/prompt butuh ~0,5 detik sebelum lirik pertama bait, dan `);` butuh
  ~0,3 detik setelah lirik terakhir. Beri jeda minimal 1,3 detik antarbait. Tabrakan kecil digeser
  otomatis; tabrakan besar diberi PERINGATAN, lalu perpendek `end` baris sebelumnya.
- **Audio tidak ada?** Tetap bisa render: waveform jadi animasi sintetis dan video tanpa suara.
  Untuk uji waveform tanpa lagu asli: `bash scripts/make_demo_audio.sh demo.mp3 22`.
- **Jangan tiru elemen platform.** Video referensi punya logo dan end card TikTok di akhir; itu
  tambahan dari aplikasi, bukan bagian editnya. Skill ini hanya membuat watermark teks (`handle`).
- **Resolusi lebih tinggi** (`--width 1080`) memakan waktu sekitar 3x; render per potongan.

## Kustomisasi cepat

Semua lewat config JSON (daftar lengkap: `references/config-schema.md`):

- Tema (`"theme"`): `ember` (default, dari video asli, bara oranye), `aurora` (hijau teal + ungu),
  `sunset` (senja jingga-pink), `sakura` (plum + pink lembut), `ocean` (biru laut), `neon` (cyan +
  magenta), `matrix` (hijau hacker), `ink` (hitam + mint), `noir` (hitam putih, aksen merah), atau
  objek warna sendiri (`assets/themes/*.json` jadi contoh). Daftar: `python scripts/render_video.py x.json --list-themes`.
- Warna teks (`"text_palette"`): `theme` (bawaan tema), `cream`, `white`, `gold`, `mint`, `pink`, `ice`,
  `red`, `lime`. Hanya menimpa warna teks/prompt, latar tetap dari tema.
- Warna bebas (`"colors"`): objek hex yang menimpa semuanya, mis. `{"string": "#ffd700", "cursor": "#ffffff"}`.
  Urutan prioritas: tema < text_palette < colors. Uji cepat tanpa edit config: `--theme aurora --palette gold`.
- Gaya: `"style": "terminal"` atau `"code"`; `"user"`, `"host"`, `"cwd"`, `"header_cmd"`.
- Tampilan: `"line_numbers": true/false`, `"font_size"`, `"max_chars"`, `"handle": ""` untuk mematikan watermark.
- Durasi: otomatis (akhir lirik + 1,4 detik, fade-out 0,9 detik) atau `"duration": 24`.
- Audio: `"audio"` dan `"audio_offset"` (detik di dalam file audio tempat video mulai).

## Isi folder

- `scripts/render_video.py` renderer utama (timeline, kamera, pantulan, waveform, encode).
- `scripts/lyrics_to_code.py` LRC/teks biasa -> config.json.
- `scripts/theme_gallery.py` galeri preview semua tema / palet teks jadi satu gambar untuk dipilih user.
- `scripts/join_chunks.sh` gabung potongan + tempel audio. `scripts/make_demo_audio.sh` audio uji.
- `assets/example_config.json` contoh lengkap (lirik orisinal); `assets/themes/` sembilan preset tema.
- `references/visual-spec.md` hasil bedah video referensi (warna, geometri, gerak, urutan waktu).
  Baca kalau user minta tampilan lebih mirip/berbeda dari referensi atau mau mengubah parameter `L` di renderer.
- `references/config-schema.md` semua field config. `references/lyric-mapping.md` cara membagi bait
  dan memilih keyword. `references/troubleshooting.md` gejala -> penyebab -> perbaikan.
- `evals/` kasus uji (tidak ikut paket).
