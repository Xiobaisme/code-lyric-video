# Dari lirik ke bait + keyword

## Membagi bait

- Satu bait = 1-3 baris lirik yang satu napas. Video referensi: 2 baris per bait, ~3 detik.
- Dari LRC: baris kosong = batas bait. Tanpa baris kosong, `lyrics_to_code.py` memotong tiap
  `--lines-per-stanza` baris (default 2) atau saat ada jeda > `--gap` detik (default 3,5).
- Dari teks biasa: pisahkan bait dengan satu baris kosong. Waktu dibagi menurut jumlah huruf
  di rentang `--start` sampai `--end`, dengan jeda 1,3 detik antarbait.
- Jeda antarbait minimal ~1,3 detik: cukup untuk `);` (0,3) + keyword (0,5) + napas.

## Memilih keyword

Keyword adalah nama fungsi/perintah yang membungkus bait. Tujuannya terasa seperti programmer
menamai potongan kode dari maknanya, jadi:

1. Satu kata Inggris huruf kecil, 3-8 huruf, identifier valid (`rain`, bukan `rain drop`).
2. Ambil kata yang paling hidup di bait itu: benda (`lamp`, `train`), kata kerja (`walk`, `break`),
   atau suasana (`dark`, `proud`). Terjemahkan dari maknanya, bukan kata per kata.
3. Variasikan: jangan dua bait berturut-turut dengan keyword mirip; campur kata kerja dan benda.
4. Hindari keyword yang membuat bait salah arti (bait sedih jangan `party`). Kalau ragu, pakai
   kata netral dari adegan di bait itu.
5. Nama kembar boleh dipakai ulang kalau liriknya memang berulang (refrain).

Contoh dengan lirik orisinal:

| bait | keyword |
|---|---|
| Hujan turun pelan di jendela / seperti ketukan yang kau tinggalkan | `rain` |
| Kususuri jalan yang basah / tanpa tahu ke mana arah | `walk` |
| Satu lampu di ujung gang / masih menyala untukku pulang | `lamp` |
| Biar malam tak lagi sepi / kau tinggal di setiap bait ini | `stay` |

## Judul (`title`)

Satu kata dari judul lagu, huruf kecil, tanpa spasi: "Malam Tanpa Nama" -> `malam`. Muncul sebagai
`./malam.sh` (terminal) atau `async function malam() {` (code).

## Hak cipta

Lirik harus dari user. Jangan menulis atau mencari lirik lagu berhak cipta untuk mengisi config;
minta user menempelkannya. Contoh dan tes memakai lirik orisinal.
