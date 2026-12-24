---
name: ticket
description: Gunakan ketika sesi berjalan di root multi-repo dan user meminta tiket teknis yang sudah jelas dan menyentuh satu repo backend dan satu repo frontend sekaligus ("buatkan tiket fullstack …", /fullstack:ticket), mis. tambah filter yang butuh query param di API dan pilihan di layar, tambah field yang disimpan backend dan ditampilkan frontend - satu TICKET.md FE+BE di .fullstack/tickets/ berbukti <repo>/<path>:<baris> dari subagent explorer, disetujui sekali dan disegel, lalu menjadi sumber fullstack:contract; bukan untuk permintaan bisnis yang butuh elisitasi (analyst:intake di root), kerja satu repo saja (backend:ticket/frontend:ticket di repo itu), atau mengerjakan langsung
argument-hint: "<permintaan teknis lintas BE+FE>"
---

## THE IRON LAW

- **Hanya permintaan yang sudah jelas.** Keputusan bisnis yang belum dijawab (siapa boleh, aturan, angka, alur) bukan
  tiket fullstack: arahkan ke `analyst:intake` di root, yang tiket READY-nya langsung menjadi sumber
  `fullstack:contract`.
- **Apa yang berubah, bukan cara.** Tiket memuat kondisi sekarang, perubahan per sisi, dan AC. Endpoint dan field
  dirundingkan di `fullstack:contract`, bukan di sini.
- **Bukti kode lewat subagent.** Kondisi sekarang datang dari balikan `fullstack:backend-explorer` dan
  `fullstack:frontend-explorer`; konteks utama dilarang membaca kode repo anak.
- **READY hanya lewat `tiket.py approve`** sesudah jawaban eksplisit user. Tanpa git, tanpa commit, tanpa menyentuh
  repo anak.

## Precondition [REQUIRED]

1. Skrip: `tiket.py` = `${CLAUDE_PLUGIN_ROOT}/skills/_common/tiket.py`, `workspace.py` =
   `${CLAUDE_PLUGIN_ROOT}/skills/_common/workspace.py`; template explorer
   `${CLAUDE_PLUGIN_ROOT}/skills/explore/dispatcher/explorer.md`. Semua skrip dijalankan dengan cwd = root.
2. Jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/explore/scripts/check_preconditions.py`. `FAIL` → remediasi per baris
   `Tindakan`, berhenti. `DALAM_REPO` → arahkan ke `backend:ticket`/`frontend:ticket` di repo itu.

## Parameter [REQUIRED]

- `request`: permintaan user apa adanya, disalin utuh ke `--request`.

## Workflow

### Fase 1 — Penjaga Ukuran

Hentikan dan arahkan bila salah satu benar:

- butuh keputusan bisnis yang tidak terjawab dengan satu pertanyaan → `analyst:intake` di root;
- hanya satu repo yang berubah → `backend:ticket` atau `frontend:ticket` di repo itu;
- lebih dari satu backend atau frontend terlibat, atau lebih dari 8 AC → pecah (tanyakan user) atau `analyst:intake`;
- gejala bug yang penyebabnya belum diketahui → `backend:debug` atau `frontend:lead` di repo yang dicurigai.

### Fase 2 — Repo & Cek Kembar

1. `PETA.md` belum ada → `python3 <workspace.py> peta --write`. Pilih satu repo `BE` dan satu `FE` berprofil `VALID`;
   lebih dari satu kandidat → satu `AskUserQuestion`.
2. `python3 <tiket.py> state --json`. Tiket terbuka berjudul serupa → tanyakan: lanjutkan (`reopen` bila READY) atau
   buat baru.

### Fase 3 — Bukti

Hidrasi template explorer sekali untuk `BE` dan sekali untuk `FE`, kedalaman `ringkas`, kirim keduanya dalam **satu
pesan**. Objective tiap repo: permukaan sekarang yang disentuh permintaan (BE: route, handler, DTO; FE: layar,
service HTTP, DTO).

### Fase 4 — Tulis Kartu

1. `python3 <tiket.py> new --slug <slug> --title "<judul>" --request - --be <dir> --fe <dir>` dengan permintaan asli lewat
   stdin.
2. Isi seksi `TICKET.md`, ganti seluruh placeholder `<isi: …>`:
   - `## Kondisi Sekarang` — fakta dari balikan explorer, minimal satu bukti `<repo>/<path>:<baris>` di tiap repo.
   - `## Perubahan` — keadaan target per butir, diawali `BE:` atau `FE:`.
   - `## Acceptance Criteria` — `- **AC-{n}**: …` berurutan dari 1, paling banyak 8, bisa diverifikasi dari luar.
3. `python3 <tiket.py> check --ticketdir <ticketdir>` sampai `CHECK PASS`. Ambiguitas yang mengubah isi kartu → paling
   banyak satu `AskUserQuestion`.

### Fase 5 — Persetujuan [REQUIRED]

1. Tampilkan kartu (H1 sampai akhir `## Acceptance Criteria`) apa adanya.
2. `AskUserQuestion`: **Setujui (Recommended)** · **Revisi** · **Batal**. Setujui → `tiket.py approve`; Revisi → sunting,
   `check`, ulangi; Batal → `tiket.py cancel`.

## Guardrails

- `## Permintaan` tulisan `new`; jangan diubah. Tiket READY yang perlu diubah → `tiket.py reopen`; kontrak yang sudah
  memakainya gagal `check` sampai tiket disetujui ulang — sebut ini ke user sebelum `reopen`.
- Tiket fullstack tidak dicerminkan ke nataflow sendiri: task induknya adalah kontrak (`contract.py sync`).

## Output [REQUIRED]

```
### TICKET — READY · <ticketdir>/TICKET.md · segel <segel>
Lanjut: /fullstack:contract dengan ticket_source <ticketdir>/TICKET.md
```

Selain READY: `### TICKET — <DIBATALKAN | DIALIHKAN ke <skill>: <alasan satu kalimat>>`.

## Failure path

- Explorer gagal dua kali untuk satu repo → kartu tidak ditulis dari tebakan; berhenti dan sebut repo-nya.
- `check` FAIL bukti → betulkan dari balikan explorer; jangan menebak nomor baris.
