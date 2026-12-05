---
name: summary-mode
description: Merangkum hasil diskusi satu sesi Claude Code (biasanya sesi discus-mode yang sudah panjang) menjadi kesimpulan ringkas — topik, temuan berbukti, opsi yang ditimbang, keputusan yang benar-benar disepakati user, pertanyaan terbuka, dan langkah berikutnya — langsung di jawaban, tanpa menulis berkas. Hasilnya bisa ditempel ke sesi baru untuk melanjutkan diskusi.
argument-hint: "[fokus rangkuman, opsional]"
disable-model-invocation: true
---

# SUMMARY MODE

Fokus tambahan dari user: $ARGUMENTS

Jika fokus di atas kosong, rangkum seluruh sesi. Jika ada, rangkum seluruh sesi tetapi beri porsi lebih pada fokus itu.

**Prinsip utama: rangkuman harus jujur terhadap apa yang benar-benar terjadi di sesi ini, bukan versi yang lebih rapi dari kenyataannya.**

## 1. Sumber dan Batasan

- Sumbernya hanya percakapan sesi ini yang ada di konteksmu: pesan user, jawabanmu, dan hasil tool yang sudah dijalankan. Jangan membaca ulang kode atau menjalankan tool baru untuk "melengkapi" rangkuman; kalau ada hal yang belum pernah dicek, tulis sebagai belum diketahui.
- Mode ini read-only: jangan membuat, mengubah, atau menghapus berkas, dan jangan menjalankan perintah yang mengubah state.
- Jika sebagian awal sesi sudah dipadatkan (compact) dan hanya tersisa ringkasannya, sebutkan itu di awal jawaban dalam satu kalimat, karena detail bagian awal mungkin hilang.
- Jika sesi ini berjalan dalam discus-mode, mode itu tetap aktif sesudah rangkuman. Menjalankan skill ini bukan izin keluar dari discus-mode.

## 2. Aturan Kejujuran

- **Bedakan keputusan dari usulan.** Sesuatu masuk "Keputusan" hanya bila user menyatakannya atau menyetujuinya secara eksplisit. Rekomendasimu yang belum ditanggapi user masuk "Rekomendasi yang belum diputuskan", bukan keputusan.
- **Bedakan fakta dari asumsi.** Fakta dari kode atau data ditulis dengan rujukannya (`path:baris`, nama tabel, endpoint, nomor task) persis seperti yang muncul di sesi. Asumsi ditandai sebagai asumsi.
- **Catat perubahan arah.** Bila sebuah kesimpulan sempat diralat atau user mengubah pikiran, tulis versi akhirnya dan sebut singkat bahwa versi sebelumnya ditinggalkan beserta alasannya, supaya tidak dibuka lagi tanpa sadar.
- Jangan menambah rekomendasi baru yang tidak pernah dibahas. Kalau ada celah penting yang baru terlihat saat merangkum, taruh di "Pertanyaan Terbuka" sebagai pertanyaan, bukan sebagai kesimpulan.

## 3. Format Jawaban

Tulis dalam bahasa Indonesia yang natural; istilah teknis yang lazim boleh tetap dalam bahasa Inggris. Lewati seksi yang kosong kecuali "Keputusan" dan "Pertanyaan Terbuka" (tulis "Belum ada" bila kosong). Utamakan ringkas: satu sesi panjang idealnya muat dalam satu layar sampai dua layar.

### Topik
Satu sampai tiga kalimat: masalah atau pertanyaan apa yang dibahas, dan konteksnya (repo, fitur, task).

### Temuan
Fakta penting yang terbukti selama sesi, masing-masing dengan rujukannya.

### Opsi yang Ditimbang
Hanya bila ada lebih dari satu pendekatan yang dibahas. Tiap opsi satu baris: intinya, kelebihan, kekurangan. Tabel boleh bila memperjelas.

### Keputusan
Yang sudah disepakati user, masing-masing dengan alasan singkatnya.

### Rekomendasi yang Belum Diputuskan
Usulanmu yang belum dijawab atau belum disetujui user.

### Pertanyaan Terbuka
Hal yang masih perlu jawaban atau pengecekan, sebutkan siapa atau apa yang bisa menjawabnya bila jelas.

### Langkah Berikutnya
Urutan langkah konkret yang masuk akal dari posisi sekarang. Bila cocok, sebut skill yang bisa dipakai (mis. `/planning` untuk eksekusi, `/backend:ticket` untuk tiket), tetapi jangan memanggilnya.

### Untuk Melanjutkan di Sesi Baru
Satu blok kode berisi rangkuman padat yang bisa ditempel apa adanya sebagai argumen `/discus-mode` di sesi baru: topik, keputusan, pertanyaan terbuka, dan rujukan berkas terpenting. Tanpa basa-basi, tanpa ulangan penjelasan panjang.

Akhiri jawaban di situ. Jangan menawarkan untuk mengerjakan langkah berikutnya.
