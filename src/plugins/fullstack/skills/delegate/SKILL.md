---
name: delegate
description: Gunakan ketika sesi berjalan di root multi-repo dan satu kontrak fullstack APPROVED (.fullstack/kontrak/<YYMMDDhhmm>-<slug>/CONTRACT.md) perlu dipecah menjadi tiket per repo supaya backend dan frontend bisa dikerjakan terpisah tanpa saling menunggu, atau tiket turunan kontrak itu basi sesudah kontraknya disetujui ulang - satu tiket backend:ticket dan satu tiket frontend:ticket mode delegasi yang membawa salinan kontrak bersegel dan AC induk yang dipikulnya, ditagih delegate.py check sampai tiap AC induk terpikul tiket READY, lalu kontrak dicerminkan sebagai task induk nataflow dan tiap repo diarahkan ke gerbangnya sendiri; tidak menjalankan rantai backend/frontend
---

## THE IRON LAW

- **Satu tiket per repo, dari kontrak yang sama.** Tiket turunan hanya dibuat lewat `backend:ticket`/`frontend:ticket`
  mode delegasi (`--kontrak`, `--induk-ac`), yang menyalin kontrak bersegel ke ticketdir. Dilarang menulis tiket,
  salinan kontrak, atau frontmatter delegasi dengan tangan.
- **Keterpikulan dihitung skrip.** Delegasi selesai hanya bila `delegate.py check` `PASS`: tiap AC bertag `BE` dipikul
  tiket backend READY, tiap AC bertag `FE` dipikul tiket frontend READY, semuanya bersegel kontrak sekarang.
- **Tidak menjalankan rantai.** Skill ini berhenti di tiket READY. Kode dikerjakan di sesi tiap repo lewat
  `backend:tech-lead`/`frontend:lead` dengan `ticket_source` tiket turunan.
- **Kontrak tidak disunting di sini.** Kekurangan di kontrak dikembalikan ke `fullstack:contract`.

## Precondition [REQUIRED]

1. Skrip: `delegate.py` = `${CLAUDE_PLUGIN_ROOT}/skills/_common/delegate.py`, `contract.py` =
   `${CLAUDE_PLUGIN_ROOT}/skills/_common/contract.py`, dijalankan dengan cwd = root.
2. Jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/explore/scripts/check_preconditions.py`. `FAIL` → remediasi per baris
   `Tindakan`, berhenti.

## Parameter [REQUIRED]

- `kontrak`: dir kontrak relatif root, dari keluaran `fullstack:contract` (`CONTRACT — APPROVED · …`). Kosong →
  `contract.py state --json`, pilih kontrak `APPROVED` yang disebut user; lebih dari satu kandidat → satu
  `AskUserQuestion`.

## Workflow

### Phase 1 — Keterpikulan

Jalankan `python3 <delegate.py> check --kontrak <kontrak> --json`.

- `PASS` → Phase 3.
- Kontrak bukan `APPROVED` → berhenti dan arahkan ke `fullstack:contract`.
- Tiket `BASI` atau `DRIFT` → sebut ke user; tiket itu dibatalkan di repo-nya (`cd <repo>` lalu `ticket.py cancel
  --ticketdir <ticketdir>` milik plugin sisi itu), lalu dibuat ulang di Phase 2. Taskdir yang sudah memakai tiket basi
  akan gagal prasyarat sampai memakai tiket baru: sebut ini sebelum membatalkan.
- `belum` per sisi → Phase 2 untuk sisi itu, dengan `perintah.<sisi>` dari keluaran check.

### Phase 2 — Tiket per Repo

Per sisi yang `belum` (BE dulu, lalu FE), panggil skill tiket sisi itu lewat tool Skill:

- skill = `perintah.<sisi>.skill` (`backend:ticket` atau `frontend:ticket`);
- `request` = satu paragraf: bagian kontrak yang dikerjakan repo itu (endpoint dan AC bertag sisinya), path kontrak;
- `kontrak` dan `induk_ac` = nilai `--kontrak` dan `--induk-ac` dari `perintah.<sisi>.argumen` apa adanya.

Seluruh perintah skill tiket itu dijalankan dengan cwd = `perintah.<sisi>.cwd` (`cd <cwd> && python3 …`), karena
skrip tiket mencari repo dari cwd. Kartu tiket mengikuti aturan skill itu sendiri: penelusuran kode, persetujuan
user, dan cermin nataflow tiket turunan terjadi di sana. Satu sisi bisa butuh dua tiket bila user memecahnya; AC
induk tiap tiket disebut terpisah dan gabungannya menutup sisi itu.

Sesudah tiap tiket READY, jalankan ulang `delegate.py check`.

### Phase 3 — Cermin & Serah

1. `python3 <contract.py> sync --kontrak <kontrak> --push` → task induk nataflow
   `{"source":"fullstack","contract_key":…}`. Tiket turunan sudah menyimpan `contract_key` yang sama di metadata
   task-nya (rujukan sementara sampai nataflow punya subtask). `dilewati` bukan kegagalan.
2. Tampilkan baris `Lanjut:` dari keluaran `delegate.py check` (kontrak yang sudah ditutup mencetak `INTEGRASI SELESAI` sebagai gantinya: tidak ada yang perlu diarahkan) sebagai arahan per repo: buka sesi di folder repo itu,
   lalu `/backend:tech-lead` atau `/frontend:lead` dengan `ticket_source` tiketnya. Kedua repo bisa dikerjakan
   bersamaan; frontend tidak menunggu backend karena endpoint-nya sudah disepakati di kontrak.
3. Status lintas repo sesudahnya: `fullstack:lead` atau `delegate.py status`.

## Guardrails

- **SALINAN KONTRAK SAKRAL**: `CONTRACT.md` di ticketdir tidak disunting; perubahan kontrak = `fullstack:contract`
  `reopen` → approve ulang → delegasi ulang.
- **AC INDUK DARI SKRIP**: nomor `--induk-ac` hanya dari keluaran `delegate.py check`, bukan dari ingatan.
- **TIDAK ADA KODE**: skill ini tidak membaca atau mengubah kode repo anak; penelusuran ringan milik skill tiket.
- **RATIONALIZATION PREVENTION**:
  - "Backend belum selesai, frontend tunggu saja" — kontrak ada supaya FE dibangun di atas endpoint yang disepakati;
    `frontend:lead` tidak menanyakan kesiapan API untuk tiket delegasi.
  - "Tiket basi tinggal di-reopen" — reopen mempertahankan salinan kontrak lama; tiket basi dibatalkan dan dibuat
    ulang.

## Output [REQUIRED]

Tutup dengan satu baris, lalu arahan per repo:

```
### DELEGATE — PASS · <kontrak> · BE <ticketdir> · FE <ticketdir> · nataflow <segmen>
Lanjut: <repo BE> → /backend:tech-lead ticket_source <ticket>; <repo FE> → /frontend:lead ticket_source <ticket>
```

Selain PASS: `### DELEGATE — TERTAHAN · <alasan satu kalimat>`.

## Failure path

1. Kontrak `DRIFT` atau bukan `APPROVED` → berhenti, arahkan ke `fullstack:contract`.
2. Skill tiket sisi mana pun dialihkan (`TICKET — DIALIHKAN …`) → sebut alasannya; kekurangan kontrak kembali ke
   `fullstack:contract`, masalah repo (profil, tiket ter-track) dibereskan di repo itu.
3. `ticket.py new` menolak `--induk-ac` (AC tidak bertag sisi itu) → jalankan ulang `delegate.py check`, pakai nomor
   dari keluarannya.
4. `sync` GAGAL → kontrak dan tiket tetap sah di disk; laporkan segmennya, sarankan `sync --push` ulang.
