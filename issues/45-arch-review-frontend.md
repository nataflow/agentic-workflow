# Langkah 45 — `frontend:arch-review`: audit struktur repo, standar tiga skala, dan penamaan berbahasa Inggris (A1–A9)

Sumber: diskusi dengan user (2026-12-24). Basis kode: commit `8b7a2fd` (frontend 0.24.0).
Baseline sebelum perubahan: `uvx pytest` 3497 lulus, 5 dilewati; `lint_plugins.py` 0 FAIL, 0 WARN.

**Status (2026-12-24):** dikerjakan; frontend 0.25.0 di branch `feat/45-arch-review`. Belum: uji lapangan skill penuh (`write: true`).

## Masalah

`frontend:review` menilai diff, path, atau taskdir terhadap 9 dimensi, tetapi tidak pernah melihat bentuk repo secara
keseluruhan. Di `nataflow/frontend` lapisan di dalam fitur rapi, sedangkan batas antar fitur tidak: `projects` saling impor
dengan `tasks`, `documents`, `workdirs`, dan `workspaces`; `toInitials` milik `tasks` dipakai `workspaces`; dan
`project-detail.controller.svelte.ts` (659 baris) menggabungkan lima fitur. Tidak satu pun predikat plugin menagihnya.

## Keputusan

- **A1 — skill terpisah `frontend:arch-review`**, muncul di menu `/`, read-only, tanpa subagent. `review` menilai kode,
  `arch-review` menilai struktur.
- **A2 — skrip mengukur, model menilai.** `measure_structure.py` (stdlib) menghasilkan kandidat; temuan lahir hanya sesudah
  model membuka kodenya. Yang tidak terurai skrip dilaporkan, tidak disembunyikan.
- **A3 — lima dimensi:** batas modul, struktur & skala, penamaan, tanggung jawab (SRP, DIP), kesederhanaan (KISS, DRY).
  OCP, LSP, dan ISP tidak dinilai: jarang menghasilkan temuan berguna di frontend berbasis fungsi.
- **A4 — standar tiga skala** (`small`, `medium`, `large`) berumah di `contract/references/layer-patterns.md`, dibaca
  `contract` dan `arch-review`. Skala menentukan batas antar modul; kompleksitas layar menentukan jumlah lapisan.
- **A5 — skala lewat parameter**, atau diusulkan skrip dan dikonfirmasi user. Skema profil tidak berubah.
- **A6 — profil menang.** Pola yang ditetapkan profil bukan pelanggaran, paling jauh saran P3.
- **A7 — severity.** P1 hanya pelanggaran `invariants.md`; siklus dan SRP plafon P2; penamaan P3, naik ke P2 bila satu konsep
  bernama ganda (`order` dan `pesanan`).
- **A8 — nama berbahasa Inggris** untuk berkas, folder, variabel, fungsi, parameter, tipe, komponen, konstanta, dan segmen URL
  (default). Tidak berlaku untuk teks UI, judul test, komentar, field DTO, dan istilah lokal tanpa padanan. Ditegakkan di
  `contract`, `contract-reviewer`, `code-implementor`, dan `arch-review`.
- **A9 — tanpa lane baru.** `REVIEW_AUDIT` tetap satu lane; tujuannya dipilah di `permintaan-baru.md` dan
  `lane-routing-matrix.md`.

## Blast radius

| Area | Berkas | Alasan |
|---|---|---|
| Baru | `skills/arch-review/` (`SKILL.md`, `references/`, `templates/`, `scripts/check_preconditions.py`, `scripts/measure_structure.py`) | skill |
| Diubah, perilaku | `contract/references/layer-patterns.md`, `contract/SKILL.md` Phase 3, `agents/contract-reviewer.md`, `agents/code-implementor.md` | A4, A8 |
| Diubah, rute | `lead/references/permintaan-baru.md`, `lead/references/lane-routing-matrix.md`, `review/SKILL.md` (deskripsi) | A1, A9 |
| Diubah, dokumen | `README.md` plugin dan root, `flow/frontend.md`, `CLAUDE.md` | hitungan skill |
| Test | `tests/test_smoke.py` (`CASES`), `tests/frontend/test_45_arch_review.py` | regresi |

**Diperiksa dan tidak disentuh:**

- `hooks/gate_text.py`: teksnya tidak menyebut `review`; slash command yang diketik user memuat skill langsung.
- `lead/SKILL.md`: sudah 20.790 karakter dari plafon 21.000 (`test_friksi_36.py`), dan `next <skill>` sudah cukup umum.
- `validate_audit.py`, `sync_payload.py`, dan `task`: tidak memeriksa nama dimensi maupun nilai `target`, sehingga laporan
  baru langsung sah sebagai `finding_source` dan tercermin sebagai `adhoc.review`.
- `nine-dimensions-catalog.md` dan `code-reviewer.md` (kembar) serta kelima adapter (plafon 14.000 karakter).
- Berkas yang wajib identik dengan `backend` (`detect.py`, `migrate_profile.py`, `verify_scope.py`, `run_verification.py`,
  `docs_git.py`).

**Risiko:** taskdir terbuka yang kontraknya sudah disetujui tidak dinilai ulang; aturan nama hanya berlaku untuk kode baru.
Repo yang profilnya menetapkan nama berbahasa Indonesia tidak terkena (A6).

## Tahap

1. Rencana ini.
2. `measure_structure.py` beserta test.
3. Uji di `nataflow/frontend`, koreksi temuan palsu.
4. `SKILL.md`, katalog, template, prasyarat.
5. Standar skala dan penamaan di `contract`, `contract-reviewer`, `code-implementor`; rute `lead` dan `review`.
6. Dokumen, suite penuh, lint, versi 0.25.0.

## Hasil

**Uji pengukur** di 28 source root repo lokal (SvelteKit, React Vite, Next.js, React Native, dan beberapa API TypeScript): tanpa
crash, 3 impor tak terselesaikan, 0,8 detik untuk 191 berkas. Temuan palsu yang ditemukan dan diperbaiki:

- `App.tsx`, router, dan berkas akar dihitung `shared` (37 kandidat di satu repo menjadi 2; 28 menjadi 1 di repo lain).
- `shared/api/` dibandingkan dengan pola nama `features/*/api/`.
- Rute dan `pages/` dihitung sebagai penggabung yang mencurigakan, padahal itu tugasnya.
- Controller dengan logika hak akses (`isAdmin && …`) dihitung tanpa logika.
- Deretan getter dihitung sebagai duplikasi, dan keluarga berkas yang sama dilaporkan berulang.
- Repo tidak feature-first berisi 262 berkas disebut `small`; kini jumlah berkas ikut dihitung.
- Alias Vite `path.resolve(__dirname, './src')` tidak terbaca (ditangkap test).

**`nataflow/frontend`** (kode kandidat dibuka):

- `buildProjectTabHref`/`buildProjectChildHref` di view-model `projects` adalah satu-satunya alasan `tasks`, `documents`, dan
  `workdirs` mengimpor `projects`. Memindahkannya ke `shared` memutus tiga dari empat pasang saling impor.
- `createProjectFormGuardController` generik (tanpa pengetahuan proyek), tetapi milik `projects` dan dipakai `document-types`.
- `toInitials` milik `tasks` dipakai `workspaces`.
- `project-detail.controller.svelte.ts` memegang tab, filter task, dokumen workdir, dan modal workspace sekaligus (SRP).

Repo itu tidak diubah; perbaikannya kerja tersendiri lewat `frontend:lead`.
