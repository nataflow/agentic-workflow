---
name: system-analysis
description: Dipanggil backend:analyst pada hop PRD chain PRD_BRIEF (risk MAJOR/BREAKING) - mengunci kontrak API, state lifecycle, validasi, permission, dan impact map ke PRD.md DRAFT sebelum brief ditulis
user-invocable: false
---

## THE IRON LAW

PRD berdiri di atas akar `TASK.md` dan sumber tersepakati, bukan di atas dokumen bisnis: delta kontrak yang sudah tertulis di tiket cepat atau salinan kontrak fullstack disalin persis sumbernya, dan aturan bisnis yang belum disepakati menghentikan hop, bukan dirumuskan di sini. Ledger yang menyatakan rantainya, bukan keberadaan berkas maupun tingkat risikonya. Dilarang menyisakan `TBD`, tipe data kosong, atau endpoint tanpa tabel error di seksi PRD mana pun. Evaluasi 16 dimensi impact checklist tanpa melewati satu pun. Tiap baris breakdown wajib menamai unit perubahan beserta permukaannya — modul atau layer, bukan path berkas `src/` maupun nama kelas test, yang keduanya wewenang `plan`. Berhenti di kontrak yang menutup akar: field, endpoint, dan baris breakdown yang tak berakar pada `SC-{n}`, `TAC-{n}`/`TBR-{n}` tiket sumber, baris sumber tersepakati, atau permukaan terbukti Fase 1 dihapus, bukan dicarikan dasar. Dilarang mengubah `src/`, menjalankan migration, atau menjalankan mutasi git: `PRD.md` DRAFT diserahkan di disk sesudah self-review `prd-reviewer` lolos; dokumen taskdir tidak di-commit (Langkah 24).

## Precondition [REQUIRED]

1. Jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/system-analysis/scripts/check_preconditions.py --taskdir <taskdir> --risk-level <risk_level> --chain <chain>`.
2. `PASS` (8/8): lanjut. `FAIL`: hentikan dan rutekan butir gagal — `chain` tak terbaca atau bukan chain ber-PRD ke `backend:analyst`; taskdir tidak sah ke `tech-lead`; `.claude/profile/backenddev/index.json` absen ke `backend:profile`.

## Parameter [REQUIRED]

- `taskdir` — string — `[REQUIRED]` — direktori kerja aktif alokasi gerbang.
- `chain` — enum — `[REQUIRED]` — `PRD_BRIEF` yang dimateraikan `TASK.md`; sumber hidrasi slot `Chain` `dispatcher/reviewer.md`. Kosong → baca frontmatter `chain:` `TASK.md`; keduanya kosong → Fase 0 berhenti. `BRD_PRD_BRIEF` taskdir lama dibaca skrip sebagai `PRD_BRIEF` (48 D9).
- `risk_level` — string — `[REQUIRED]` — `BREAKING` atau `MAJOR`; penentu kedalaman analisis dampak dan plafon `risk:` hilir.
- `ticket_source` — string — default `""` — path `TICKET.md` `READY` yang diteruskan `backend:analyst`. Terisi → `TAC-{n}`/`TBR-{n}` kartunya jadi rujukan kolom `Dasar`, dan bila tiketnya sumber kontrak tersepakati (`analyst/references/chain-rules.md` bagian 1.2: kartu `backend:ticket`, atau tiket delegasi ber-`CONTRACT.md`) delta kontraknya disalin persis, tidak dirundingkan ulang (Fase 3). Dilarang disimpulkan dari isi permintaan.
- `target_module` — string — `[OPTIONAL]` — mempersempit pemetaan as-is Fase 1 ke satu modul.

## Workflow

### Fase 0 — Penguncian Acuan Hulu

1. Rutekan menurut `chain`, bukan menurut `risk_level`:

| Kondisi | Aksi |
|---|---|
| `chain: PRD_BRIEF` | Lanjut pada `risk_level` `MAJOR` maupun `BREAKING` |
| `chain: BRIEF` | Hentikan; chain ini tidak ber-PRD — salah rute. Kembalikan ke `backend:analyst` |
| `BRD.md` ada di disk (taskdir sebelum 48) | Bukan dokumen rantai: tidak ditagih, tidak dinilai, dan bukan batas atas PRD. `BR-{n}`-nya yang `APPROVED` sah dirujuk sebagai baris sumber tersepakati di kolom `Dasar` |
| `chain` kosong dan `TASK.md` tanpa `chain:` | Hentikan; minta `backend:analyst` meneruskannya. Dilarang menyimpulkan rantai dari keberadaan berkas |
| `risk_level` kosong atau di luar `BREAKING`/`MAJOR` | Hentikan; minta pemanggil menetapkannya, dilarang menebak |

2. Serap `{taskdir}/TASK.md` bila ada: `## Success Criteria` dan `## Out of Scope` jadi batas atas PRD, tiap `AC-{n}` menyebut `SC-{n}` sumbernya di kolom `Akar`, dan kontrak yang menyentuh `## Out of Scope` mana pun dikembalikan ke `backend:analyst` sebagai permintaan amandemen akar (kanalnya bagian 5 `analyst/references/chain-rules.md`). Dilarang menembus langsung ke gerbang maupun membuang kontraknya sendiri. Absen: catat `akar absen` di laporan.

### Fase 1 — Pemetaan Kode Aktual (As-Is)

Jalankan bagian A `references/analysis-protocol.md` utuh: **Tahap 0 panen laci `{taskdir}/.explore/gate-*.md`**, kuota sapuan, predikat dispatch `code-explorer`, empat permukaan wajib, dan blast-sweep lima dimensi rawan bocor. Dispatch Profil S hanya untuk permukaan yang belum tertutup laporan gerbang, dan simbol yang letaknya sudah dibuktikan laporan gerbang berangkat **mode delta** (slot `{laporan_gerbang}`, 32 E1); membuktikan ulang fakta yang sudah dibuktikan gerbang membayar dua dispatch berkedalaman `menyeluruh` untuk satu hasil. `code-explorer` didispatch langsung lewat `dispatcher/explorer-surface.md` (Profil S) di fase ini dan `dispatcher/explorer-blast.md` (Profil B) sebelum Fase 4 — tanpa skill pembungkus. **Profil B menunggu Profil S**: blast berangkat hanya sesudah amplop seluruh dispatch Profil S kembali, tidak dalam satu pesan dengannya (`Async agent launched` bukan balikan), supaya Tahap 0 blast memanen laporan Profil S. Petakan tiap balikan lewat `### Penanganan Balikan` template itu. Laporkan tiap temuan berbukti `file:line` beserta jalur perolehannya (`code-explorer <slug>` atau fast-path `<n>/3`), dan tandai permukaan yang tak ditemukan.

### Fase 2 — Klarifikasi & Penguncian Kontrak

Lompati ke Fase 3 bila keempat pilar sudah konkret dari kode dan sumber tersepakati tanpa satu pun `TBD`. Pilar belum konkret: panggil `AskUserQuestion` 1–3 pertanyaan dalam satu giliran, sertakan konsekuensi teknis dan blast radius tiap opsi. Dilarang menanyakan hal yang sudah terbukti di Fase 1, dan dilarang menanyakan ulang endpoint, field, transisi status, validasi lintas-field, atau permission yang sudah tertulis konkret di sumber kontrak tersepakati `ticket_source` — itu sudah disetujui user (48 D7).

**Pilar bisnis bukan bahan fase ini.** Pertanyaan yang jawabannya menetapkan aturan bisnis — kuota, batas waktu, hak persetujuan, siapa boleh apa atas dasar kebijakan, bukan atas dasar teknis — dan tidak terjawab kode, akar, maupun `ticket_source` menghentikan hop: `## Failure path` butir 6. Dilarang menanyakannya di sini lalu menuliskan jawabannya sebagai kontrak.

### Fase 3 — Penguncian 4 Pilar Kontrak Mutlak

Kunci empat pilar sampai nol kolom kosong, kolomnya persis `templates/prd-template.md`: **API contract** (method + path, field beserta tipe dan validasi per field menurut `## API surface` adapter, response sukses, tabel error), **status lifecycle**, **validation policy** termasuk urutan evaluasi saat kegagalan input bersamaan, dan **permission & scope** dengan boundary scoping terbukti dari filter security.

**Sumber tersepakati disalin, tidak dirundingkan ulang (48 D7).** `ticket_source` menunjuk sumber kontrak tersepakati → tiap endpoint, field, transisi status, validasi lintas-field, dan permission yang tertulis konkret di `## Perubahan` kartu tiket cepat, atau di `## Endpoint`/`## Aturan` salinan `CONTRACT.md`, masuk tabel PRD **persis sumbernya** — nama, tipe, sifat wajib/opsional, method, path, peran — dengan kolom `Dasar` menunjuk baris sumbernya. Yang dikerjakan PRD di atasnya hanya yang tidak ada di sumber: tabel error berliteral, urutan evaluasi validasi, lifecycle lengkap, migrasi, dan impact map. Sumber yang ternyata bertentangan dengan kode Fase 1 atau tidak dapat dipenuhi → hentikan, kembalikan ke `backend:analyst`; dilarang memperbaikinya diam-diam di PRD.

Dua kolom punya jalur perolehan yang ditetapkan dan dilarang ditempuh dengan cara lain. Kolom `Pesan` tabel `## Error` disalin apa adanya dari `### Error Surface` laporan Profil S — skill ini tidak membaca berkas sumber. Tipe kolom, nullability, constraint, dan index yang tidak terbukti dari berkas migrasi maupun definisi entity diambil lewat pembacaan skema read-only berkuota di bagian A `references/analysis-protocol.md`. Keduanya yang tidak tertutup mendarat di `## Open questions` sebagai asumsi berlabel `sementara dipakai:`, bukan diisi tebakan.

**Uji kecukupan kontrak.** Tiap field, nilai enum, aturan validasi, baris permission, dan baris tabel error berakar pada `SC-{n}`, `TAC-{n}`/`TBR-{n}` tiket sumber, baris sumber tersepakati, atau permukaan terbukti Fase 1. Yang tak berakar pada satu pun dihapus dari tabelnya, bukan dicarikan dasar susulan.

### Fase 4 — Sapuan Analisis Dampak (16 Dimensi)

Vonis 16 dimensi bagian B `references/analysis-protocol.md` ke tabel `## Impact map` menurut aturan pengisian di bagian itu, lalu rinci migrasi dan backfill di `## Migration requirements` lengkap dengan rollback plan bila migrasi gagal di tengah deployment.

### Fase 5 — Dekomposisi Tugas & Acceptance Criteria

Isi `## Task breakdown` dan `## Acceptance criteria` menurut `## Authoring rules` template. Breakdown berhenti pada **unit perubahan dan permukaannya** — modul, layer, atau berkas migrasi menurut `## Layer taxonomy` adapter — satu baris per unit terisolasi (migrasi skema, mirrored path async, dan konfigurasi masing-masing satu baris), dengan dependensi membentuk DAG satu arah. Dilarang menetapkan path berkas `src/` konkret, urutan berkas, maupun nama kelas test: pemilihan berkas beserta penamaannya adalah wewenang tunggal `plan`, dan menetapkannya di sini menjadikan dua dokumen berwenang atas hal yang sama. Tiap endpoint dan baris tabel error punya AC Given/When/Then dengan kolom `Cara verifikasi` bernilai `test otomatis` atau `QA manual: <langkah konkret>`, berkolom `Dasar` dan `Akar` terpisah. Baris breakdown berhenti di unit yang menutup kontrak Fase 3 dan dimensi `## Impact map` bervonis `terdampak`; pemecahan unit sah hanya bila permukaannya memang berbeda.

### Fase 6 — Penulisan Artefak PRD.md

Tulis tepat satu `{taskdir}/PRD.md` menurut `templates/prd-template.md` beserta `## Authoring rules`-nya; tulis ulang utuh bila sudah ada. Frontmatter wajib: `title` dan `status: DRAFT`.

### Fase 7 — Koreksi Fakta Pra-Commit

Ini **konfirmasi fakta, bukan gerbang keputusan**. Keputusan lingkup atas PRD diambil sekali saja, di gerbang dokumen `backend:analyst` Fase 4.

Fase ini berdiri **sesudah** PRD ditulis, bukan sebelumnya. Ditempatkan sebelum penulisan, ia tidak punya apa pun untuk ditahan: PRD belum ada, koreksi user tidak punya sasaran, dan satu-satunya cara melanjutkan adalah menulis PRD lebih dulu lalu menyajikan faktanya sebagai formalitas. Ditempatkan di sini, ia menahan sesuatu yang nyata — serah terima draft.

1. Sajikan fakta yang sudah dibekukan di PRD: nama dan tipe tiap field kontrak, nilai enum status, ambang tiap aturan validasi, nama role/permission, literal tiap pesan error, dan `file:baris` tiap permukaan hasil Fase 1. Tandai mana yang bersumber kode, mana dari pembacaan skema, dan mana yang masih asumsi `## Open questions`.
2. Minta koreksi atas fakta yang salah. Dilarang menyajikan ringkasan eksekutif, menawarkan opsi lingkup, atau menanyakan setuju-tidaknya user atas dokumen — ketiganya milik gerbang dokumen `analyst`.
3. **Penahanan.** Koreksi yang turun → perbaiki PRD atas fakta terkoreksi (ulangi Fase 6 pada seksi terdampak), lalu sajikan ulang fakta yang berubah saja. Fase 8 tidak berangkat dan draft tidak diserahkan sampai tiap koreksi mendarat di berkas. Nol koreksi → lanjut ke Fase 8.

### Fase 8 — Self-Review & Serah Terima Draft

1. **Self-test mekanis**: sebelum butir 2 berangkat, jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/validate_doc.py --kind prd --taskdir <taskdir>`. `FAIL` → perbaiki seluruh pelanggaran satu keluaran, lalu jalankan sekali lagi. Butir `MANUAL` (P4, P10b, P11) dinilai sendiri memakai `## Self-test pra-reviewer` `templates/prd-template.md`.
2. **Self-review**: sebelum tiap ronde, jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/analyst/scripts/chain_counters.py --taskdir <taskdir> --bump review_round:PRD`; `FAIL` → plafon ronde habis, jalankan `## Failure path` butir 2. Lalu render `dispatcher/reviewer.md` lewat `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/render_prompt.py` ke `{taskdir}/.explore/prompt/prd-review-r<ronde>.md` dengan slot `taskdir`, `chain`, dan `ronde` (nilai dari keluaran `--bump`), panggil `prd-reviewer`. Tulis balikan `## PRD Review` apa adanya ke `{taskdir}/.explore/review/prd.md` seketika, sebelum satu suntingan pun — menimpa ronde sebelumnya, direktorinya dibuat bila belum ada. Lalu perbaiki isunya; pertahankan `DRAFT` dan jangan serahkan selama isu kritis terbuka. Gagal: `## Failure path` butir 2.
3. **Serah terima draft**, bukan approval. `Approved`: draft siap diserahkan ke `analyst` apa adanya di disk, tanpa commit. Selain itu laporkan PRD tertahan.
4. Sajikan `## Output [REQUIRED]` **tanpa mencetak ulang blok `## PRD Review`** — `analyst` membacanya dari `{taskdir}/.explore/review/prd.md` — lalu kembalikan rute ke `backend:analyst`. Dilarang meminta persetujuan user: approval dan penulisan `status: APPROVED` adalah wewenang tunggal `analyst` di gerbang dokumennya.

## Guardrails

- **ATURAN BISNIS**: dilarang merumuskan aturan bisnis baru sendiri, menanyakannya di Fase 2, atau menitipkannya sebagai asumsi `sementara dipakai:` — pada `risk_level` mana pun. Aturan bisnis yang belum disepakati menghentikan hop (`## Failure path` butir 6).
- **SUMBER TERSEPAKATI TIDAK DIRUNDINGKAN ULANG**: dilarang mengganti nama, tipe, sifat wajib/opsional, method, path, atau peran yang tertulis di sumber kontrak tersepakati `ticket_source`, dan dilarang menanyakan ulang keputusannya ke user. Selisih antara PRD dan sumbernya adalah cacat PRD, bukan pembaruan kontrak.
- **NOL MUTASI GIT**: skill ini tidak men-stage dan tidak meng-commit apa pun; `PRD.md` hanya di disk. Dilarang `status: APPROVED`, `git add`, `commit`, `push`, `merge`, `rebase`, pindah branch (wewenang gerbang). Draft diserahkan tanpa menunggu persetujuan user.
- **NOL PERMINTAAN APPROVAL**: persetujuan user atas PRD dan penulisan `status: APPROVED` adalah wewenang tunggal `backend:analyst` (`analyst/references/chain-rules.md` bagian 4). Dilarang menanyakannya dalam bentuk apa pun.
- **NOL PENETAPAN BERKAS**: dilarang menulis path berkas `src/` konkret, urutan berkas, atau nama kelas test di `## Task breakdown` maupun `## Acceptance criteria`. PRD mengunci kontrak dan permukaan; pemilihan berkas beserta penamaannya milik `plan`.
- **SKEMA DIBACA READ-ONLY & BERKUOTA**: pembacaan skema database sah hanya di bawah batas bagian A `references/analysis-protocol.md` — introspeksi dan agregat saja, nol DML dan nol DDL, terbatas pada permukaan Fase 1, maksimal 5 panggilan per taskdir, dan tiap fakta hasilnya memikul penanda sumbernya. Dilarang menjalankan migrasi, menyentuh tabel di luar permukaan, atau memakai jalur ini untuk fakta yang sebenarnya terbaca dari berkas migrasi maupun definisi entity.
- **CUKUP ITU BERHENTI**: PRD mengunci kontrak yang dituntut akar, bukan kontrak yang ideal. Dilarang menambah field, endpoint, nilai enum, tabel, index, atau migrasi yang tak satu pun `SC-{n}`, `TAC-{n}`/`TBR-{n}`, baris sumber tersepakati, maupun permukaan Fase 1 tuntut lalu mengisi kolom `Dasar`-nya dengan rujukan terdekat yang kebetulan bersinggungan; memakai vonis `terdampak` sebagai izin merancang ulang modul yang disentuhnya — ia menuntut dampaknya mendarat di satu baris breakdown, bukan modulnya ikut digarap; dan memecah `## Task breakdown` lebih halus daripada permukaan yang benar-benar berbeda.
- **VERDICT DITERUSKAN UTUH**: blok `## PRD Review` dari `prd-reviewer` ditulis apa adanya ke `{taskdir}/.explore/review/prd.md` tiap ronde, bukan dicetak di chat, tanpa parafrase maupun penyaringan. `analyst` memakainya sebagai predikat masuk gerbang dokumen.
- **DISPATCH RESMI**: `prd-reviewer` via `dispatcher/reviewer.md`, `code-explorer` via `dispatcher/explorer-surface.md` (Profil S) dan `dispatcher/explorer-blast.md` (Profil B); keduanya didispatch langsung, tanpa skill pembungkus. Prompt subagent hanya hasil `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/render_prompt.py` atas template itu, dikirim sebagai kalimat rujukan berkas (32 T1). Dilarang prompt di luar kedua template itu, mengubah `Kedalaman` explorer dari `menyeluruh`, mencampur Profil S dan Profil B dalam satu prompt, memberangkatkan Profil B sebelum amplop seluruh Profil S kembali, menyapu sendiri permukaan yang harus didispatch, masuk ronde self-review ke-3, atau dispatch ulang atas `ADVISORY`/tanpa `previous_report`.
- **RATIONALIZATION PREVENTION**: dilarang mengisi kolom `Pesan` tabel `## Error` dengan parafrase atau terjemahan alih-alih literal `### Error Surface`, menuliskan tipe kolom atau daftar index yang tidak pernah dibaca dari kode maupun skema, mengasumsikan scoping tenant aman tanpa bukti filter security, memvonis dimensi `Tidak terdampak` di atas baris `### Blast Map` berstatus `belum disisir`, di atas baris yang kolom `Disisir`-nya nol atau kosong, di atas dimensi yang tidak muncul di tabel itu, atau di atas `### Gaps` explorer yang berbunyi "belum disisir", memvonis dimensi 11 `tidak relevan` tanpa menyebut jumlah berkas test yang disisir, mengunci tabel kontrak Fase 3 di atas balikan `confidence: medium` tanpa konfirmasi Fase 2, mengubah urutan sembilan seksi PRD, melewati penahanan koreksi Fase 7 atau menyerahkan PRD yang koreksinya belum mendarat, menganggap keheningan sebagai persetujuan, atau mengarang verdict `Approved`.

## Output [REQUIRED]

Artefak `{taskdir}/PRD.md` (DRAFT) mengikuti `templates/prd-template.md`. Verdict `Approved` dan Open Qs 0 → tutup satu baris tanpa blok: `### SYSTEM ANALYSIS SUMMARY — PRD.md DRAFT · <n> endpoint terkunci · <n> langkah breakdown · Open Qs 0 · Self-review Approved · review <taskdir>/.explore/review/prd.md`. Selain itu, sajikan:

```markdown
### SYSTEM ANALYSIS SUMMARY — TERTAHAN
- **Artefak** : backenddev/docs/<taskdir>/PRD.md (DRAFT) · tertahan (<alasan>)
- **Self-review**: tidak tuntas (<alasan>) · backenddev/docs/<taskdir>/.explore/review/prd.md
- **Open Qs** : <n> tersisa — <pertanyaan yang menahan>
- **Aturan bisnis**: <aturan yang belum disepakati dan menahan hop (`## Failure path` butir 6)> | —
- **Explorasi**: Profil S <n> · Profil B <n> · <permukaan tak tertutup> | —
```

Ada penyimpangan eksplorasi pada bentuk satu baris → tambahkan ` · Explorasi: <penyimpangan>` di ujung baris.

Kedua bentuk merujuk blok `## PRD Review` `prd-reviewer` lewat path berkasnya, bukan melampirkannya: blok utuh hidup di `{taskdir}/.explore/review/prd.md`, dan predikat masuk gerbang dokumen serta predikat D `analyst` membacanya dari sana — dilarang mencetaknya di chat maupun memparafrasenya. Kontrak endpoint, lifecycle status, permission boundary, migrasi, dan impact map hidup di `PRD.md`.

**Serah-terima.** `Kembali ke backend:analyst`; `plan` menunggu `analyst` menulis `status: APPROVED`.

## Failure path

| # | Pemicu | Penanganan |
|---|---|---|
| 1 | `chain` bukan `PRD_BRIEF`, atau sumber kontrak tersepakati `ticket_source` bertentangan dengan kode Fase 1 | Hentikan; kembalikan ke `backend:analyst` beserta selisihnya. Dilarang menulis PRD di atas chain tak ber-PRD maupun mengoreksi sumber di dalam PRD |
| 2 | `prd-reviewer` gagal atau balikan rusak | Ulangi maks sekali; tetap gagal: serahkan PRD apa adanya, tandai self-review tak tuntas |
| 3 | `Write` atas `PRD.md` gagal (izin, disk penuh) | Pertahankan hop, sertakan galat mentah, serahkan ke gerbang. Dilarang menulis draft di luar taskdir |
| 4 | Simbol hasil Fase 1 berubah saat Fase 6 | Ulangi Fase 1 untuk simbol terdampak; dilarang menambal kontrak di atas bukti basi |
| 5 | Risk `MAJOR` tapi Fase 3 menemukan perubahan field wajib atau transisi status terekspos | Hentikan, kembalikan ke `backend:analyst` menyebut **pemicu eskalasi nomor 4** (kenaikan `risk` ke `BREAKING` tanpa transisi chain); dilarang menaikkan risk atau chain sendiri |
| 6 | Fase 2 menemukan pilar bisnis yang tak terjawab kode, akar, maupun `ticket_source` | Hentikan dengan `PRD.md` apa adanya (`DRAFT` atau belum ditulis), kembalikan ke `backend:analyst` menyebut **pemicu nomor 3** (sumbu bisnis ternyata aktif) beserta aturan atau pertanyaan konkretnya — `analyst` menutup rantai `BUTUH_TIKET_ANALYST`; dilarang merumuskan aturan bisnisnya sendiri di PRD |
| 7 | Balikan `code-explorer` tetap `confidence: low` sesudah satu kali pertajaman, atau payload kosong/rusak dua kali | Turun ke sapuan manual di sisa kuota Fase 1, tandai permukaan yang tak tertutup, dan laporkan penyimpangannya pada baris `Explorasi` `## Output`. Dilarang mengunci pilar kontrak Fase 3 di atas permukaan yang belum tertutup |

## STYLE

- Fase bernomor dan kalimat imperatif aktif, tanpa konstruksi WHEN/THEN.
- Berprinsip "Yang ditulis = Keputusan saat ini" tanpa memori temporal; istilah domain teknis tetap bahasa aslinya.
