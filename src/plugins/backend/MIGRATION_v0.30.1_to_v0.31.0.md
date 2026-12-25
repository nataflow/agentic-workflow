# Migrasi `backend` v0.30.1 → v0.31.0

Langkah 48: BRD dihapus dan PRD dipersempit. Sejak tiket (`analyst:intake`, `backend:ticket`) dan kontrak fullstack
(`fullstack:contract`) menjadi tempat aturan bisnis dan kontrak API disepakati, hop BRD hampir tidak pernah berjalan
dan PRD sering hanya menyalin kesepakatan yang sudah ada. Tidak ada dokumen yang wajib dimigrasi dengan tangan.

## Yang berubah

- **BRD dihapus.** Skill `backend:business-analysis`, agent `brd-reviewer`, hop `BRD`, chain `BRD_PRD_BRIEF`,
  `validate_doc.py --kind brd`, `doc_seal.py approve --doc BRD`, dan tipe dokumen nataflow `brd` tidak ada lagi.
  Chain yang sah tinggal `PRD_BRIEF` dan `BRIEF`.
- **Sumbu bisnis jadi gerbang henti.** `backend:analyst` Fase 1 menanyakan butir sumbu bisnis yang aktif dalam satu
  `AskUserQuestion` (paling banyak empat pertanyaan). Jawaban yang menetapkan aturan ditulis `task` di
  `## Description` sebagai `- Keputusan user: <aturan>`. Yang tidak terjawab menutup rantai dengan vonis
  `BUTUH_TIKET_ANALYST` sebelum `TASK.md` ditulis, dan gerbang mengarahkan user ke `/analyst:intake`. Aturan bisnis
  yang baru muncul saat PRD disusun menahan hop `PRD` dengan vonis yang sama; tidak ada lagi eskalasi ke chain
  ber-BRD.
- **PRD hanya untuk kontrak yang belum disepakati.** Butir 2 sumbu kontrak (delta kontrak) tidak aktif untuk
  endpoint, field, transisi status, validasi lintas-field, dan permission yang tertulis konkret di `## Perubahan`
  kartu `backend:ticket` — apa pun jenis `## Dampak Kontrak`-nya, bukan hanya `aditif` — atau di salinan
  `CONTRACT.md` tiket delegasi fullstack. `risk: BREAKING` dan permukaan tanpa bukti `file:line` tetap menuntut PRD.
  Delta `MAJOR` tanpa tiket tetap menerbitkan PRD: brief lahir `READY` tanpa approval, jadi PRD di situ
  satu-satunya persetujuan user atas kontraknya.
- **Kartu `backend:ticket` menulis delta kontrak konkret.** `## Perubahan` menyebut method dan path endpoint; nama,
  tipe, dan sifat wajib/opsional field; dari → ke, pemicu, dan syarat transisi status; aturan dan galat validasi
  lintas-field; peran per endpoint. Butir samar tidak dihitung kesepakatan.
- **PRD tidak merundingkan ulang sumber tersepakati.** `system-analysis` menerima `ticket_source`, menyalin delta
  sumber persis, dan `prd-reviewer` menagih kesamaannya (fokus 8, self-test `P11`). Frontmatter `source_brd`,
  entri `BR-DISANGGAH:`, dan cakupan `BR-{n}`/`EC-{n}` (P1, P2) dicabut; kolom `Dasar` kini merujuk
  `TAC-{n}`/`TBR-{n}` tiket sumber, baris sumber tersepakati, atau `keputusan teknis murni — <alasan>`.
- **`plan` jalur `LANGSUNG`.** Pemicu eskalasi 1–4 tidak aktif untuk delta yang tertulis konkret di kartu tiket
  cepat (sebelumnya hanya pemicu 1 pada dampak `aditif`).
- **Gerbang penutup `analyst` 11 predikat.** Predikat C, H, H2, dan J (semuanya menagih BRD) dicabut; huruf lain
  tidak digeser. Vonisnya `READY_FOR_IMPLEMENTATION (11/11)`.

## Yang hilang bersama BRD

Sapuan lima kategori kasus batas (`EC-{n}`) dan metrik bisnis (`BM-{n}`) tidak dipindahkan ke dokumen lain. Kasus
batas yang penting ditulis sebagai acceptance criteria di tiket.

## Langkah migrasi

Tidak ada. Taskdir lama tetap terbaca tanpa disunting:

- `chain: BRD_PRD_BRIEF` di `TASK.md` dibaca setiap skrip sebagai `PRD_BRIEF`; nilai itu tidak pernah ditulis lagi,
  dan akar baru yang memakainya ditolak `validate_doc.py --kind task --fresh`.
- Baris ledger `- [x] BRD — …`, berkas `BRD.md`, dan kunci `…:BRD` di `## Counters` diabaikan, bukan ditolak.
  Rantai lama yang BRD-nya sudah `APPROVED` dan PRD-nya belum berangkat dilanjutkan dari hop `PRD`.
- `BRD.md` `DRAFT` yang belum disetujui tidak lagi punya gerbang approval: aturannya dibawa ke `/analyst:intake`.
- PRD lama yang masih memuat `source_brd:` lolos validator apa adanya.
- `BRD.md` tidak lagi didorong ke nataflow. Dokumen `brd` yang sudah tercermin sebelumnya tidak dihapus, dan tetap
  diperbarui dari disk selama berkasnya masih ada di taskdir (aturan cermin lama, E7).
