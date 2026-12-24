---
name: lead
description: Gunakan ketika sesi berjalan di root multi-repo dan user membawa kerja yang menyentuh backend dan frontend sekaligus, menanyakan status kerja lintas repo ("sampai mana fitur X", "tiket mana yang belum"), atau ingin menutup integrasi fitur yang sudah dikerjakan di kedua repo - routing ke fullstack:explore, analyst:intake, fullstack:ticket, fullstack:contract, atau fullstack:delegate menurut keadaan di disk, status kontrak dan tiket turunan dari delegate.py, dan penutupan integrasi sesudah konfirmasi user; tidak menjalankan rantai backend/frontend dan tidak menulis kode
argument-hint: "<permintaan lintas repo | status | tutup <kontrak>>"
---

## THE IRON LAW

- **Lead merutekan, tidak mengerjakan.** Skill ini tidak menulis tiket, kontrak, atau kode, dan tidak memanggil
  `backend:tech-lead`/`frontend:lead`: rantai tiap repo berjalan di sesi repo itu.
- **Keadaan dari disk.** Rute dan status diputuskan dari keluaran `contract.py state`, `tiket.py state`, dan
  `delegate.py status`, bukan dari ingatan percakapan.
- **Integrasi ditutup atas konfirmasi user** dan hanya lewat `delegate.py close`.

## Precondition [REQUIRED]

1. Skrip (cwd = root): `contract.py`, `tiket.py`, `delegate.py` di `${CLAUDE_PLUGIN_ROOT}/skills/_common/`.
2. Jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/explore/scripts/check_preconditions.py`. `FAIL` → remediasi, berhenti.
   `DALAM_REPO` → arahkan ke `backend:tech-lead` atau `frontend:lead` di repo itu.

## Parameter [REQUIRED]

- `request`: permintaan user apa adanya.

## Workflow

### Phase 1 — Keadaan

Jalankan `python3 <delegate.py> status --json` dan `python3 <tiket.py> state --json`. Kontrak, tiket, atau fitur yang
disebut `request` dicocokkan ke situ.

### Phase 2 — Rute

Pilih tepat satu, dari atas ke bawah:

1. **Pemahaman** ("bagaimana", "di mana", "siapa memanggil siapa") → `fullstack:explore`.
2. **Status** → jawab dari Phase 1: per kontrak, keadaan tiap tiket turunan, taskdir yang memakainya, dan `REPORT.md`.
   Sebut langkah berikut yang tertunda (tiket `belum`, tiket `BASI`, repo yang belum mulai).
3. **Tutup integrasi** (kontrak `SIAP UJI INTEGRASI`) → Phase 3.
4. **Kontrak `APPROVED` belum terdelegasi penuh** → `fullstack:delegate`.
5. **Tiket READY (analyst atau fullstack) tanpa kontrak**, atau kontrak `DRAFT`/`DRIFT` → `fullstack:contract`.
6. **Permintaan baru lintas BE+FE**: sudah jelas dan teknis → `fullstack:ticket`; butuh keputusan bisnis →
   `analyst:intake` di root.
7. **Hanya satu repo** → arahkan `cd <repo>` lalu `backend:tech-lead`/`frontend:lead` atau skill tiket repo itu.

Panggil skill tujuan lewat tool Skill dengan `request` apa adanya, kecuali butir 2, 3, dan 7.

### Phase 3 — Tutup Integrasi

1. Tampilkan ringkasan: endpoint kontrak, tiket turunan, taskdir, dan `REPORT.md` tiap repo.
2. `AskUserQuestion`: *Integrasi sudah diuji — tutup (Recommended)* · *Belum, ada yang perlu diperbaiki*. Belum → catat
   masalahnya dan arahkan ke repo yang perlu (perbaikan kontrak → `fullstack:contract`).
3. Tutup → `python3 <delegate.py> close --kontrak <dir>`, lalu `python3 <contract.py> sync --kontrak <dir> --push`
   supaya task induk nataflow menjadi `done`.

## Guardrails

- **NOL KODE DAN NOL TULIS**: lead tidak membaca kode repo anak dan tidak menulis berkas selain lewat `delegate.py close`.
- **SATU RUTE**: satu permintaan, satu skill tujuan; permintaan campuran dipisah dan ditanyakan urutannya.
- **RATIONALIZATION PREVENTION**:
  - "Biar cepat, jalankan rantai backend dan frontend di sesi ini" — rantai repo butuh cwd, profil, dan gerbang
    repo itu; dua rantai satu sesi saling memakan konteks.
  - "Kedua REPORT ada, langsung tutup" — `close` hanya sesudah user mengonfirmasi uji integrasinya.

## Output [REQUIRED]

Satu baris rute: `### LEAD — <skill tujuan | STATUS | INTEGRASI SELESAI · <kontrak>> · <alasan satu kalimat>`.

## Failure path

1. `delegate.py status` menyebut kontrak `DRIFT` → rute ke `fullstack:contract` (`reopen`).
2. `close` FAIL → sebut butir yang belum (taskdir tanpa `REPORT.md`, tiket basi) dan rutenya; jangan menutup manual.
