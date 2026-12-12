# Troubleshooting

| gejala | penyebab | perbaikan |
|---|---|---|
| `keyword masih placeholder ('TODO_1')` | keyword belum diganti | isi `keyword` tiap bait, atau `--keywords a,b,c` di `lyrics_to_code.py` |
| PERINGATAN `bertabrakan dengan ketikan sebelumnya` | `start` baris lebih awal dari selesai ketikan sebelumnya | majukan `end` baris sebelumnya atau beri jeda lebih lama antarbait; renderer sudah menggesernya |
| Teks terpotong di kanan/kiri | baris panjang, kamera menggeser | kecilkan `max_chars` (mis. 22) atau `font_size` |
| Ketikan terlalu cepat/lambat dibanding vokal | rentang `start`-`end` tidak pas | sesuaikan waktu di config; cek dengan `--timeline` |
| Font kecil/jelek (bukan monospace tebal) | DejaVu Sans Mono tidak ada | pasang `fonts-dejavu-core` atau tambah path font di `FONT_BOLD/FONT_REG` |
| Render lewat 300 detik | video > ~40 detik | render per potongan `--from/--to` lalu `join_chunks.sh`; atau `--fps 24 --ssaa 1` |
| `ffmpeg: Unknown encoder libx264` | ffmpeg tanpa x264 | ganti `-c:v libx264` di akhir `render_video.py` dengan `mpeg4` atau pasang ffmpeg penuh |
| Waveform datar | audio kosong/terlalu pelan atau path salah | cek PERINGATAN soal audio; coba `--audio` eksplisit |
| Tidak ada suara di mp4 | `audio` tidak ketemu atau render per potongan | pakai `join_chunks.sh` dengan path audio |
| Video terlalu pendek/panjang | `duration` otomatis | set `"duration"` manual |
| Frame preview tampak berbeda dari video | preview tidak menyertakan audio-reaktif penuh | wajar; bar waveform di preview mengikuti audio hanya bila `--audio` diberikan |
