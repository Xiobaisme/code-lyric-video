# Skema config.json

Semua field opsional kecuali `stanzas`. Contoh utuh: `assets/example_config.json`.

## Level atas

| field | default | arti |
|---|---|---|
| `style` | `"terminal"` | `"terminal"` atau `"code"` |
| `title` | `"lyrics"` | nama skrip/fungsi di baris pertama (identifier valid) |
| `user`, `host`, `cwd` | `root`, `xiobaii`, `~` | isi prompt dan title bar (mode terminal) |
| `header` | `true` | tampilkan baris pertama (`./judul.sh` atau `async function judul() {`) |
| `header_cmd` | `./<title>.sh` | perintah di baris pertama (terminal) |
| `header_decl`, `header_suffix` | `async function`, `() {` | pembuka fungsi (code) |
| `close_brace` | `true` | ketik `}` di akhir (code) |
| `handle` | `""` | watermark teks, kosong = mati |
| `theme` | `"ember"` | nama preset (`ember`, `aurora`, `sunset`, `sakura`, `ocean`, `neon`, `matrix`, `ink`, `noir`), path JSON, atau objek warna |
| `text_palette` | `"theme"` | warna teks: `theme`, `cream`, `white`, `gold`, `mint`, `pink`, `ice`, `red`, `lime` |
| `colors` | `{}` | objek hex yang menimpa tema + palet (mis. `{"string": "#ffd700"}`) |
| `audio` | `null` | path audio (relatif terhadap config atau absolut) |
| `audio_offset` | `0.0` | detik di dalam audio tempat video mulai |
| `duration` | otomatis | detik total video. Otomatis = akhir ketikan terakhir + 1,4 dtk |
| `line_numbers` | `true` di code, `false` di terminal | nomor baris di gutter |
| `font_size` | 34 terminal / 43 code | ukuran font (px pada lebar 576) |
| `max_chars` | 30 terminal / 28 code | batas huruf per argumen; lebih panjang dipecah seimbang |
| `stanzas` | wajib | daftar bait, lihat bawah |

## stanzas[i]

| field | arti |
|---|---|
| `keyword` | satu kata (identifier) mewakili isi bait. Placeholder `TODO*` ditolak |
| `start` | (opsional) detik mulai mengetik keyword. Default: sedikit sebelum baris pertama |
| `lines` | daftar baris lirik |

## stanzas[i].lines[j]

| field | arti |
|---|---|
| `text` | teks lirik (tanda kutip dan backslash di-escape otomatis) |
| `start` | detik mulai diketik |
| `end` | detik selesai diketik. Default: 0,3 detik sebelum baris berikut, atau `start + max(1,2; 0,09 x huruf)` |

Ketikan dibuat sinkron: huruf pertama muncul di `start`, huruf terakhir menjelang `end`; spasi dan
tanda baca diberi jeda sedikit lebih panjang supaya terasa seperti mengetik sungguhan.

## Tema (objek warna)

Hex `#rrggbb`. Kunci: `bg_stops` (daftar `[posisi 0-1, warna]`), `edge`, `band_fill`, `band_border`,
`decl`, `name`, `keyword`, `string`, `punct`, `cursor`, `lineno_dim`, `lineno_active`, `wave`,
`wave_hot`, `progress`, `track`, `particles` (daftar 1-3 warna), `watermark`, dan khusus terminal
`prompt_user`, `prompt_path`, `titlebar`, `titlebar_text`. Kunci yang tidak ditulis diambil dari `ember`.

## Opsi CLI render_video.py

`-o` keluaran, `--audio`, `--width` (default 576, tinggi otomatis 9:16), `--fps` (30), `--ssaa 1|2`
(kehalusan teks), `--preview T` (satu frame PNG), `--timeline`, `--max-seconds N` (potong total
durasi untuk tes), `--from A --to B` (render potongan video saja), `--allow-placeholders`, `--theme NAMA`, `--palette NAMA` (menimpa config), `--list-themes`.
