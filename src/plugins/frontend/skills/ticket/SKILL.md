---
name: ticket
description: Gunakan ketika user meminta tiket teknis frontend untuk dicatat lalu dikerjakan nanti atau oleh orang lain ("buatkan tiket …", "tiketkan …", /frontend:ticket) dan permintaannya kecil serta sudah jelas, mis. ubah teks atau label, tampilkan field yang sudah ada di response, tambah validasi form, tambah filter atau kolom di tabel yang sudah ada - kartu pendek berbukti path:baris (kondisi sekarang, perubahan, AC, kebutuhan API) disetujui sekali, disimpan lokal tanpa commit, dan dicerminkan ke nataflow, sebelum dikerjakan lewat frontend:lead dengan ticket_source; bukan untuk mengerjakan langsung, diagnosis bug, desain layar atau alur baru, atau permintaan bisnis yang butuh elisitasi (analyst:intake)
argument-hint: "<permintaan teknis singkat>"
---

## THE IRON LAW

- Tiket mencatat **apa yang berubah dan buktinya di kode sekarang**, bukan cara mengerjakannya: tanpa langkah
  implementasi, tanpa lane atau sections (wewenang Phase 3–4 `frontend:lead`), tanpa estimasi.
- Tiap fakta di `## Kondisi Sekarang` membawa bukti `path:baris` yang benar-benar dibaca di giliran ini.
- Dilarang mengedit kode, membuat branch, menjalankan build/test, atau menjalankan `git commit` — tiket tidak pernah
  di-commit. Dilarang men-dispatch subagent.
- Status `READY` hanya lewat `ticket.py approve` sesudah jawaban eksplisit user; dilarang menyunting tiket READY.

## Precondition [REQUIRED]

1. Jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/ticket/scripts/check_preconditions.py`.
2. `PASS` (5/5) → Fase 1. `FAIL` → berhenti dan jalankan tindakan butir yang gagal: bukan repo git → jalankan dari
   dalam repo frontend; profil → `frontend:profile` lalu ulangi; tiket ter-track → tanyakan user sebelum
   `git rm -r --cached`, jangan jalankan sendiri.

## Parameter [REQUIRED]

- `request` — string — wajib — permintaan user apa adanya, disalin utuh ke `--request`.
- `kontrak`, `induk_ac` — string — opsional, berpasangan — **mode delegasi** dari `fullstack:delegate` (Langkah 44):
  path absolut `CONTRACT.md` fullstack `APPROVED` dan nomor AC kontrak yang dipikul tiket ini (`1,3`). Keduanya
  diteruskan apa adanya ke `ticket.py new --kontrak … --induk-ac …`; dilarang diisi tanpa keluaran `delegate.py`.

## Workflow

Tiap `ticket.py <sub>` di bawah berarti `python3 ${CLAUDE_PLUGIN_ROOT}/skills/ticket/scripts/ticket.py <sub>`.

### Fase 1 — Pahami & Cek Kembar

1. Rumuskan satu kalimat perubahan, slug kebab-case (≤ 48 karakter), dan judul H1 spesifik (sebut layar, rute, atau
   komponen yang berubah).
2. Jalankan `ticket.py state`. Tiket terbuka ber-slug atau ber-judul serupa → tanyakan user: lanjutkan tiket itu
   (`reopen` bila READY) atau buat baru.

### Fase 2 — Telusur Ringan

1. Baca `.claude/profile/frontenddev/surface-map.md` dan `structure.md` untuk menemukan letak permukaan. Monorepo
   dengan fitur sama di lebih dari satu app → app sasaran menjadi pertanyaan Fase 4.
2. Buktikan dari kode dengan jatah **3 kali baca berkas kode** (pencarian nama simbol tidak dihitung): layar atau
   komponen, unit logika (hook, store, load function), dan service atau DTO yang disentuh. Catat `path:baris` tiap
   fakta.

### Fase 3 — Penjaga Ukuran

Hentikan tiket cepat dan arahkan ke jalur lain bila salah satu benar:

- letak permukaan belum terbukti dalam jatah Fase 2 → `frontend:lead`;
- butuh layar, rute, alur, atau layout baru yang harus dirancang dulu → `frontend:lead`;
- permintaan memuat lebih dari satu perubahan yang tidak saling bergantung → pecah jadi beberapa tiket (tanyakan
  user) atau `frontend:lead`;
- butuh keputusan bisnis yang tidak terjawab dengan satu pertanyaan → `analyst:intake`;
- gejala bug yang penyebabnya belum diketahui → `frontend:lead`;
- butuh lebih dari 5 AC.

**Mode delegasi.** Tiket bersalinan kontrak fullstack memikul satu sisi kontrak BE+FE yang sudah direview dan
disetujui di root, jadi batas AC naik menjadi 10 dan butir "lebih dari satu perubahan" tidak berlaku selama semuanya
memikul `induk_ac` yang sama. Larangan layar, rute, atau layout baru juga tidak berlaku: rancangannya dikerjakan
`frontend:lead` dari tiket ini, di atas endpoint kontrak. Butir lain tetap berlaku. Endpoint, field, galat, dan aturan
ditulis persis salinan kontrak; yang tidak ada di kontrak tidak ditambah di tiket — kembalikan ke
`fullstack:contract`.

### Fase 4 — Satu Pertanyaan

Ambiguitas yang mengubah isi kartu (mis. app sasaran, perilaku saat datanya kosong, atau apakah backend sudah
mengirim field yang belum ada di DTO) → paling banyak **satu** `AskUserQuestion`, opsi berasal dari temuan kode.
Selain itu jangan bertanya.

### Fase 5 — Tulis Kartu

1. `ticket.py new --slug <slug> --title "<judul>" --request -` dengan permintaan asli user lewat stdin; mode delegasi
   menambah `--kontrak <path> --induk-ac <n,…>`, dan `new` menyalin kontrak ke `CONTRACT.md` di ticketdir.
2. Isi seksi `TICKET.md` di path keluaran `new`, ganti seluruh placeholder `<isi: …>`:
   - `## Ringkasan` — 1–3 kalimat, paling banyak 300 karakter: apa yang berubah, apa yang tetap, dan
     dampaknya (layar lain dan kebutuhan API).
     Seksi ini menjadi `summary` task nataflow, yang dibaca bersama judul untuk memilih task tanpa membuka kartunya.
     Jangan mengulang judul, memakai daftar, atau menulis `path:baris`. Contoh:
     "Tombol Bayar hanya tampil untuk order Xendit berstatus New. Batalkan dan salin link
     pembayaran tetap. Tidak butuh perubahan API."
   - `## Kondisi Sekarang` — butir fakta berbukti `` `path:baris` `` atau `` `path:awal-akhir` `` relatif root repo.
   - `## Perubahan` — keadaan target per butir, menyebut simbol dan berkas sasaran.
   - `## Acceptance Criteria` — `- **AC-{n}**: …` berurutan dari 1, paling banyak 5 (10 di mode delegasi),
     masing-masing bisa diverifikasi dari luar (teks atau state di layar, rute, request yang terkirim).
   - `## Kebutuhan API` — baris pertama diawali salah satu jenis, lalu endpoint dan field-nya:
     - `tidak ada` — perubahan tidak menyentuh data dari server;
     - `tersedia` — endpoint dan field yang dibutuhkan sudah ada; sebut buktinya, yaitu `path:baris` DTO/service atau
       pernyataan user;
     - `menunggu backend` — endpoint atau field belum ada, atau keberadaannya tidak terbukti. Sebut apa yang ditunggu;
       tiket backend-nya tidak dibuat di sini.
3. `ticket.py check --ticketdir <ticketdir>` sampai `CHECK PASS`.

### Fase 6 — Persetujuan [REQUIRED]

1. Tampilkan kartu (H1 sampai akhir `## Kebutuhan API`) apa adanya.
2. `AskUserQuestion`: **Setujui (Recommended)** · **Revisi** · **Batal**.
   - Setujui → `ticket.py approve --ticketdir <ticketdir>`.
   - Revisi → sunting sesuai jawaban, `check` ulang, kembali ke butir 1.
   - Batal → `ticket.py cancel --ticketdir <ticketdir>`, tutup tanpa sinkron.

### Fase 7 — Cermin nataflow

Sesudah `approve` (atau `cancel` atas tiket yang pernah READY): `ticket.py sync --ticketdir <ticketdir> --push`.
`PILIH_WORKSPACE` → tanyakan alias ke user, jalankan ulang dengan `--workspace <alias>`. `dilewati` (tanpa
`.claude/nataflow.json`) bukan kegagalan. Isi tiket tidak dibaca ulang ke konteks.

## Guardrails

- Salinan `CONTRACT.md` di ticketdir tidak pernah disunting: salinan yang segelnya beda membuat tiket `DRIFT` dan
  ditolak `ticket_source`. Kontrak hanya berubah lewat `fullstack:contract` di root, lalu tiket dibuat ulang.
- Kartu memakai istilah kode apa adanya (nama komponen, rute, hook, field) dalam backtick; tanpa prosa pengantar.
- Dilarang menulis `tersedia` dari dugaan: field yang tidak ada di DTO dan tidak dipastikan user adalah
  `menunggu backend`.
- `## Permintaan` tulisan `new`; jangan diubah.
- Tiket READY yang perlu diubah → `ticket.py reopen --ticketdir <ticketdir>`, sunting, `check`, lalu Fase 6.
- Taskdir yang sudah memakai tiket akan gagal prasyarat `task` check 8 setelah tiket dibuka ulang, sampai tiket
  disetujui lagi; sebutkan ini ke user sebelum `reopen`.

## Output [REQUIRED]

Tutup dengan tepat satu baris, lalu satu baris serah terima:

```
### TICKET — READY · <ticketdir>/TICKET.md · segel <segel> · nataflow <segmen sync>
Kerjakan nanti: /frontend:lead dengan ticket_source <ticketdir>/TICKET.md
```

Selain READY: `### TICKET — <DIBATALKAN | DIALIHKAN ke <skill>: <alasan satu kalimat>>`.

## Failure path

- `new` FAIL slug kembar → kembali ke Fase 1 butir 2.
- `check` FAIL bukti `path:baris` tidak ada atau melewati panjang berkas → baca ulang berkasnya (masih dalam jatah
  Fase 2) dan betulkan barisnya; jangan menebak nomor baris. Nama berkas lepas di-resolve ke satu-satunya berkas
  terlacak bernama itu; FAIL "ambigu" (lazim untuk `+page.svelte`, `page.tsx`, `index.tsx`) → tulis path penuhnya.
- `sync` GAGAL → tiket tetap READY di disk; laporkan segmennya dan sarankan `sync --push` ulang sesudah config atau
  MCP key dibenahi.
