---
name: contract
description: Gunakan ketika sesi berjalan di root multi-repo dan satu tiket READY (tiket analyst di analyst/tickets/ atau tiket fullstack di .fullstack/tickets/) menuntut perubahan di repo backend dan repo frontend sekaligus, sehingga keduanya butuh satu kesepakatan API sebelum dikerjakan terpisah, atau kontrak fullstack yang sudah ada perlu dilanjutkan, diubah, atau dibatalkan - kontrak BE+FE CONTRACT.md (kondisi sekarang berbukti kode dari backend-explorer dan frontend-explorer, cakupan AC induk bertag sisi, endpoint, field, galat, aturan) yang lolos contract.py check, vonis contract-reviewer atas sidiknya, dan persetujuan user, lalu disegel, sebelum dipecah fullstack:delegate menjadi tiket per repo; bukan untuk elisitasi bisnis (analyst:intake) atau kerja satu repo saja
---

## THE IRON LAW

- **Kontrak di root, kode di repo.** Skill ini hanya menulis `.fullstack/kontrak/<YYMMDDhhmm>-<slug>/CONTRACT.md` di root
  multi-repo, selalu lewat `contract.py` atau dari templat. Ia tidak menyentuh berkas di repo anak, tidak menjalankan
  skill backend/frontend, dan tidak meng-commit apa pun.
- **Berangkat dari tiket READY.** Kontrak memikul tiap `AC-{n}` tiket sumber, tidak lebih dan tidak kurang. Permintaan
  yang belum jadi tiket diarahkan ke `analyst:intake` di root (bisnis) atau `fullstack:ticket` (teknis yang jelas).
- **Bukti kode lewat subagent.** Kondisi sekarang datang dari balikan `fullstack:backend-explorer` dan
  `fullstack:frontend-explorer`. Konteks utama dilarang `Read`/`Grep`/`Glob` atas kode repo anak.
- **Segel hanya untuk isi yang dinilai.** `contract.py approve` menuntut vonis `contract-reviewer` `PASS` atas sidik isi
  sekarang dan jawaban eksplisit user. Kontrak `APPROVED` hanya berubah lewat `contract.py reopen`.

## Precondition [REQUIRED]

1. Skrip: `contract.py` = `${CLAUDE_PLUGIN_ROOT}/skills/_common/contract.py`, `workspace.py` =
   `${CLAUDE_PLUGIN_ROOT}/skills/_common/workspace.py`. Dispatch: `${CLAUDE_PLUGIN_ROOT}/skills/explore/dispatcher/explorer.md`
   (explorer) dan `${CLAUDE_PLUGIN_ROOT}/skills/contract/dispatcher/reviewer.md` (reviewer). Semua skrip dijalankan
   dengan cwd = root.
2. Jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/explore/scripts/check_preconditions.py`. `FAIL` → remediasi per baris
   `Tindakan`, lalu berhenti. `DALAM_REPO` → kontrak fullstack hanya dibuat dari root; arahkan user ke folder induk.

## Parameter [REQUIRED]

- `request`: permintaan user apa adanya.
- `ticket_source`: path `TICKET.md` READY relatif root, dari keluaran `analyst:spec` (`SPEC — READY · …`) atau
  `fullstack:ticket`. Kosong → Phase 0 langkah 2.

## Workflow

### Phase 0 — Keadaan

1. Jalankan `python3 <contract.py> state --json`. Kontrak terbuka yang `ticket_source`-nya sama, atau yang disebut user,
   dilanjutkan: `DRAFT` → Phase 3; `APPROVED` dan user minta perubahan → `contract.py reopen`, lalu Phase 3; `DRIFT` →
   sebut ke user bahwa isinya berubah sesudah disegel, lalu `reopen`. Pembatalan atas permintaan user → `contract.py
   cancel`.
2. Tanpa `ticket_source`: tiket READY di `analyst/tickets/` atau `.fullstack/tickets/` yang cocok dengan `request` →
   konfirmasi dengan satu `AskUserQuestion`. Tidak ada → berhenti dan arahkan: kebutuhan bisnis ke `analyst:intake` di
   root, perubahan teknis yang sudah jelas ke `fullstack:ticket`.

### Phase 1 — Repo

1. Jalankan `python3 <workspace.py> peta --write` bila `PETA.md` belum ada, lalu pilih satu repo `BE` dan satu repo `FE`
   berprofil `VALID` di proyek tiket itu.
2. Proyek dengan lebih dari satu kandidat per peran → satu `AskUserQuestion`. Tiket yang ternyata hanya menyentuh satu
   repo tidak butuh kontrak fullstack: arahkan ke `backend:ticket`/`frontend:ticket` atau `backend:tech-lead`/`frontend:lead`
   di repo itu, lalu berhenti.

### Phase 2 — Kerangka & Bukti

1. Jalankan `python3 <contract.py> new --slug <slug> --title "<judul>" --ticket <ticket_source> --be <dir> --fe <dir>`.
   Catat dir kontrak dari keluaran.
2. Hidrasi template explorer (Precondition 1) sekali untuk `BE` dan sekali untuk `FE`, kedalaman `ringkas`, dan
   kirim keduanya dalam **satu pesan**. Objective tiap repo: permukaan sekarang yang disentuh AC tiket — route, handler,
   dan DTO di BE; service HTTP, DTO, dan layar pemakainya di FE.

### Phase 3 — Tulis Kontrak

Isi seksi `CONTRACT.md` dan hapus komentar templat:

- `## Kondisi Sekarang`: fakta dari balikan explorer, tiap butir berbukti `<repo>/<path>:<baris>`.
- `## Cakupan AC`: isi tag tiap baris: `BE`, `FE`, atau `BE+FE` menurut repo yang harus berubah supaya AC itu terpenuhi.
  Teks AC dari tiket tidak disunting.
- `## Endpoint`: satu `### METODE /path` per endpoint yang dipakai FE untuk AC ini. `- **Sifat**:` `baru` | `berubah` |
  `tetap`; `- **Status**:` kode HTTP yang mungkin; tabel `| Field | Tipe | Wajib | Catatan |` dengan kolom ketiga `wajib`
  atau `opsional` untuk request dan response endpoint `baru`/`berubah`; endpoint `tetap` cukup bukti handler BE-nya.
- `## Galat`: envelope dan arti tiap status non-2xx bagi FE.
- `## Aturan`: transisi status, permission, validasi lintas-field; `tidak ada` bila memang tidak ada.

Rancangan internal BE (tabel, migrasi, layer) dan FE (komponen, store) tidak masuk kontrak: itu milik `plan` tiap
repo. Kontrak hanya memuat apa yang dilihat kedua sisi.

### Phase 4 — Check & Review

1. Jalankan `python3 <contract.py> check --kontrak <dir> --json`. FAIL → perbaiki menurut `problems`, ulangi.
2. Dispatch `fullstack:contract-reviewer` dengan `dispatcher/reviewer.md`, sidik dari keluaran check itu.
3. Catat vonis: `python3 <contract.py> review --kontrak <dir> --verdict <PASS|BLOCKED> --sidik <sidik balikan>`.
   `BLOCKED` → perbaiki tiap BLOCKER, `check`, dispatch ronde 2. Maksimal 3 ronde (Failure path 3).

### Phase 5 — Persetujuan [REQUIRED]

1. Tampilkan ringkasan kontrak: endpoint dengan sifatnya, pembagian AC per sisi, aturan, dan ADVISORY reviewer.
2. Satu `AskUserQuestion`: *Setujui kontrak (Recommended)* · *Revisi* · *Batalkan*. Revisi → Phase 3 dengan masukan user.
3. Setujui → `python3 <contract.py> approve --kontrak <dir>`. Catat path dan segel dari baris `CONTRACT — APPROVED · …`.

### Phase 6 — Serah

Arahkan ke `fullstack:delegate` dengan path kontrak itu. Kontrak yang dibuka ulang sesudah didelegasikan membuat
tiket turunannya basi: sesudah approve ulang, jalankan `fullstack:delegate` lagi.

## Guardrails

- **NOL KODE DI KONTEKS UTAMA**: kode repo anak hanya lewat `backend-explorer`/`frontend-explorer`. Reviewer membuka
  kode sendiri.
- **NOL TULIS DI REPO ANAK**: tiket turunan ditulis `fullstack:delegate` lewat skill tiket tiap repo, bukan di sini.
- **KONTRAK TIDAK MENAMBAH LINGKUP**: endpoint dan field hanya yang dituntut AC tiket sumber. AC yang terasa kurang →
  buka ulang tiket sumber lewat pemiliknya (`analyst:spec` atau `fullstack:ticket`), bukan ditambah di kontrak.
- **SEGEL LEWAT SKRIP**: dilarang menulis `status`, `review`, atau `approved_seal` dengan tangan.
- **RATIONALIZATION PREVENTION**:
  - "Field-nya jelas, tipe tidak perlu ditulis" — FE dan BE akan menebak tipe yang berbeda; kontrak ada untuk itu.
  - "Endpoint lama, tidak perlu dicek" — endpoint `tetap` wajib berbukti handler; reviewer mencocokkannya dengan kode.
  - "Reviewer lama, isi cuma sedikit berubah" — `approve` menolak sidik lama; dispatch ulang.

## Output [REQUIRED]

- `.fullstack/kontrak/<YYMMDDhhmm>-<slug>/CONTRACT.md` berstatus `APPROVED` bersegel, atau `DRAFT` bila berhenti di
  tengah.
- Ringkasan di chat: path kontrak, segel, endpoint, AC per sisi, dan arahan ke `fullstack:delegate`.

## Failure path

1. Prasyarat `FAIL` → remediasi, berhenti.
2. Explorer gagal dua kali untuk satu repo → kontrak tidak ditulis dari tebakan; sebut repo yang gagal dan berhenti di
   `DRAFT`.
3. Reviewer masih `BLOCKED` sesudah ronde 3 → tampilkan BLOCKER yang tersisa ke user; approve hanya sesudah user
   memutuskan perbaikannya dan reviewer `PASS`.
4. Tiket sumber berubah (`check` menyebut DRIFT atau AC bergeser) → kontrak berhenti; tiket dibereskan dulu di pemiliknya.
5. Kebutuhan bisnis baru muncul di tengah kontrak → berhenti dan arahkan ke `analyst:intake` untuk tiket sumber.

## STYLE

- Bahasa user, tanpa jargon skrip kecuali path dan segel.
- Rujukan kode selalu `<repo>/<path>:<baris>`.
