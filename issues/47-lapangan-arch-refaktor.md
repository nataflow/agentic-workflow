# Langkah 47 — `frontend`: perbaikan sesudah uji lapangan `arch-review` dan refaktor (V1–V19)

Sumber: review pemakaian frontend 0.26.0 pada 2026-12-25 di `hkm/nocan/dashboard`, `hkm/nocan/frontend-svelte`, dan
`hkm/wms/wms-svelte` (23 sesi, 4 rantai refaktor, 53 unit, 16 temuan audit semuanya `FIXED`). Rantainya sendiri bersih:
`verify_scope` tidak pernah `FAIL` dan keempat review penutup `PASS` di ronde pertama. Yang diperbaiki di sini adalah
friksi di sekitarnya. Basis kode: commit `55c3424` (frontend 0.26.0).

## Temuan dan keputusan

Butir bertanda **(user)** diputuskan user lewat tanya-jawab 2026-12-25; sisanya keputusan pengerjaan.

### Tahap 1 — cacat skrip, siklus hidup taskdir, dan hal kecil

- **V1 — Check C menagih AC pada test yang belum ditulis.** Berkas test ber-aksi `MODIFY` sudah ada di disk, jadi brief
  `READY` dituntut sudah menyebut nomor AC. Keempat rantai tertahan di sini.
  → Brief `READY` yang punya berkas test dianggap memikul; tagihan nomor AC berlaku sesudah brief `DONE`.
- **V2 — Check T menolak pasangan test modul rune.** `x.controller.svelte.ts` hanya menerima
  `x.controller.svelte.test.ts`. → `x.controller.test.ts` juga sah.
  Cache 0.26.0 di mesin user sudah ditambal tangan untuk V1 dan V2; tambalan itu hilang saat plugin diperbarui.
- **V3 — taskdir tuntas terbuka lagi (user: segel tuntas).** `review_is_fresh` menghitung commit apa pun di luar
  `frontenddev/` dan `.claude/` sebagai kode, sehingga commit `README.md` sesudah report membuat rantai selesai kembali
  `PENUTUP`. Di wms 21 taskdir "terbuka", termasuk dua rantai yang tuntas hari itu.
  → Kejadian baru `tuntas` di `## Riwayat Rantai`, ditulis `chain.py seal` sesudah `REPORT.md` lolos validator. Taskdir
  bersegel divonis `TUNTAS` apa pun commit sesudahnya. `chain.py reopen` membuka segel (kejadian `reopen` sesudah
  `tuntas`); `draft`, `approve`, `amend`, dan `escalate` ditolak selama segel berlaku.
- **V4 — taskdir yang selesai sebelum segel ada.** → `chain.py seal --answer "<jawaban user>"` menyegel taskdir
  ber-`REPORT.md` yang review-nya basi, asal tidak ada commit rantai `(<slug>)` pembawa kode sesudah `head` review.
- **V5 — taskdir lama menumpuk (user: perintah arsip).** → `lead/scripts/archive_taskdir.py` memindahkan taskdir pilihan
  user ke `frontenddev/docs/.arsip/`, termasuk yang `RUSAK`. Sapuan `taskdir_state.py` melewati folder itu.
- **V6 — Prettier memeriksa `frontenddev/docs/` (user: `profile` menulis).** Penanda `frontenddev/docs/.gitignore` tidak
  dibaca Prettier, jadi `lint` penutup merah. → `profile/scripts/prettier_ignore.py` menambah `/frontenddev/docs/` ke
  `.prettierignore` bila repo memakai Prettier, di-commit bersama profil. Prasyarat `task` memberi `WARN` bila baris itu
  belum ada (repo lama baru mendapatkannya saat profil dijalankan lagi).
- **V7 — reviewer ditolak `git grep` 7 kali.** `git grep` dicabut dengan sengaja di 12 J1 (`-O` menjalankan pager), jadi
  **tidak dibuka lagi**. → Pesan tolak untuk `git grep`, `grep`, dan `rg` kini menunjuk tool `Grep`.
- **V8 — placeholder positif palsu.** `` `create<Entitas>FilterSource` `` ditolak karena `entitas` kosakata slot.
  → Di dalam inline code, `<…>` yang menempel di belakang identifier adalah pola nama, bukan slot template.
- **V9 — sinkron audit gagal `upsert_document: invalid input data`.** Penyebab: server nataflow menolak tipe dokumen yang
  belum terdaftar di tabel `document_type`, dan `adhoc.review` belum pernah dipakai di server itu. Perbaikan sebenarnya
  ada di server (mendaftarkan tipe). → `sync_payload.py` menambahkan petunjuk itu beserta daftar tipe yang dikirim ke
  pesan galat. `nataflow_sync.py` tidak disentuh (byte-identik di enam plugin).

### Tahap 2 — refaktor mekanis dan aturan validator

- **V10 — refaktor mekanis dipecah puluhan unit (user: brief mekanis).** Dua rantai wms berisi 29 dan 19 unit karena
  kuota 5 berkas. → Brief ber-`mechanical: true` berkuota 20 berkas non-test. Syaratnya: seksi 4 memuat satu baris
  `- **Pola mekanis**: \`<sebelum>\` → \`<sesudah>\``, dan Check T hanya menagih test pendamping untuk berkas `CREATE`
  (berkas `MODIFY` tidak berubah perilaku dan dijaga suite yang ada lewat verifikasi penutup). `doc-reviewer` menilai
  apakah klaim mekanisnya benar. Implementor, `verify_scope`, verifikasi penutup, dan review tidak berubah.
- **V11 — pendaratan unit ditulis ulang model (user: skrip pendaratan).** Dua sesi wms menulis `unit.py` dan `land.sh`
  sendiri. → `architect/scripts/land_unit.py`: `--check` (scope dan hunk per berkas `MODIFY`, tanpa mengubah apa pun),
  lalu pendaratan (scope → format → scope → status `DONE` → `git rm`/`git add` → commit → fase berikutnya).
- **V12 — batas 7 SC vs jumlah temuan (user: boleh gabung).** Skrip sudah mengizinkan satu SC memikul beberapa ID temuan;
  prosa `task` yang melarang. → Prosa diselaraskan; `lead` menghitung temuan terhadap batas itu sebelum menawarkan
  pembagian taskdir.
- **V13 — main loop membaca kode validator di 14 sesi.** → `--rules` di `validate_briefs.py`, `validate_task.py`, dan
  `validate_audit.py` mencetak tabel aturan dari konstanta yang sama dengan pemeriksaannya, termasuk format baris drift.

### Tahap 3 — profil dan `arch-review`

- **V14 — `PROFIL BASI` tidak menyala (user: tetap REFRESH, perbaiki deteksinya).** Profil wms menulis "33 fitur", di
  disk 40. → Jumlah yang ditulis profil dibandingkan dengan jumlah di disk, dan bukti `path#simbol` yang simbolnya hilang
  ikut dilaporkan.
- **V15 — `/init` dijalankan sesudah tiap profil (user: profil menawarkan).** → `profile` Phase 7 menyajikan usulan
  suntingan `CLAUDE.md` dan menerapkannya hanya sesudah user setuju, dalam commit terpisah.
- **V16 — ketidakseragaman antar fitur tidak terlihat (user: dimensi ke-6).** Audit dashboard bersih, lalu diskusi manual
  menemukan controller daftar yang sama di tiga fitur dengan lima perilaku berbeda. → Dimensi `consistency`: skrip
  menormalkan nama fitur, mengelompokkan berkas selayer yang mirip, dan melaporkan baris mayoritas yang tidak ada di
  sebagian anggota serta fitur tanpa lapisan mayoritas.
- **V17 — alias `#lib` tidak dikenali.** 127 dari 204 impor nocan tak terselesaikan. → `imports` di `package.json` dibaca.
- **V18 — kandidat yang belum dibuka tercampur dengan yang gugur.** → Seksi `## Kandidat Belum Dibuka` di template.
- **V19 — sisa template tidak tertangkap.** → Kandidat `Berkas tanpa pengimpor`.

## Blast radius

| Area | Berkas | Tahap | Pemakai lain yang diperiksa |
|---|---|---|---|
| Validator brief | `plan/scripts/validate_briefs.py` | 1, 2 | `chain.py draft/approve`, prasyarat `architect` Check 4, `plan` |
| Riwayat dan segel | `_common/precondition_lib.py` (`HISTORY_KINDS`, `sealed_event`, placeholder, Prettier) | 1 | semua gerbang membaca Riwayat lewat `read_history`; jenis baru hanya ditambah |
| Ledger | `_common/chain.py` (`seal`, penolakan saat bersegel) | 1 | `review_round.py`, `task`, `contract`, `plan`, `architect` |
| Keadaan taskdir | `lead/scripts/taskdir_state.py`, `architect/scripts/check_preconditions.py` | 1 | `sync_payload.py` membaca `state` (`TUNTAS` → `done`) |
| Skrip baru | `lead/scripts/archive_taskdir.py`, `profile/scripts/prettier_ignore.py`, `architect/scripts/land_unit.py` | 1, 2 | `tests/test_smoke.py` `CASES` |
| Pagar | `hooks/guard_bash.py` (pesan tolak saja) | 1 | allowlist tidak berubah |
| Sinkron | `_common/sync_payload.py` (pesan galat) | 1 | — |
| Validator lain | `task/scripts/validate_task.py`, `review/scripts/validate_audit.py`, `task/scripts/check_preconditions.py` | 1, 2 | `chain.py root/amend`, `review`, `architect` Phase 4 |
| Pengukur | `arch-review/scripts/measure_structure.py` | 3 | hanya `arch-review`; kunci `--json` lama tetap |
| Prosa | `SKILL.md` `architect`, `report`, `lead`, `task`, `plan`, `profile`, `arch-review`; `execution-protocol.md`, `brief-template.md`, `structure-dimensions.md`, `arch-template.md`, `layer-patterns.md`, `agents/doc-reviewer.md`, `agents/code-reviewer.md` | 1–3 | lint R (path di prosa) |
| Dokumen | `README.md` plugin, `flow/frontend.md`, `CLAUDE.md` | 1–3 | — |

**Diperiksa dan tidak disentuh:**

- `verify_scope.py`, `run_verification.py`, `docs_git.py`, `detect.py`, `migrate_profile.py`: byte-identik dengan
  `backend`; mengubahnya menuntut rilis backend.
- `nataflow_sync.py`, `nataflow_client.py`: byte-identik di enam plugin.
- `review_is_fresh` dan `carries_code`: tetap dipakai rantai yang belum bersegel (prasyarat `report` Check 3, `architect`
  Check 4). Yang berubah hanya urutan vonis: segel dibaca lebih dulu.
- `validate_report.py`, `validate_review.py`, `review_round.py`, `journey.py`: tidak membaca jenis kejadian Riwayat.
- Plugin `backend`: tidak punya `chain.py` maupun Riwayat; segel dan arsip tidak dibawa ke sana di langkah ini.
- Audit lama berdimensi lima tetap sah: `validate_audit.py` tidak memeriksa nama maupun jumlah dimensi.

**Kompatibilitas:** `TASK.md` berkejadian `tuntas` terbaca `RUSAK` oleh frontend ≤ 0.26.0 (jenis kejadian tak dikenal).
Itu hanya terjadi bila plugin diturunkan versinya.

## Tahap

1. V1–V9, satu commit. 2. V10–V13, satu commit. 3. V14–V19, satu commit. 4. Rilis 0.27.0.
Tiap tahap: skrip, tes regresi `@pytest.mark.regression("47 V<n>")`, prosa, `uvx pytest`, `python3 scripts/lint_plugins.py`.

## Hasil

**Status (2026-12-25):** ketiga tahap dikerjakan di branch `feat/frontend-047-lapangan-2612-25`, satu commit per tahap,
lalu rilis frontend 0.27.0. Suite sesudah tahap 3: 3760 lulus, 5 dilewati; lint 0 FAIL, 0 WARN. Belum push, belum PR,
belum diuji di lapangan.

Tes regresi: `tests/frontend/test_47_lapangan.py` (V1–V9), `test_47_mekanis.py` (V10–V13), `test_47_arch.py` (V14–V19).

Yang diputuskan saat mengerjakan, di luar keputusan user:

- **`git grep` reviewer tidak dibuka lagi (V7).** Larangannya sengaja (12 J1: `-O` menjalankan pager). Yang berubah
  hanya pesan tolaknya, yang kini menyebut tool `Grep`.
- **Check T pada brief mekanis hanya menagih berkas `CREATE` (V10).** Substitusi berulang tidak melahirkan logika baru
  untuk diuji; berkas baru tetap wajib ber-test.
- **Galat sinkron `upsert_document: invalid input data` (V8)** berasal dari server nataflow yang menolak tipe dokumen
  yang belum terdaftar. Plugin hanya menambah petunjuk di pesan galat; pendaftaran tipenya kerja di sisi server.
- **Ambang dimensi 6 (V16).** Dua berkas selayer satu pola pada ≥ 60% baris sama; kelompok tiga fitur ke atas selalu
  dilaporkan, kelompok dua fitur hanya bila ≥ 80%. Baris "milik mayoritas" = dimiliki semua anggota kecuali satu (atau
  seperlima pada kelompok besar). Kelompok dibentuk berantai, jadi anggota di ujungnya bisa berperan lain; katalog
  menyebutnya sebagai bukan temuan.
- **`CLAUDE.md` yang belum ada tidak dibuat `profile` (V15)**; laporan hanya menyebut `/init`.

Uji pada repo lapangan (hanya membaca): alias `#lib` nocan `frontend-svelte` turun dari 127 impor tak terselesaikan
menjadi 0 (V17). Pada keadaan `dashboard` saat audit (`6568a4d`), dimensi 6 mengelompokkan tiga controller daftar (90%
sama) dan tiga controller detail (81%), dan menyebut `price-group-list` tanpa penanganan halaman di luar rentang —
kasus yang waktu itu baru ditemukan lewat diskusi manual. `wms-svelte` (822 berkas) terukur dalam ±2 detik: 24 kelompok,
51 penyimpang, 4 lapisan absen yang semuanya pengecualian tercatat di profil.

Belum dikerjakan: uji lapangan rantai penuh 0.27.0 (segel dan arsip pada taskdir lama, brief mekanis, audit enam
dimensi), dan pendaftaran tipe dokumen di server nataflow.
