# Langkah 48 — backend: BRD dihapus, PRD dipersempit (D1–D10)

Sumber: keputusan user (2026-12-25) sesudah plugin fullstack (Langkah 44) dinyatakan terbukti di lapangan. Lanjutan
44 F1 ("fullstack dulu, BRD/PRD belakangan").

## Tujuan

- `BRD.md` tidak lagi terbit: skill `business-analysis`, agent `brd-reviewer`, dan hop `BRD` dicabut.
- `PRD.md` hanya terbit untuk perubahan yang benar-benar membutuhkannya, dan tidak merundingkan ulang kontrak yang
  sudah disetujui di tiket atau kontrak fullstack.

## Fakta awal

Diukur dari 566 `TASK.md` ber-`chain` di taskdir mesin ini (2609–2612, didominasi repo hkm):

| Bulan | `BRD_PRD_BRIEF` | `PRD_BRIEF` | `BRIEF` |
|---|---|---|---|
| 2609 | 10 | 66 | 18 |
| 2610 | 0 | 89 | 25 |
| 2611 | 0 | 112 | 64 |
| 2612 | 1 | 47 | 134 |

- BRD: 11 rantai (2%), tidak satu pun ber-`ticket_source`. Kesebelasnya berledger penuh, jadi tidak ada rantai
  ber-BRD yang masih berjalan.
- PRD Desember: 47 rantai — 28 `BREAKING` (27 dari `backend:ticket`), 19 `MAJOR` (14 dari `backend:ticket`, 5 tanpa
  tiket). 19 rantai `PRD_BRIEF` di disk belum ber-`REPORT.md`: jalur PRD yang sedang berjalan tidak boleh patah.
- Aturan B4 (tiket cepat menahan PRD) dan 44 F8 (kontrak fullstack menahan PRD) hanya prosa: tidak ada skrip yang
  menagihnya. Skrip hanya menagih pasangan `(risk, chain)`, hop ledger, dan materai approval.
- Rancangan internal (peta dampak 16 dimensi, urutan deploy) tidak ada di `CONTRACT.md` fullstack; 44 F8 sengaja
  menyisakan `risk: BREAKING` untuk PRD.

## Keputusan

- **D1 — BRD dicabut utuh.** Hilang: `skills/business-analysis/`, `agents/brd-reviewer.md`, `validate_doc.py --kind
  brd`, `doc_seal.py approve --doc BRD`, hop `BRD`, chain `BRD_PRD_BRIEF`, tipe cermin `brd`.
- **D2 — sumbu bisnis menjadi gerbang henti.** Lima butir bagian 1.1 `chain-rules.md` tetap dinilai, tetapi hasilnya
  bukan lagi hop. Butir aktif → satu `AskUserQuestion` di Fase 1 `analyst` (paling banyak empat pertanyaan, tiap opsi
  aturan konkret ditambah opsi *belum bisa diputuskan*). Semua terjawab konkret → jawabannya ikut `clarification` ke
  `task`, yang menulisnya di `## Description` berlabel `Keputusan user:`; rantai lanjut. Ada yang tidak terjawab, atau
  butir aktifnya lebih dari empat → vonis `BUTUH_TIKET_ANALYST` sebelum `TASK.md` ditulis; gerbang mengarahkan ke
  `analyst:intake`.
- **D3 — sumbu kontrak butir 2 dipersempit.** Butir 2 aktif hanya untuk delta kontrak (endpoint, DTO, field, transisi
  status, validasi lintas-field, permission) yang **tidak tertulis konkret di sumber tersepakati**. Sumber
  tersepakati: kartu `backend:ticket` (`## Perubahan`, apa pun jenis `## Dampak Kontrak`-nya) dan salinan kontrak
  fullstack (44 F8, tetap). Butir 1 (`risk: BREAKING`) dan butir 3 (permukaan tanpa bukti) tidak berubah. Tiket
  `analyst/tickets/` tetap bukan sumber kontrak: kartunya non-teknis.
- **D4 — tiket cepat memikul delta kontraknya.** `## Perubahan` kartu `backend:ticket` menulis konkret tiap endpoint
  (method, path), field (nama, tipe, wajib/opsional), transisi status (dari → ke, pemicu, syarat), validasi
  lintas-field (aturan dan galatnya), dan permission (peran per endpoint) yang berubah. Yang tertulis dihitung
  disepakati lewat approval tiket.
- **D5 — pemicu eskalasi `plan` mengikuti D3.** `entry-rules.md` 1A: pemicu 1–4 tidak aktif untuk delta yang tertulis
  di kartu tiket cepat (dulu hanya pemicu 1 pada tiket `aditif`). Pemicu 5 dan delta di luar kartu berlaku biasa.
- **D6 — PRD berdiri tanpa BRD.** `source_brd`, `BR-DISANGGAH:`, cakupan `BR-{n}`/`EC-{n}` (P1, P2), dan eskalasi
  `PRD_BRIEF → BRD_PRD_BRIEF` dicabut. Kolom `Dasar` bernilai `TAC-{n}`/`TBR-{n}` tiket sumber, baris sumber tersepakati, atau `keputusan
  teknis murni — <alasan>`. Aturan bisnis yang belum disepakati dan muncul saat PRD disusun menahan hop dan pulang
  sebagai `BUTUH_TIKET_ANALYST`.
- **D7 — PRD tidak merundingkan ulang sumber tersepakati.** Hop `PRD` menerima `ticket_source`. Endpoint, field,
  galat, dan aturan yang tertulis di kartu tiket cepat atau salinan kontrak disalin persis ke PRD dengan `Dasar`
  menunjuk baris sumbernya; `system-analysis` tidak menanyakannya ulang dan `prd-reviewer` menagih kesamaannya. Kerja
  PRD pada rantai bertiket menyusut ke yang tidak ada di sumber: lifecycle rinci, peta dampak, migrasi dan urutan
  deploy. Sembilan seksi PRD tidak berubah: itu kontrak baca `plan` dan `validate_doc.py`.
- **D8 — gerbang akhir 11 predikat.** Predikat C, H, H2, dan J `analyst` Fase 6 dicabut; huruf predikat lain tidak
  digeser. Vonis menjadi `READY_FOR_IMPLEMENTATION (11/11)`.
- **D9 — taskdir lama tetap terbaca.** `chain: BRD_PRD_BRIEF` dibaca sebagai `PRD_BRIEF` (alias baca di
  `precondition_lib.py`, tidak pernah ditulis). Baris ledger `BRD`, `BRD.md` di disk, dan kunci `…:BRD` di
  `## Counters` diabaikan, tidak ditolak. Tanpa langkah migrasi tangan.
- **D10 — yang tidak dipindah.** Sapuan lima kategori kasus batas (`EC-{n}`) dan metrik bisnis ber-baseline
  (`BM-{n}`) hilang bersama BRD. Tidak dipindah ke `analyst:elicit` di langkah ini.

## Blast radius

Dipetakan sebelum eksekusi (pencarian `BRD`, `business-analysis`, `brd-reviewer`, `BR-DISANGGAH`, `source_brd`,
`15/15` di luar `issues/`).

**Dihapus**

- `src/plugins/backend/skills/business-analysis/` (SKILL, 2 dispatcher, 1 reference, 1 templat, 1 skrip).
- `src/plugins/backend/agents/brd-reviewer.md`.
- `tests/backend/test_business_analysis_preconditions.py`.

**Skrip backend**

| Berkas | Perubahan |
|---|---|
| `_common/precondition_lib.py` | `VALID_CHAINS` dua nilai; `LEGACY_CHAINS` + `parse_chain` (D9) |
| `_common/validate_doc.py` | `--kind brd`, `run_brd`, konstanta BRD dicabut; `RISK_CHAINS`/`CHAIN_HOPS`/lane dua chain; PRD: P1/P2 dicabut, `source_brd` tidak wajib, anggaran Open questions tanpa `BR-DISANGGAH` |
| `_common/doc_seal.py` | `DOC_HOPS` hanya `PRD`; regex ledger tidak lagi mencocokkan baris `BRD`, sehingga baris lama tidak dibaca dan tidak ditimpa |
| `_common/sync_payload.py` | tipe `brd` dicabut dari `FIXED_TYPES`/`APPROVAL_DOCS` |
| `_common/journey.py` | hop `BRD` dicabut dari `HOPS` |
| `analyst/scripts/check_preconditions.py` | peta artefak dan pasangan `(risk, chain)` dua chain; `BRD.md` di disk diabaikan |
| `analyst/scripts/chain_counters.py` | `HOPS` dua hop; kunci `…:BRD` lama terbaca, tidak bisa di-bump |
| `system-analysis/scripts/check_preconditions.py` | check 1 hanya menagih chain ber-PRD; cabang BRD dicabut |
| `task/scripts/check_preconditions.py`, `plan/scripts/check_preconditions.py` | peta chain dan teks bantuan |

**Prosa backend**

| Berkas | Perubahan |
|---|---|
| `analyst/SKILL.md` | deskripsi, Fase 0–6, 11 predikat, vonis `BUTUH_TIKET_ANALYST`, guardrails, output, failure path |
| `analyst/references/chain-rules.md` | 1.1 gerbang henti (D2), 1.2 butir 2 (D3), 1.3–1.4 dua chain, 2–2.1, 3 (pemicu 3 dicabut), 4 |
| `analyst/references/rationale.md` | R1 mengikuti 11 predikat |
| `system-analysis/SKILL.md`, `templates/prd-template.md`, `references/analysis-protocol.md`, `dispatcher/*.md` | PRD tanpa BRD (D6), `ticket_source` dan sumber tersepakati (D7) |
| `agents/prd-reviewer.md`, `agents/brief-reviewer.md`, `plan/dispatcher/reviewer.md` | rujukan BRD dicabut; reviewer PRD menagih kesamaan dengan sumber tersepakati |
| `plan/SKILL.md`, `plan/references/{entry-rules,review-and-commit}.md`, `plan/templates/brief-template.md` | enum chain, 1A (D5), 1D, sebutan BRD |
| `task/SKILL.md`, `task/templates/task-template.md`, `task/references/rationale.md` | enum chain, ledger, `Keputusan user:` (D2) |
| `ticket/SKILL.md`, `ticket/templates/ticket-template.md` | isi `## Perubahan` (D4) |
| `tech-lead/SKILL.md`, `references/{decisions,gate-scope,gate-lifecycle,nataflow-sync}.md`, `dispatcher/explorer.md` | sebutan BRD, failure path `BUTUH_TIKET_ANALYST`, `(11/11)` |
| `README.md`, `MIGRATION_v0.30.1_to_v0.31.0.md` (baru) | peta skill dan agent, catatan perubahan |

**Di luar plugin backend**

- `flow/backend.md` (46 sebutan), `flow/analyst.md`, `CLAUDE.md`, `README.md` akar.
- Sebutan di `analyst` (README, `plugin.json`, `elicit/references/literasi-teknis.md`), `fullstack/README.md`,
  `quickdev/README.md`, `flow/quickdev.md`: diperiksa satu per satu; plugin yang berkasnya ikut berubah naik versi.
  Hasil: `analyst` 0.20.1 dan `fullstack` 0.4.2 (README dan satu referensi). `quickdev/README.md` (satu frasa
  "tidak butuh BRD/PRD") sengaja tidak disentuh: pengembangan quickdev dihentikan.

**Test**

- Ditulis ulang karena memakai BRD sebagai contoh: `test_08b_validate_doc.py`, `test_11_robustness.py` (H17, H23,
  H27), `test_24_doc_seal.py`, `test_system_analysis_preconditions.py`, `test_15_sync_payload.py`,
  `test_chain_consistency.py`, `test_serah_terima_32.py`, `test_plan_preconditions.py`, `test_l213_counters.py`,
  `test_analyst_preconditions.py`, `test_common_parsing.py`.
- Daftar berkas: `test_smoke.py`, `test_lapangan_2612.py`, `test_a1_ticket_source.py`, `test_render_prompt_32.py`,
  `test_explorer_balikan_31.py`, `test_26_sinkron_approve.py`, `test_journey_30.py`.
- Baru: `tests/backend/test_48_hapus_brd.py` (alias chain lama, ledger dan counters lama, `--kind brd` ditolak, PRD
  tanpa `source_brd`, prosa D2–D7 berjangkar).

## Batas yang diterima

- D3–D5 dan D7 tetap prosa, sama seperti B4 dan 44 F8 sebelumnya: skrip tidak menilai apakah delta "tertulis konkret".
- Delta kontrak `MAJOR` tanpa tiket masih menerbitkan PRD (5 rantai di Desember). Melepasnya berarti kontrak API
  sampai ke kode tanpa satu pun persetujuan user, karena brief backend lahir `READY` tanpa gerbang approval.
- D10: kasus batas dan metrik bisnis tidak punya rumah baru.

## Tahap

0. Issue ini dan baseline `uvx pytest`.
1. Skrip dan test (D1, D6 validator, D8 tidak bersentuhan skrip, D9).
2. Prosa backend (D1–D8).
3. `flow/`, README, `CLAUDE.md`, plugin lain, catatan migrasi, versi backend 0.31.0.
4. `uvx pytest`, `python3 scripts/lint_plugins.py --base origin/main`.
