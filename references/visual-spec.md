# Spesifikasi visual (hasil bedah video referensi)

Sumber: video 576x1024, 30 fps, 28 detik (24 detik edit + ~4 detik end card TikTok yang
ditambahkan aplikasi, tidak ditiru). Angka di bawah untuk lebar 576 px; renderer menskalakannya
otomatis (`s = lebar / 576`). Parameter ada di dict `L` dan `DEFAULT/EXTRA_THEME` dalam
`scripts/render_video.py`.

## Susunan layar (atas ke bawah)

1. Watermark handle kecil di tengah atas (12 px, abu keunguan, transparan ~65%).
2. Bidang kode miring: rata-rata kiri-kanan naik ~3,7 derajat, ditambah perspektif ringan
   (baris di atas ~11% lebih besar pada jarak 250 px dari baris aktif).
3. Baris aktif di y = 0,418 x tinggi, ditandai pita highlight setinggi ~128 px: isi cokelat-merah
   `#502732` (transparan ~80%), garis atas-bawah oranye tipis, memudar ke kiri.
4. Di bawah pita: pantulan cermin blur dari teks di atasnya. Sumbu cermin y = 0,494 x tinggi,
   makin jauh makin kabur dan pudar, hilang di ~0,34 x tinggi.
5. Partikel debu oranye/merah muda kecil melayang pelan ke atas dan berkedip.
6. Waveform 20 bar oranye (x 0,245-0,757 lebar, alas y = 0,919 tinggi), di bawahnya progress bar
   tipis 4 px: jalur `#55383d`, isi `#f37637`, kepala bulat putih.

Latar: gradasi vertikal indigo gelap `#170f34` (atas) -> `#180c2c` (tengah) -> `#321a2c` -> merah
bara `#33161b` (bawah), tepi kiri-kanan digelapkan jadi `#0e0723` (vinyet).

## Teks

- Font monospace tebal (setara DejaVu Sans Mono Bold), ukuran ~43 px (advance ~26 px per huruf).
- Jarak baris ~116 px. Indentasi hanya ~1 lebar huruf per tingkat.
- Warna: `async function` ungu `#b36ad9`; nama fungsi/keyword biru muda `#61c9fe`; string krem
  `#f1e3c4`; tanda baca `( ) ; , { }` lavender abu `#a39ec0`.
- Baris lama memudar (92% -> min 26%) makin jauh dari baris aktif.
- Nomor baris di gutter kiri (tidak ikut geser horizontal): baris aktif merah-oranye terang,
  lainnya ungu redup.
- Kursor: balok krem `#fdeea6`, ~15 px lebar x ~84 px tinggi (1,95x ukuran font), sudut membulat.
  Solid saat mengetik, berkedip ~1,9 Hz saat diam >0,4 detik.

## Struktur kode yang diketik

```
async function judul() {          <- sudah tampil di detik 0
    keyword(                      <- nama fungsi = satu kata Inggris dari isi bait
        "baris lirik 1",
        "baris lirik 2"
    );
    keyword2(
    ...
}
```

Tiap bait ~3 detik; nama fungsi diketik cepat (~0,5 detik), string lirik diketik sepanjang
frasa dinyanyikan, `);` ~0,2 detik. Kata kunci di video asli: break, hear, storm, thank, dark,
proud, with, deaf, ready (masing-masing merangkum isi bait).

## Gerak kamera

- **Intro:** zoom dari 62% ke 100% dalam ~1,2 detik (ease-out kubik) sambil fade-in.
- **Scroll vertikal:** baris yang sedang diketik selalu dihela ke posisi pita; gerakan halus
  (konstanta waktu ~0,17 detik). Kursor pindah ke baris berikut ~0,25 detik sebelum mengetik.
- **Geser horizontal:** kalau kursor melewati 78% lebar, kamera ikut ke kanan (konstanta ~0,28 detik)
  lalu kembali saat baris baru dimulai. Itu sebabnya teks panjang tampak terpotong di kiri.
- **Goyang kamera:** roll +-0,35 derajat (periode 7 dtk), zoom +-0,6% (periode 9 dtk), geser +-3 px.
- **Outro:** semua elemen fade ke hitam selama 0,9 detik.

## Mode terminal (tambahan, bukan dari video asli)

Pakai bidang kode dan kamera yang sama, tetapi: font 34 px, indentasi nol, tanpa nomor baris,
title bar tetap (tidak ikut miring) setinggi 5,8% layar dengan tiga titik merah/kuning/hijau dan
judul `user@host: cwd`, prompt berwarna (`user@host` hijau `#7ee787`, path biru `#79b8ff`,
sigil `#`/`$` abu), baris lanjutan diawali `> ` dan diakhiri ` \`. Handle watermark turun ke
bawah title bar.

## Yang sengaja tidak ditiru

Logo TikTok, kotak `@akun` di sudut kanan bawah, dan end card 4 detik terakhir. Itu overlay
platform, bukan bagian edit.
