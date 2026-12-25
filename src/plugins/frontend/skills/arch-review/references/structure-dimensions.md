# Enam Dimensi Audit Struktur

Katalog penilaian `frontend:arch-review`. Tiap dimensi menyebut kandidat yang diukur `measure_structure.py`, yang membuatnya menjadi temuan, dan yang sering salah dituduh. Standar skala dan penamaannya sendiri berumah di `../../contract/references/layer-patterns.md` bagian 4 dan 5; dimensi per baris kode milik `frontend:review`.

---

## 1. Batas Modul (`modules`)

**Kandidat**: `Fitur saling impor`, `Siklus fitur`, `Siklus berkas`, `Impor antar fitur`, `Shared mengimpor lapisan atas`, `Fitur atau pages mengimpor lapisan atas`.

**Temuan bila:**
- Dua fitur saling impor kode `runtime`: mengubah salah satunya menuntut pengujian keduanya.
- `shared/` mengimpor fitur: seluruh pemakai `shared` ikut bergantung pada fitur itu.
- Fitur mengimpor `pages/` atau rute.
- Siklus berkas `runtime`: urutan inisialisasi modul tidak terjamin.
- `medium` ke atas: fitur mengimpor kode `runtime` fitur lain satu arah, dan penggabungannya dapat dipindah ke `pages/`. Kumpulkan per pola, bukan per impor.

**Bukan temuan:**
- Impor `type` dan `keys` (query key untuk invalidasi).
- Sesi, izin, dan user yang sedang login. Itu fondasi yang wajar dipakai semua fitur; paling banyak satu saran P3 agar letaknya di `shared/`.
- Rute, router, dan berkas akar (`App.tsx`, `+layout.svelte`) yang mengimpor fitur.
- Komponen `layout/` yang membaca sesi.

**Arah perbaikan**: nama yang diimpor biasanya menunjukkan rumah aslinya. Fungsi teks atau tanggal → `shared/utils`; pembuat URL → `shared/routes`; komponen domain → fitur pemiliknya, digabung di `pages/`.

## 2. Struktur & Skala (`structure`)

**Kandidat**: `Skala usulan`, `Lapisan penggabung`, `alat penjaga batas`, `Fitur tersebar`.

**Temuan bila:**
- Struktur nyata tidak memenuhi yang ditagih skala terpilih (`layer-patterns.md` bagian 4), **dan** akibatnya terlihat di dimensi 1 atau 4. `pages/` yang tidak ada tanpa satu pun layar penggabung bukan temuan.
- Satu fitur tersebar di beberapa folder tanpa ketetapan profil.
- Struktur melampaui skalanya: `packages/` untuk satu aplikasi, atau lapisan yang tiap foldernya hanya berisi satu berkas penerus.
- `medium` ke atas tanpa alat penjaga batas: P3, sebagai saran bersama perbaikan dimensi 1. `tidak terdeteksi` berarti tidak ada di `package.json` maupun konfigurasi lint repo; buka konfigurasi itu dulu, karena aturan dari paket konfigurasi bersama tidak terbaca skrip.

**Bukan temuan**: letak yang ditetapkan `structure.md` (mis. komponen fitur di `src/lib/components/<fitur>/`). Bila letak itu berbiaya nyata, tulis P3 `saran atas keputusan profil`.

## 3. Penamaan (`naming`)

**Kandidat**: `Nama berkas menyimpang`, `Nama berbahasa Indonesia`.

**Temuan bila:**
- Satu konsep bernama ganda (`KONSEP GANDA`: `order` dan `pesanan`) → P2, karena pencarian kode tidak lengkap. Pastikan keduanya memang konsep yang sama: `kategori` di judul halaman dan `category` di library lain bisa jadi kebetulan.
- Nama berkas, folder, atau simbol berbahasa Indonesia → P3. Satu kata = satu temuan beserta jumlah tempatnya.
- Berkas menyimpang dari pola mayoritas lapisannya **dan** isinya memang lapisan itu. Berkas yang isinya bukan lapisan itu (mis. helper di `controllers/`) adalah salah letak, bukan salah nama.
- Nama yang menyesatkan: isi berkas berbeda dari perannya.

**Bukan temuan**: teks UI, judul test, komentar, field DTO, istilah lokal tanpa padanan (`npwp`, `kelurahan`), dan slug konten yang dibaca pengguna. Skrip hanya mengenal kosakata terbatas: nol kandidat berarti "tidak ditemukan", bukan bukti seluruh nama berbahasa Inggris.

## 4. Tanggung Jawab (`responsibility`)

**Kandidat**: `Berkas besar atau penggabung`.

Hanya dua prinsip SOLID yang dinilai. OCP, LSP, dan ISP jarang menghasilkan temuan berguna di frontend berbasis fungsi.

- **SRP** — sebutkan alasan berubahnya. Temuan bila satu berkas punya ≥3 alasan berubah yang tidak terkait (mis. navigasi tab, filter task, dan form workspace), sehingga perubahan satu layar mengancam layar lain. Berkas test yang terpecah banyak untuk satu sumber adalah petunjuk kuat.
- **DIP** — temuan bila lapisan atas terikat pada detail: komponen memanggil HTTP client, view-model membaca storage browser, atau controller mengenal bentuk galat library HTTP.

**Bukan temuan**: berkas panjang yang seragam (tabel konstanta, kumpulan fungsi murni satu entitas), dan controller layar penggabung yang hanya merangkai controller fitur.

**Arah perbaikan**: pecah menurut alasan berubah, bukan menurut jumlah baris.

## 5. Kesederhanaan (`simplicity`)

**Kandidat**: `Controller tanpa logika`, `Fungsi bernama sama di ≥ 3 berkas`, `Blok kode berulang di ≥ 3 berkas`, `Pasangan berkas dengan ≥ 25 baris identik`, `Ekspresi keputusan berulang di ≥ 3 berkas`, `Berkas tanpa pengimpor`.

- **KISS** — temuan bila lapisan atau abstraksi hanya meneruskan nilai dan tidak ada konsumen yang membutuhkannya. Controller penerus yang diwajibkan profil bukan temuan.
- **DRY** — temuan bila **aturan** yang sama (rumus, ambang, pemetaan status, format uang) hidup di ≥3 tempat sehingga dapat berbeda diam-diam. Uji dengan satu pertanyaan: bila aturan ini berubah, apakah semua salinan wajib ikut berubah? Tidak → bukan duplikasi.

- **Kode mati** — temuan P3 bila berkas tidak diimpor berkas non-test mana pun dan tidak dimuat dengan cara lain. Sebelum menuduh, cari nama berkasnya sebagai teks (konfigurasi build, `exports`/`bin` di `package.json`, HTML, impor dinamis berpola). Sisa template (komponen bawaan generator yang tidak dipakai) dikumpulkan menjadi satu temuan. `hanya diimpor test` berarti kode yang hidup hanya untuk test-nya. Judul bercatatan `impor tak terselesaikan tinggi` → daftar ini tidak dapat dipercaya sebelum aliasnya terbaca.

**Bukan temuan**: kerangka halaman, dialog, atau daftar yang mirip bentuknya tetapi akan berkembang sendiri-sendiri; ditulis P3 hanya bila komponen bersama yang cocok sudah ada di repo. Barrel `index.ts` yang ditetapkan profil sebagai API publik bukan kode mati walau belum punya pengimpor.

**Membaca kandidat duplikasi:**
- *Pasangan berkas*: cari salinan ketiga yang sudah berbeda (berkas berperan sama di fitur lain). Perbedaannya sering perbaikan yang tidak ikut disalin, dan itulah temuannya. Dua salinan tanpa yang ketiga tidak memenuhi ambang DRY, kecuali perbedaannya sudah menjadi cacat.
- *Ekspresi keputusan*: hitung juga varian yang mirip tetapi tidak sama; varian yang berbeda hasil untuk masukan yang sama adalah bukti terkuat.

**Sapuan di luar skrip** — satu pencarian per aturan, dibatasi `source_root` tanpa test. Yang dicari adalah tempat aturan itu diputuskan, bukan dipanggil:

| Aturan | Petunjuk pencarian |
|---|---|
| galat → pesan pengguna | `instanceof Error`, `.message`, konstanta pesan cadangan |
| paginasi, urutan, dan filter daftar | `page`, `size`, batas halaman, reset ke halaman 1 |
| format uang, bilangan, dan tanggal | `Intl.`, `toLocale`, `toFixed`, library tanggal |
| pemetaan status → label atau warna | nama status domain di dalam objek pemetaan atau ternary |
| ambang dan batas | konstanta `MAX_`, `MIN_`, `DEFAULT_`, dan angka yang sama di beberapa berkas |
| izin dan peran | nama peran atau izin di dalam syarat |

KISS dan DRY dapat bertentangan. Bila menggabungkan menuntut parameter `mode` atau cabang per pemanggil, duplikasi lebih murah.

## 6. Konsistensi Antar Fitur (`consistency`)

**Kandidat**: `Lapisan serupa antar fitur`, `Anggota yang menyimpang dari pola mayoritas`, `Lapisan mayoritas yang absen`.

Skrip mengganti nama fitur dengan `ENTITY`, lalu mengelompokkan berkas selayer (folder dan suffix peran sama) dari fitur berbeda yang ≥ 60% barisnya sama. Yang dinilai: fitur yang mengerjakan hal yang sama, apakah mengerjakannya dengan cara yang sama. Dimensi 5 bertanya "apakah aturan ini disalin"; dimensi ini bertanya "apakah salinannya masih berperilaku sama".

**Temuan bila:**
- Anggota kelompok tidak memuat perilaku yang dimiliki mayoritas (penanganan galat, halaman di luar rentang, reset filter, status memuat) dan tidak ada alasan domain: layar yang serupa berperilaku berbeda → P2. Buka berkas penyimpang dan satu anggota mayoritas (`seen_at`) berdampingan; temuan menyebut **perilakunya**, bukan barisnya, dan satu perilaku yang hilang di beberapa fitur adalah satu temuan.
- Fitur berperan sama tetapi tidak masuk kelompok mana pun: lapisannya ditulis dengan cara sendiri. Temuan bila caranya menyalahi pola yang dicatat profil; selain itu P3.
- Lapisan mayoritas absen di sebuah fitur dan pekerjaannya pindah ke lapisan lain (mis. tanpa `view-model/`, pemetaan ditulis di komponen) → P2 bila melanggar adopsi layer profil, selain itu P3.
- Kelompok `NYARIS SALINAN` (≥ 80%) yang bagian samanya adalah aturan → dinilai sebagai DRY di dimensi 5 dan dilaporkan sekali, di sana.

**Bukan temuan:**
- Pengecualian yang dicatat profil (fitur bukan acuan, fitur tanpa lapisan tertentu).
- Perbedaan dari domain: fitur tanpa paginasi tidak membutuhkan pengelola halaman.
- Baris yang berbeda hanya karena nama: entitas yang namanya berbeda dari nama folder fiturnya tidak ternormalkan skrip.
- Anggota di ujung rantai kemiripan yang ternyata berperan lain (detail di kelompok daftar). Pastikan perannya sama sebelum menilai.
- Kelompok yang seragam: kemiripan tinggi tanpa penyimpang adalah tanda konvensi dipatuhi.

**Arah perbaikan**: samakan perilakunya lebih dulu, satu perbaikan kecil per fitur. Ekstraksi ke kode bersama adalah keputusan terpisah yang tunduk pada peringatan KISS/DRY dimensi 5.

---

## 7. Severity

| Level | Kriteria | Tindak lanjut |
|---|---|---|
| **P1** | melanggar `invariants.md` profil | wajib diperbaiki |
| **P2** | fitur saling impor `runtime`, siklus berkas, `shared` mengimpor fitur, SRP/DIP berbiaya nyata, aturan terduplikasi ≥3 tempat, konsep bernama ganda, perilaku berbeda antar fitur selayer tanpa alasan domain | ajukan lewat `frontend:lead` |
| **P3** | nama berbahasa Indonesia, pola nama menyimpang, saran atas keputusan profil, alat penjaga batas belum ada, lapisan penerus, berkas tanpa pengimpor, lapisan ditulis dengan cara sendiri | opsional |
