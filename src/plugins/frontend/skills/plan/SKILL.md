---
name: plan
description: Dipanggil frontend:lead sesudah hop CONTRACT tercentang di ledger, atau langsung pada lane HOTFIX_MINOR, atau sesudah hop BRIEF dibuka ulang - memecah kerja jadi brief READY atomik dengan rekonsiliasi 3-check, Gate Plan Review, dan approval user, sebelum kode di src ditulis tanpa brief
user-invocable: false
---

## THE IRON LAW

- Brief lahir `READY` dan tidak pernah menulis status lain; `DONE`/`BLOCKED` milik `architect`.
- Batch brief dicatat `chain.py draft --row BRIEF` hanya sesudah `validate_briefs.py` `PASS` dan — pada lane non-MINOR — ronde `doc-reviewer` terakhir `PASS` atas konten yang sama; skrip menolak sebaliknya. Brief dan `REVIEW-PLAN.md` tidak pernah di-commit: dokumen taskdir diabaikan git dan dicerminkan ke nataflow.
- Approval breakdown hanya lewat jawaban eksplisit user di `AskUserQuestion` yang dimateraikan `chain.py approve --row BRIEF`; diam atau jawaban ambigu bukan persetujuan.
- Tiap brief memikul minimal satu `SC-{n}` (`fulfills`), 1–5 berkas non-test (brief `mechanical: true`: sampai 20), test co-located, dan Done Criteria biner; test, lint, dan build tidak pernah dijalankan per brief.
- Dilarang membuat, mengubah, atau menghapus berkas di `src/` selama skill ini berjalan.

## Precondition [REQUIRED]

1. Jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/plan/scripts/check_preconditions.py --taskdir <taskdir> --mode <mode>`.
2. `PASS` (9/9): lanjut. `FAIL`: hentikan dan remediasi — mode tidak sesuai keadaan → pakai mode yang ditunjuk skrip; hop hulu belum tercentang atau berubah sesudah disetujui → kembali ke `frontend:lead`; unit `BLOCKED` tanpa `report-<NN>.md` → laporkan bukti yang hilang ke user; profil/adapter → `frontend:profile`; tree kotor → laporkan ke user (dokumen taskdir tidak pernah tampak kotor; batch tertunda sesi lalu ditangani butir 5). `WARN` plafon revisi habis pada mode REVISE → hanya Phase 5 yang boleh, batch tidak ditulis ulang.
3. Skrip: `chain.py` = `${CLAUDE_PLUGIN_ROOT}/skills/_common/chain.py`; `review_round.py` = `${CLAUDE_PLUGIN_ROOT}/skills/_common/review_round.py`; `taskdir_state.py` = `${CLAUDE_PLUGIN_ROOT}/skills/lead/scripts/taskdir_state.py`; `validate_briefs.py` = `${CLAUDE_PLUGIN_ROOT}/skills/plan/scripts/validate_briefs.py`. Di `dispatcher/*.md` dan `references/*.md`, `«nama»` berarti path absolut dari peta ini.
4. Baris `Terselesaikan:` menyerahkan `unit_berikutnya`, `lane`, dan `sections` — pakai apa adanya; batas lingkup MINOR (satu berkas fitur, tanpa endpoint/DTO/alur baru) tetap penilaianmu.
5. **Approval tertunda**: batch tertulis dari sesi lalu tetapi belum disetujui (`taskdir_state.py` `GATE` mode `REVISE atau approval breakdown tertunda`) → jalankan prasyarat mode REVISE (BRIEF `[ ]`) atau APPEND (BRIEF `[~]`). Batch sudah tercatat (`chain.py draft` sesudah reopen terakhir, sidik sama dengan disk) → langsung Phase 5 tanpa menulis ulang; belum tercatat → Phase 3 butir 2 lalu Phase 4.
6. **Approval ulang tanpa kerja baru**: BRIEF `[~]` hasil kaskade reopen hulu atau amandemen akar, seluruh brief `DONE`/`BLOCKED` dan tidak ada brief baru yang dibutuhkan → jalankan prasyarat mode APPEND, lalu langsung Phase 5 tanpa menulis brief dan tanpa Plan Review.

## Parameter [REQUIRED]

- `taskdir` — string — `[REQUIRED]` — taskdir aktif.
- `mode` — string — `[REQUIRED]` — `CONTRACT` (lane non-MINOR, seri pertama), `MINOR` (lane `HOTFIX_MINOR`, seri pertama), `REVISE` (batch belum disetujui, user meminta revisi), `APPEND` (hop BRIEF dibuka ulang: brief remedi unit `BLOCKED`, brief perbaikan atas `REVIEW.md` `BLOCKED` atau verifikasi penutup merah, atau brief penampung berkas yatim sesudah kontrak dilengkapi). Tidak ada nilai bawaan.
- `max_files_per_unit` — integer — default `5` — kuota berkas non-test per brief (Check L); brief `mechanical: true` berkuota 20.

## Workflow

### Phase 0 — Sumber Acuan per Mode

- **CONTRACT**: `CONTRACT.md` `APPROVED` adalah cetak biru; `# Execution` (Files Touched, Proposed Units, Acceptance Criteria) dipecah, tidak dirancang ulang.
- **MINOR**: tanpa kontrak, `TASK.md` satu-satunya sumber kriteria. Satu saja dari endpoint baru, query key baru, perubahan DTO, atau cabang state baru → hentikan; lead mengeskalasi lane lewat `chain.py escalate`.
- **REVISE**: poin penolakan user adalah masukan tunggal; brief yang tidak disebut tidak disentuh.
- **APPEND**: brief `DONE`/`BLOCKED` tidak disunting sama sekali, termasuk `total_units`-nya. Unit baru mulai dari `unit_berikutnya`; `total_units` brief baru = jumlah seluruh brief (Check N hanya menagih brief `READY`; seluruh brief terkunci → keseragaman tidak ditagih). Sumber per jenis — dilarang menyusunnya dari subjek commit atau ingatan sesi:
  - **Brief remedi** (unit `BLOCKED`) membawa `remedies: "<NN>"` dan membaca `## Triase`, `## Out of Scope / Mismatch`, dan `## Rollback` `report-<NN>.md` unit asal.
  - **Brief perbaikan** (unit asal `DONE`) tanpa `remedies`; sumbernya `P1` dan SC `belum terbukti` di `REVIEW.md`, atau galat di `.explore/closing-verification.md`, beserta `## Triase`/`## Out of Scope / Mismatch` `report-<NN>.md` unit penyentuhnya. `fulfills` = SC yang diperbaiki; `MODIFY` atas berkas yang di-`CREATE` brief hulu sah (Check R).
  - Lane `HOTFIX_MINOR`: APPEND tetap tunduk batas MINOR; endpoint, DTO, query key, atau cabang state baru → hentikan, `frontend:lead` mengeskalasi lane.
- **Akar di semua mode**: tiap unit memikul minimal satu `SC-{n}` `TASK.md` lewat `fulfills`; SC gugur (`~~…~~ — gugur: <alasan>`) tidak dipikul brief aktif, sedangkan brief `DONE` yang dulu memikulnya tetap sah; `## Out of Scope` adalah plafon. `findings` ber-`finding_source` sudah diverifikasi ulang `task` saat akar dikunci; temuan yang kodenya ternyata sudah berubah saat plan → hentikan, `frontend:lead` mengamandemen akar.
- Baca field `stack` `index.json` profil, lalu `## Layer taxonomy` dan `## Commands` adapter.

### Phase 1 — Rekonsiliasi 3-Check

1. **Kecocokan repo**: tiap path target diperiksa di source root; `CREATE` bila baru, `MODIFY` bila ada — dengan `Anchor` ekspor top-level yang boleh disentuh — dan `DELETE` bila berkas dihapus utuh (dihapus `architect` saat commit unit; konsumennya `MODIFY` di unit yang sama atau hulu supaya unit tetap kompilabel). Penghapusan berkas tidak pernah alasan meninggalkan rantai. Panen laci `<taskdir>/.explore/*.md` lebih dulu; dispatch `code-explorer` (`subagent_type`: `frontend:code-explorer`) lewat `dispatcher/explorer.md` (`{laci}` = `<taskdir>/.explore/`) hanya untuk unit yang laporannya belum ada. **Kuota sapuan gate**: 2 pencarian (`Glob`/`Grep`; bila tidak ada di sesi: `git ls-files`/`git grep -n`) dan 2 read ber-offset; lintas-layer, relasi, atau simbol tak ketemu → dispatch, bukan sapuan ketiga.
2. **Kelengkapan transitif**: tiap berkas logic, view-model, service, atau API layer baru berpasangan test di `files_touched` yang sama.
3. **Baseline terminal**: plan **tidak** menjalankan perintah apa pun — baseline diukur sekali oleh `architect` Phase 0 (`verification-baseline.json`) sebelum unit pertama. Baca status tiap perintah dan kolom **Cakupan yang TIDAK Diperiksa** di `commands.md` profil; Done Criteria berbunyi "nol galat baru dibanding baseline", bukan "bersih total". Perintah `verification` persis profil (`svelte-check` di repo Svelte, bukan `tsc` saja).

### Phase 2 — Pemecahan Unit & DAG

Pecah per batas layer mengacu `references/slicing-patterns.md`: Unit 01 data & transport (DTO, service, API layer + test), Unit 02 logic (view-model, controller + test), Unit 03 presentasi. Perbaikan terisolasi: 1–2 unit. Tiap brief kompilabel mandiri sesudah mendarat (bagian 4 butir 6b) — gerbang kompilasi per-brief `architect` menagihnya. `depends_on` hanya ke nomor lebih kecil.

**Brief mekanis.** Satu substitusi yang sama diulang di banyak berkas tanpa mengubah perilaku — mengganti path impor atau alias, mengganti nama simbol, memindah berkas beserta impornya — ditulis sebagai satu brief ber-frontmatter `mechanical: true`, bukan dipecah per lima berkas: kuotanya 20 berkas non-test, seksi 4 wajib memuat satu baris `` - **Pola mekanis**: `<sebelum>` → `<sesudah>` ``, dan test pendamping hanya ditagih untuk berkas `CREATE` (berkas `MODIFY` dijaga suite yang ada lewat verifikasi penutup). Syaratnya ketiganya: pola itu satu-satunya perubahan di tiap berkas, tidak ada signature, tipe ekspor, atau cabang logika yang berubah, dan tiap berkas tetap ber-`Anchor`. Satu saja tidak terpenuhi → brief biasa. Lebih dari 20 berkas → beberapa brief mekanis berurutan per direktori. `doc-reviewer` menilai klaim mekanisnya; klaim palsu adalah `BLOCKER`.

### Phase 3 — Tulis Brief & Gate Plan Review

1. Tulis tiap `brief-<NN>-<unit>.md` persis bagian 1 `templates/brief-template.md`: `status: READY`, `based_on` dari `git rev-parse --short HEAD`, `fulfills`, `covers` (kosong pada MINOR), `files_touched`, `verification`, dan lima seksi. Dilarang menulis langkah "jalankan typecheck/test" di seksi 4.
2. Jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/plan/scripts/validate_briefs.py --taskdir <taskdir> [--brief <NN>] [--contract]` per brief lalu per batch — `--contract` pada lane non-MINOR. `FAIL` → perbaiki dan ulangi sampai `PASS`. Butuh bunyi persis sebuah aturan (kuota, direktori wajib ber-test, bentuk baris pola atau drift) → `validate_briefs.py --rules`; dilarang membuka kode skrip untuk mencarinya.
3. **Gate Plan Review** (lane non-MINOR): hidrasi `dispatcher/reviewer.md`, jalankan gerbang masuknya (`review_round.py open --gate plan`), dispatch `doc-reviewer` (`subagent_type`: `frontend:doc-reviewer`), lalu petakan balikan lewat `### Penanganan Balikan` template itu — termasuk `review_round.py record`. Plafon 2 ronde per putaran, 8 per taskdir — putaran baru dimulai sesudah batch yang lolos ronde `PASS` dicatat `chain.py draft` (Phase 4), sesudah `reopen` yang membuka hop BRIEF atau hop di atasnya, atau sesudah `chain.py escalate`; plafon habis → Failure path 7; `BLOCKED` apa pun — termasuk yang hanya ber-`BLOCKER [MEKANIS]` — → perbaiki, jalankan validator sampai `PASS`, lalu ronde 2 menyempit atas konten final; konten yang berubah sesudah ronde `PASS` juga menuntut ronde menyempit. Approval menuntut ronde terakhir `PASS` atas konten batch yang persis sama dan tidak didahului `reopen` hop BRIEF sesudah ronde itu; kejadian `draft` Phase 4 tidak membatalkan ronde.

### Phase 4 — Catat Batch

Satu kejadian `draft BRIEF` untuk seluruh batch, di semua mode (CONTRACT, MINOR, REVISE, APPEND): `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/chain.py draft --taskdir <taskdir> --row BRIEF`. Skrip menjalankan ulang `validate_briefs.py` (`--contract` bila `sections` non-kosong) dan — pada lane non-MINOR — menolak kecuali ronde Plan Review terakhir `PASS` atas batch dan `REVIEW-PLAN.md` di disk. Kejadiannya di `## Riwayat Rantai` membawa sidik batch beserta field `review plan r<n> t<total> PASS <sidik>`. Draft pertama sesudah reopen atau approve adalah draft; draft berikutnya dihitung revisi, dan skrip menolak revisi ketiga. Dilarang men-stage atau meng-commit brief maupun `REVIEW-PLAN.md`. Brief `DONE`/`BLOCKED` tidak pernah disunting.

### Phase 5 — Approval User

1. Sajikan **ringkasan gerbang**, bukan tabel brief: baris `BRIEF <n> READY @ <sidik12 keluaran chain.py draft> · <taskdir>/brief-*.md · review <taskdir>/REVIEW-PLAN.md` (lane MINOR tanpa segmen review), lalu 3–4 kalimat — urutan unit beserta dependensi yang menentukan, unit paling berisiko dan alasannya, cakupan `fulfills`/`covers` (utuh atau yang tertinggal), dan verdict Plan Review dalam satu frasa (lane MINOR: `tanpa Plan Review`). Tabel Unit, `files_touched`, `depends_on`, `fulfills`, dan `covers` tetap di brief; dilarang menyalinnya ke chat — `frontend:architect` menyajikan tabel rantai sebelum unit pertama berangkat. User meminta rincian → sajikan brief yang diminta saja, lalu ajukan ulang pertanyaan butir 2.
2. `AskUserQuestion` dengan opsi berkonsekuensi: *Setujui breakdown* · *Revisi (sebut poinnya)* · *Hentikan*.
3. **Setuju** → `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/chain.py approve --taskdir <taskdir> --row BRIEF --answer "<jawaban user apa adanya>"`. Skrip memvonis ulang `validate_briefs.py`, `REVIEW-PLAN.md` `PASS` yang merupakan laporan ronde terakhir (bukan basi), ronde reviewer terakhir `PASS` atas konten final yang tidak didahului `reopen` hop BRIEF, dan batch di disk sama dengan draft yang terakhir dicatat; lalu menulis `sidik_kontrak` ke tiap brief `READY` (kontrak brief dikunci untuk `verify_scope.py`), mencentang ledger `@ READY <sidik12>`, dan mencatat kejadian `approve BRIEF` (sidik batch, status dan sidik tiap berkas, ronde reviewer bila direview, sidik `SC-{n}`, jawaban user) di `## Riwayat Rantai`. Pada BRIEF `[~]` skrip juga menolak brief `DONE`/`BLOCKED` yang status atau isinya berubah sejak reopen. Pada BRIEF `[~]` tanpa brief `READY` (kaskade/amandemen tanpa kerja baru) skrip hanya memvonis `validate_briefs.py` — approval ulang sah tanpa ronde Plan Review baru. Approve PASS → jalankan prosedur `lead/references/nataflow-sync.md` (`--taskdir <taskdir>`); segmennya masuk baris penutup, dan `nataflow GAGAL` tidak membatalkan approval. Lalu catat permintaan khusus user yang membentuk batch: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/journey.py add --taskdir <taskdir> --hop BRIEF --teks "<≤2 kalimat, ≤280 karakter: keputusan dan alasannya>"` (jumlah brief dan status sudah tercatat di Riwayat — jangan disalin), sajikan Output beserta blok serah terima `lead/references/lane-routing-matrix.md` bagian 4a butir 3 (seluruh lane, termasuk MINOR), dan **berhenti** — dilarang memanggil `frontend:architect` sebelum user memilih di blok itu.
4. **Revisi** → cek sisa plafon `chain.py revisions --taskdir <taskdir> --row BRIEF` (plafon 2; `draft` ulang dan amandemen akar tidak me-reset hitungan), lalu ulangi Phase 1–5 dengan mode `REVISE`. Plafon habis → hentikan, sajikan poin penolakan berurutan, serahkan ke `frontend:lead` Phase 8 (plafon habis: taskdir baru atau hentikan).

## Guardrails

- **SUMBER HULU TERCENTANG**: dilarang memecah brief di atas hop hulu yang belum `[x]` atau yang kontennya berubah sesudah disetujui — prasyarat skrip menagih keduanya.
- **KUOTA & CO-LOCATION**: 1–5 berkas non-test per unit (brief `mechanical: true`: sampai 20, satu pola substitusi); logic baru berpasangan test di brief yang sama.
- **DONE CRITERIA BINER**: butir terminal bertanda `(verifikasi penutup)` dan relatif baseline; kalimat umum "fitur bekerja" dilarang.
- **NO PER-UNIT VERIFICATION**: dilarang menulis instruksi menjalankan typecheck, lint, test, atau build di brief mana pun.
- **ADAPTER NAMING ONLY**: path dan perintah mengikuti adapter `stack`; nama berkas stack lain adalah cacat Check K.
- **PENELUSURAN LEWAT DISPATCH**: sapuan di atas kuota didelegasikan ke `code-explorer` lewat `dispatcher/explorer.md`; dilarang menyusun prompt sendiri.
- **REMEDI BERPLAFON**: maksimal 2 brief remedi per unit asal (Check M), ditambah satu per re-entry kontrak yang sudah terjadi (`reopen … CONTRACT`, atau `escalate` dari `HOTFIX_MINOR`); remedi ketiga tanpa re-entry kontrak dilarang — cacatnya di kontrak, rutekan `chain.py reopen --row CONTRACT` lewat lead (lane MINOR: `reopen --row BRIEF` lalu `escalate --lane FAST_FORWARD --sections architecture`).
- **SATU DRAFT PER BATCH**: dilarang mencatat draft per brief; dilarang menahan pencatatan menunggu persetujuan; dilarang men-stage atau meng-commit dokumen taskdir.
- **RATIONALIZATION PREVENTION**:
  - "Semua digabung satu brief biar cepat" — brief besar membebani implementor dan menyulitkan rollback.
  - "Test pendamping tidak perlu masuk `files_touched`" — implementor dilarang menyentuh berkas di luar daftar.
  - "Saya jalankan test sekali untuk tahu baseline-nya" — baseline milik `architect` Phase 0; plan membaca status `commands.md` profil, dan tanpa baseline itu galat warisan tak dapat dibedakan dari regresi.
  - "Reviewer sudah PASS, saya rapikan sedikit lalu langsung minta approval" — `chain.py approve` menolak konten yang berubah sesudah ronde `PASS`.
  - "Unit ini tidak memikul SC mana pun, tapi perlu untuk kebersihan" — perluasan lingkup; Check G menolaknya.
  - "Satu grep lagi untuk memastikan path" — kuota mekanis; sapuan berikutnya milik explorer.
  - "Sekalian saya rapikan brief DONE agar selaras" — brief `DONE`/`BLOCKED` tertutup; koreksi lahir sebagai brief baru.

## Output [REQUIRED]

Breakdown disetujui — tutup satu baris: `PLAN — BRIEF @ READY <sidik12> · <N> brief (<n> baru) · Plan Review <PASS ronde n | dilewati (MINOR)> · nataflow <segmen> — serah terima sebelum frontend:architect.`, disusul blok serah terima `lead/references/lane-routing-matrix.md` bagian 4a butir 3 (`Breakdown disetujui …`). Selain itu sajikan blok berikut dan hapus baris bernilai `—`:

```markdown
### PLAN — <MENUNGGU REVISI | TERTAHAN>
- **Taskdir**: <taskdir> · mode <mode> · <N> brief
- **Validator**: <PASS | FAIL (<check>)>
- **Plan Review**: <verdict ronde n · <n> BLOCKER [SEMANTIK] tersisa> | dilewati (MINOR)
- **Plafon**: <revisi n/2 · ronde n/2 (taskdir n/8)> | —
- **Rute**: <revisi di plan | frontend:lead Phase 8 (reopen CONTRACT / escalate / plafon habis: taskdir baru atau hentikan)>
```

## Failure path

1. **Hop hulu belum sah**: hentikan di Precondition; kembali ke `frontend:lead` yang merutekan ke gate pemiliknya.
2. **Kegagalan rekonsiliasi path**: berkas yang diasumsikan ada tidak ditemukan → sesuaikan brief; simbol acuan hilang total → dispatch explorer; tetap tidak ada → tanyakan path riil ke user.
3. **Perintah profil berstatus `UNVERIFIED_ENV_NOT_READY` atau `TIMEOUT`**: Done Criteria menyebut keadaan itu apa adanya; jangan menjalankan perintahnya untuk "memastikan" — baseline diukur `architect` Phase 0.
4. **Pencatatan batch gagal** (`chain.py draft` FAIL: validator, ronde belum `PASS`, konten sama dengan draft tercatat, plafon revisi): perbaiki penyebabnya dan ulangi sebelum approval diajukan. State ronde rusak/hilang → pulihkan dari `.bak`, atau `review_round.py rebuild` bila `## Riwayat Rantai` mencatat ronde; dilarang menulis state dengan tangan.
5. **Siklus dependensi**: refaktor DAG menjadi rantai linier satu arah.
6. **Adapter tidak ditemukan**: hentikan; arahkan ke `frontend:profile` — brief tanpa penamaan adapter tidak boleh lahir.
7. **Plafon ronde Plan Review habis dengan BLOCKER tersisa**: Plafon habis dengan BLOCKER tersisa → jangan catat draft; sajikan BLOCKER ke user lewat `AskUserQuestion`: *Satu ronde tambahan* (hanya sekali per putaran — perbaiki, validator `PASS`, lalu `review_round.py open --gate plan --tambahan "<alasan; jawaban user>"` dan dispatch ronde menyempit), *Rumuskan ulang* (serahkan ke `frontend:lead` Phase 8: taskdir baru), atau *Hentikan*. Ronde tambahan yang masih `BLOCKED`, atau ditolak user → `frontend:lead` Phase 8 (taskdir baru atau hentikan). BLOCKER yang berakar di kontrak bukan jalan keluar plafon: ia diajukan sebagai bagian rumusan ulang.

## STYLE

- Imperatif aktif; Done Criteria biner; snippet interface TypeScript konkret di seksi 2 tanpa elipsis.
- Rujuk template dan referensi per bagian bernomor; dilarang menyalin kerangka brief ke sini.
