# Langkah 44 — fullstack: kontrak dan delegasi BE+FE sebelum BRD/PRD dihapus (F1–F12)

Sumber: diskusi user (2026-12-24): plugin fullstack dikembangkan sebagai langkah sebelum BRD/PRD dihapus dari plugin
backend, supaya frontend tidak menunggu backend. Basis kode: commit `1c34897` (fullstack 0.3.2, backend 0.29.2,
frontend 0.23.1).

**Status (2026-12-24):** Tahap 0–2 dan 4 dikerjakan di branch `feat/44-fullstack-kontrak` (fullstack 0.4.0, backend
0.30.0, frontend 0.24.0). Tahap 3 baru rantai simulasi di test (`tests/fullstack/test_tiket_lead_44.py`: tiket delegasi
diterima check 7 `task` backend, penutupan integrasi); uji lapangan nyata di root multi-repo belum. Test baru:
`tests/fullstack/test_kontrak_44.py`, `test_delegasi_44.py`, `test_tiket_lead_44.py`.

## Tujuan

Satu kontrak BE+FE disepakati sekali di root multi-repo, lalu dipecah menjadi satu tiket cepat per repo yang
membawa salinan kontrak bersegel. Tiap repo lalu berangkat lewat `backend:tech-lead` / `frontend:lead` sendiri-sendiri
tanpa menunggu repo lain, dan backend tidak perlu PRD untuk permukaan yang sudah tertulis di kontrak.

## Fakta awal

- BRD terbit di 10/553 rantai backend, PRD di 317/553; 0/95 `CONTRACT.md` frontend merujuk `PRD.md`.
- `ticket_source` hanya membaca tiket di dalam repo sendiri (`precondition_lib.ticket_source_verdict`).
- Tiket backend `aditif` sudah bisa berjalan tanpa PRD (B4, `chain-rules.md` bagian 1.2).
- `analyst/skills/_common/ticket.py new` berjalan di root non-git (`git=tidak`), jadi tiket analyst bisa ditulis di
  root multi-repo (diuji di `tests/fullstack/test_kontrak_44.py`).
- `nataflow-api` belum punya relasi induk/anak task: kata `parent` hanya muncul di modul document.

## Keputusan

- **F1 — fullstack dulu, BRD/PRD belakangan.** Penghapusan BRD/PRD backend adalah langkah terpisah sesudah uji
  lapangan membuktikan kontrak fullstack cukup.
- **F2 — satu mesin, berkas di root.** Kontrak hidup di `<root>/.fullstack/kontrak/<YYMMDDhhmm>-<slug>/CONTRACT.md`;
  tiket fullstack di `<root>/.fullstack/tickets/<YYMMDDhhmm>-<slug>/TICKET.md`. Tanpa git, tanpa commit.
- **F3 — elisitasi bisnis tetap milik analyst.** `fullstack:ticket` hanya untuk permintaan teknis yang jelas; lainnya
  `analyst:intake` di root, dan tiket READY-nya langsung menjadi `ticket_source` kontrak.
- **F4 — kontrak bersegel.** `contract.py` menyegel badan dengan algoritma `ticket_seal`/`ticket_seal_norm` yang sama
  persis dengan backend/frontend `precondition_lib.py` (test menagih keluaran sama), sehingga repo memverifikasi
  salinannya dengan fungsi yang sudah ada. Approve menuntut `check` PASS, vonis `contract-reviewer` PASS atas sidik
  isi sekarang, dan tiket sumber masih READY. Perubahan hanya lewat `contract.py reopen`.
- **F5 — `## Cakupan AC` memikul tiap AC induk.** Baris `- **AC-{n}** [BE|FE|BE+FE]: …`; himpunan nomornya wajib sama
  dengan AC tiket sumber.
- **F6 — mode delegasi: satu tiket per repo.** `ticket.py new --kontrak <CONTRACT.md> --induk-ac <n,…>` backend/frontend
  menyalin kontrak ke ticketdir, menulis `contract_key`, `contract_seal`, `induk_ac`. Batas AC naik dari 5 ke 10, dan
  frontend boleh merancang layar baru di tiket itu. Salinan yang segelnya beda membuat tiket `DRIFT` dan ditolak
  `ticket_source`.
- **F7 — tiap AC induk dipikul.** `delegate.py check` di root menagih: tiap AC bertag BE dipikul minimal satu tiket
  backend READY, tiap AC bertag FE oleh tiket frontend READY, dan semua salinan bersegel sama dengan kontrak.
- **F8 — kontrak fullstack menahan PRD.** Perluasan B4: tiket bersalinan kontrak menonaktifkan butir 2 sumbu kontrak
  dan pemicu eskalasi 1 untuk endpoint/DTO/field di `## Endpoint` kontrak dan aturan di `## Aturan`, termasuk sifat
  `berubah` (konsumen FE terkoordinasi lewat kontrak yang sama). `risk: BREAKING` tetap menuntut PRD.
- **F9 — migrasi dan dampak di brief, tanpa seksi baru.** Brief backend sudah punya `## Migration` yang ditagih Check J
  juga di jalur tanpa PRD (berkas migrasi dari scan Fase 2 butir 5), dan dampak lintas modul sudah dijaga pemicu
  eskalasi 5. Usulan seksi `## Migrasi & Dampak` dibatalkan karena menduplikasi keduanya; `entry-rules.md` 1A
  menunjuk ke sana.
- **F10 — frontend tidak menunggu backend.** Tiket bersalinan kontrak berkebutuhan API `menunggu backend` tidak
  ditanyakan kesiapannya di `lead` Phase 7: FE dibangun di atas kontrak. `frontend:contract` wajib mengikuti salinan
  kontrak fullstack.
- **F11 — cermin nataflow: induk + rujukan.** Kontrak menjadi task induk `{"source":"fullstack","contract_key":…}`;
  tiket turunan tetap task sendiri dengan metadata `contract_key` sebagai rujukan sementara sampai nataflow punya
  subtask.
- **F12 — `fullstack:lead` merutekan.** Menampilkan status kontrak dan tiket turunan dari disk, menutup integrasi,
  dan tidak menjalankan rantai repo mana pun.

## Tahap

0. Issue ini dan dua cek fakta (analyst di root, subtask nataflow).
1. `fullstack:contract`: `kontrak_lib.py`, `contract.py`, skill, templat, `contract-reviewer`.
2. `fullstack:delegate`: `delegate.py`, mode delegasi `ticket.py` backend/frontend, verifikasi salinan di
   `precondition_lib.py`, prosa B4/1A, frontend Phase 7, cermin nataflow.
3. Uji lapangan: rantai simulasi di test. Uji nyata ditunda atas keputusan user (2026-12-24); fitur yang dipilih:
   **pencarian task** di root `nataflow/`. Itu berarti query `search` (judul/kode) di `GET /api/v1/tasks`, yang
   sekarang hanya memfilter `workspace_id`, `project_id`, `pic_id`, `created_by_id`, dan `status`
   (`backend/internal/features/task/handler.go:199-211`), ditambah kotak cari di daftar task frontend. Jalurnya:
   `fullstack:ticket` → `fullstack:contract` → `fullstack:delegate`, lalu rantai tiap repo. Prasyarat root sudah lolos
   (backend `go` dan frontend `sveltekit` berprofil VALID).
4. `fullstack:ticket`, lalu `fullstack:lead`.

- **F13 — penutupan integrasi.** `delegate.py close` hanya bila tiap tiket turunan READY punya taskdir ber-`REPORT.md`
  dan user mengonfirmasi uji integrasi; menulis `integrasi: SELESAI` di luar segel, dan `contract.py sync` menandai
  task induk `done`.
- **F14 — tiket basi dibatalkan, bukan dibuka ulang.** `reopen` mempertahankan salinan kontrak lama, jadi tiket turunan
  yang `BASI`/`DRIFT` dibatalkan di repo-nya lalu dibuat ulang dari kontrak sekarang.
- **F15 — gerbang root menunjuk `/fullstack:lead`.** Teks SessionStart backend/frontend di root multi-repo menyebut
  `/fullstack:lead` untuk kerja yang menyentuh kedua sisi.

## Batas yang diterima

- Salinan kontrak di repo dibandingkan dengan `contract_seal` tiketnya, bukan dengan kontrak induk di root: repo tidak
  wajib berada di bawah root yang sama. Kesesuaian dengan induk dinilai `delegate.py check` di root.
- Tiket turunan menunjuk induknya lewat metadata, bukan relasi task nataflow (F11).

## Blast radius

Baru di plugin fullstack: `skills/_common/kontrak_lib.py`, `contract.py`, `delegate.py`, `tiket.py`,
`skills/contract/`, `skills/delegate/`, `skills/ticket/`, `skills/lead/`, `agents/contract-reviewer.md`, salinan
`nataflow_sync.py`/`nataflow_client.py`. Diubah: backend dan frontend `skills/ticket/` (SKILL, `ticket.py`),
`skills/_common/precondition_lib.py`; backend `analyst/references/chain-rules.md`, `plan/references/entry-rules.md`,
`tech-lead/references/gate-scope.md`; frontend
`lead/references/permintaan-baru.md`, `contract/SKILL.md`. Di luar plugin: `flow/*.md`, `CLAUDE.md`,
`tests/test_smoke.py`, test baru `tests/fullstack/test_kontrak_44.py` dan kawan-kawan.
