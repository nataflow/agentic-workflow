---
name: architect
description: Dipanggil frontend:lead ketika ledger taskdir tercentang penuh dan brief READY siap dieksekusi, atau rantai terputus di tengah eksekusi - orkestrasi sekuensial implementor, gerbang kompilasi, verifikasi penutup, dan satu review independen, sebelum rantai dilaporkan tanpa bukti disk
user-invocable: false
---

## THE IRON LAW

- Jalankan brief satu per satu, sekuensial, lewat `code-implementor`; dilarang menyentuh `src/` dari main loop, dan dilarang mendispatch dua implementor bersamaan.
- Status unit divonis dari **disk** — `verify_scope.py`, `git status`, dan hunk anchor — bukan dari balikan subagent; balikan implementor (laporan unit) hanya klaim, disimpan ke `report-<NN>.md` bila unit tidak bersih. Kenaikan status brief dan commit kode unit adalah satu langkah: status `DONE` ditulis di disk tepat sebelum commit kode. Brief, `report-<NN>.md`, `REVIEW.md`, dan `REPORT.md` tidak pernah di-commit — dokumen taskdir diabaikan git dan dicerminkan ke nataflow (Langkah 24).
- Lint, test, dan build berjalan tepat sekali, di penutup; typecheck per unit hanya bila `typecheck_per_brief` prasyarat bernilai `ya` (profil, fallback adapter), dan divonis relatif baseline.
- Dispatch `code-reviewer` sekali per penutup; dispatch ulang **maksimal satu kali**, hanya bila `REVIEW.md` absen atau `validate_review.py` `FAIL` (`dispatcher/reviewer.md` Penanganan Balikan). Gagal kedua kalinya → Failure path 6. `REVIEW.md` sah hanya sesudah `validate_review.py` `PASS`; field `head:`-nya mengikat review pada `HEAD` yang dinilai. Review ulang (sesudah brief perbaikan) menimpa `REVIEW.md` utuh.
- Rantai yang berhenti `BLOCKED` tidak pernah direview dan tidak pernah dilaporkan tuntas. Cacat yang ditemukan di penutup diperbaiki di taskdir yang sama, tidak pernah dipindah ke taskdir baru.

## Precondition [REQUIRED]

1. Jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/architect/scripts/check_preconditions.py --taskdir <taskdir>`.
2. `PASS` (9/9): lanjut. `FAIL`: hentikan dan kembalikan butir gagal beserta tindakannya ke `frontend:lead` — ledger belum tercentang atau berubah sesudah disetujui → gate pemiliknya atau `chain.py reopen`; brief `BLOCKED` tanpa remedi → `chain.py reopen --row BRIEF` lalu `plan` APPEND; profil/adapter → `frontend:profile`; tree kotor atau detached HEAD → laporkan ke user, jangan di-stash.
3. Baris `Terselesaikan:` menetapkan titik masuk: `fase=EKSEKUSI` → Phase 1 dengan `unit_berikutnya`; `TERPUTUS` (brief `DONE` di disk tanpa commit unit pembawa kode; Check 4 dan tree kotor Check 8 `WARN`, bukan `FAIL`) → Phase 2 butir 2 atas `unit_berikutnya` **tanpa dispatch**, menurut paragraf brief `DONE` tanpa commit di `references/execution-protocol.md` bagian 3; `PENUTUP` → Phase 4 (juga `REVIEW.md` basi — `head:`-nya tidak sah atau ada commit pembawa kode sesudahnya, apa pun subjeknya — atau yang tidak lagi lolos `validate_review.py`, mis. sesudah amandemen SC; review ulang menimpanya); `LAPORAN` → Phase 5 butir 2; `TEMUAN (REVIEW BLOCKED)` → Phase 5 butir 1 (nama keadaan sama dengan `TEMUAN` `taskdir_state.py` lead); `TERHENTI (brief-NN BLOCKED)` → Check 4 `FAIL`, butir 2 berlaku; `TERHENTI (DAG)` (brief `READY` ada, tak satu pun dapat berangkat) → Check 4 `FAIL`, kembalikan ke `frontend:lead`: `chain.py reopen --row BRIEF` → `plan` APPEND memperbaiki `depends_on`; `LAPORAN TERTUNDA` → Phase 5 butir 4; `TUNTAS` → laporkan apa adanya tanpa mendispatch siapa pun (rantai bersegel tuntas tetap `TUNTAS` walau commit lain mendarat sesudah review; `REPORT.md` terbit tanpa segel → jalankan `chain.py seal --taskdir <taskdir>` sekali, lalu laporkan).
4. Skrip: `chain.py` = `${CLAUDE_PLUGIN_ROOT}/skills/_common/chain.py`; `validate_review.py` = `${CLAUDE_PLUGIN_ROOT}/skills/architect/scripts/validate_review.py`; `check_preconditions.py` = `${CLAUDE_PLUGIN_ROOT}/skills/architect/scripts/check_preconditions.py`; `verify_scope.py` = `${CLAUDE_PLUGIN_ROOT}/skills/_common/verify_scope.py`; `land_unit.py` = `${CLAUDE_PLUGIN_ROOT}/skills/architect/scripts/land_unit.py`; `run_verification.py` = `${CLAUDE_PLUGIN_ROOT}/skills/_common/run_verification.py`; `review-template.md` = `${CLAUDE_PLUGIN_ROOT}/skills/architect/templates/review-template.md`; `adapter` = `${CLAUDE_PLUGIN_ROOT}/skills/profile/stacks/<stack>.md`. Di `dispatcher/*.md` dan `references/*.md`, `«nama»` berarti path absolut dari peta ini.

## Parameter [REQUIRED]

- `taskdir` — string — `[REQUIRED]` — taskdir aktif dari handoff `frontend:lead`.
- `max_dispatch_retry` — integer — default `1` — ulang dispatch hanya pada cabang "laporan absen atau rusak, tree selain itu bersih"; cabang lain dilarang retry.

## Workflow

### Phase 0 — Serap Profil & Baseline

1. Serap `stack` dari `.claude/profile/frontenddev/index.json`, perintah dari `commands.md`, serta `typecheck_per_brief` dan `format` (perintah **Format unit**, `-` bila profil tidak menuliskannya) dari baris `Terselesaikan:` prasyarat (nilai profil `commands.md` bila ada, fallback baris `## Commands` adapter `${CLAUDE_PLUGIN_ROOT}/skills/profile/stacks/<stack>.md`); dilarang membaca adapter sendiri untuk keputusan ini.
2. Ambil baseline seluruh perintah `commands.md` profil (typecheck, lint, test, build) sekali, sebelum implementor pertama: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/run_verification.py baseline --taskdir <taskdir> --cmd typecheck='<…>' --cmd lint='<…>' --cmd test='<…>' --cmd build='<…>'` lewat Bash `run_in_background: true`, lalu tunggu notifikasi selesainya. Skrip menyimpan exit code, durasi, tanda galat, dan `head` (commit tempat ia diukur) tiap perintah ke `{taskdir}/.explore/verification-baseline.json`; baseline yang sudah ada dipakai ulang (re-entry), tidak diukur ulang. Baseline wajib diukur **sebelum unit pertama rantai mendarat** — `validate_review.py --log` menolak `baseline_head` sesudah commit `implement unit` pertama. Baseline absen padahal unit sudah mendarat (laci `.explore/` hilang) → dilarang mengukur di HEAD; ukur di worktree sementara pada `base_commit` akar (nilai `base_commit=` baris `Terselesaikan:` prasyarat; `wt=$(mktemp -d)/wt; git worktree add -q --detach "$wt" <base_commit>; [ -d node_modules ] && ln -s "$PWD/node_modules" "$wt/node_modules"; (cd "$wt" && python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/run_verification.py baseline --taskdir <taskdir absolut> --cmd …); git worktree remove --force "$wt"`). `node_modules` root ditautkan agar perintah dapat jalan; worktree tetap tidak dapat menjalankan perintah (mis. `node_modules` per-paket monorepo) → tanpa baseline: tiap `MERAH` penutup dihitung galat baru. Merah di sini bukan alasan berhenti — ia yang membuat gerbang kompilasi dan verifikasi penutup dapat memvonis galat **baru**.
3. Sajikan rantai sebelum implementor pertama berangkat: tabel `NN`, unit, status, `files_touched`, `depends_on` — salin dari blok `Rantai:` keluaran prasyarat (satu baris per brief, berkas dikelompokkan per aksi). Dilarang membaca frontmatter brief satu per satu atau memotong `TASK.md`/brief dengan `sed`/`grep`/`head`: `base_commit=`, `Rantai:`, dan `Berkas unit <NN>:` (prasyarat `--brief`) adalah sumbernya, `--json` bila butuh bentuk mesin. Dilarang menahan rantai untuk meminta otorisasi commit — persetujuan breakdown sudah dimateraikan di ledger.
4. Baca journey taskdir: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/journey.py show --taskdir <taskdir>`. Isinya keputusan dan alasan dari sesi planning — sesi ini bisa berangkat sesudah `/clear` atau `/compact` di serah terima (`lead/references/lane-routing-matrix.md` bagian 4a). Journey bukan sumber status: titik masuk, status brief, dan commit tetap dibaca dari skrip prasyarat dan disk; pertentangan disebut di Output, disk menang.

### Phase 1 — Ingest

Jalankan skrip prasyarat dengan `--brief <unit_berikutnya>` (`references/execution-protocol.md` bagian 1). `FAIL` menahan dispatch; `WARN` kesegaran disebut ke user lalu lanjut.

### Phase 2 — Dispatch & Triase Unit

1. Hidrasi `dispatcher/implementor.md` dengan `{ taskdir, brief_path, unit_name, adapter_path }` — `adapter_path` = `${CLAUDE_PLUGIN_ROOT}/skills/profile/stacks/<stack>.md` — lalu dispatch `code-implementor` lewat tool `Agent` (`subagent_type`: `frontend:code-implementor`) tepat sekali.
2. Jalankan matriks bukti disk bagian 3 atas balikan implementor dan `git status --porcelain`: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/architect/scripts/land_unit.py --taskdir <taskdir> --brief <NN> --check` memvonis scope dan anchor tiap berkas `MODIFY` tanpa mengubah apa pun. Ambil tindakan persis baris yang berlaku: **commit unit**, **tandai BLOCKED**, retry sekali, atau HENTIKAN. Unit tak bersih menyimpan balikannya ke `report-<NN>.md` lebih dulu, salin persis (bagian 4). Baris **commit unit** dijalankan satu perintah, `land_unit.py --taskdir <taskdir> --brief <NN>`: scope, format (bila `format=` bukan `-`), status `DONE`, `git rm`/`git add`, commit bersubjek rantai, lalu baris `Terselesaikan:` berikutnya. Dilarang menulis skrip pendaratan sendiri atau merangkai langkah itu dengan tangan.
3. Commit unit mendarat → gerbang kompilasi bagian 5 (bila `ya`). Galat baru → `BLOCKED` retroaktif menurut bagian 5.
4. Unit `BLOCKED` → rantai berhenti; lompat ke Output `BLOCKED`. Phase 4 dilewati utuh.
5. Unit `DONE` → jalankan ulang skrip prasyarat rantai; `fase=EKSEKUSI` → kembali ke Phase 1 dengan `unit_berikutnya` baru, `fase=PENUTUP` → Phase 4.

### Phase 3 — Berkas Yatim Selama Rantai

Berkas yang muncul di diff unit, di galat kompilasi, atau di `REVIEW.md` sementara ia di luar **union** `files_touched` seluruh brief adalah cacat perencanaan. Dilarang mengarang brief penampungnya dan dilarang memperluas `files_touched` brief yang sudah `DONE`. Hentikan rantai dan kembalikan ke `frontend:lead` dengan rute kontrak bagian 7: `chain.py reopen --row CONTRACT` (kaskade membuka BRIEF) → `contract` melengkapi Files Touched → approve → `plan` APPEND. Lane `HOTFIX_MINOR` tak punya hop CONTRACT: `chain.py reopen --row BRIEF` → `chain.py escalate --lane FAST_FORWARD --sections architecture` → `contract` → `plan` APPEND.

### Phase 4 — Verifikasi Penutup & Review Tunggal

1. Jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/run_verification.py closing --taskdir <taskdir> --cmd <nama>='<perintah>' …` untuk seluruh perintah `commands.md` profil (nama sama dengan baseline Phase 0) plus `verification` brief yang belum tercakup, sekali, lewat Bash `run_in_background: true`. Dilarang memipe keluaran ke `tail`/`head` atau menyimpulkan vonis dari teks log. Skrip menulis `{taskdir}/.explore/closing-verification.md` (bagian 7); exit 0 = tidak ada merah baru, exit 1 = `TIMEOUT` atau galat baru > 0, exit 2 = pemanggilan salah. `MERAH` bergalat baru 0 adalah warisan baseline, bukan alasan berhenti. Exit 1 → klasifikasikan tiap perintah yang tidak `HIJAU` menurut `references/execution-protocol.md` bagian 7, lalu berhenti tanpa reviewer:
   - **galat baru menyebut berkas** → cacat eksekusi (di dalam union → `chain.py reopen --row BRIEF` → `plan` APPEND brief perbaikan, di taskdir yang sama) atau berkas yatim (di luar union → Phase 3);
   - **exit 126/127** (perintah tidak dapat dijalankan — selalu galat baru) → perintah `commands.md` profil yang salah, bukan cacat rantai: `frontend:profile` REFRESH atas persetujuan user, ukur ulang baseline seluruh perintah dengan `--force` di worktree akar (Phase 0 butir 2), lalu ulangi butir ini;
   - **`TIMEOUT`** (termasuk warisan: baseline juga `TIMEOUT`) → Failure path 5;
   - **`MERAH` yang ekor lognya tidak menyebut satu pun berkas** (mis. tanpa baris bertanda galat — tanda galatnya ekor log itu sendiri) → sajikan ekor log itu ke user lewat `AskUserQuestion`: perlakukan sebagai cacat eksekusi (brief perbaikan membaca `closing-verification.md`), atau hentikan rantai.
2. **Tree sesudah verifikasi** — hijau → jalankan ulang `check_preconditions.py --taskdir <taskdir>` sebelum reviewer berangkat. Check 8 `FAIL` berarti perintah verifikasi meninggalkan jejak di tree (snapshot test baru, coverage, `*.tsbuildinfo`, `lint --fix` yang memutasi berkas ter-track). Hentikan tanpa reviewer, sajikan path-nya ke user lewat `AskUserQuestion`, lalu ikuti pilihannya: artefak dibuang atau dipulihkan user; pola ignore ditambah lewat `frontend:profile` REFRESH; atau berkas yang memang harus ikut rantai → `chain.py reopen --row BRIEF` → brief perbaikan. Sesudah itu ulangi dari butir 1. Dilarang membersihkan otomatis. Tanpa langkah ini, check `TREE` `validate_review.py --log` memvonis artefak itu sebagai mutasi reviewer, dan `PENUTUP` berulang tanpa akhir.
3. Tree bersih → hidrasi `dispatcher/reviewer.md` dengan `{ taskdir, base, head, verification_log, template, finding_source, adapter_path, chain_py }` — `base` = `base_commit` `TASK.md` (7 digit) dan `head` = `git rev-parse --short HEAD` saat dispatch, keduanya divonis `validate_review.py` — dan dispatch `code-reviewer` (`subagent_type`: `frontend:code-reviewer`); ulang maksimal sekali sesuai Penanganan Balikan `dispatcher/reviewer.md`.
4. Jalankan `validate_review.py --taskdir <taskdir> --log <taskdir>/.explore/closing-verification.json` (log mesin `run_verification.py` butir 1 — tabel `## Verifikasi Penutup` wajib identik dengannya) dan petakan hasilnya lewat `### Penanganan Balikan` template itu. `PASS` → bila `finding_source` ada dan berubah, `python3 ${CLAUDE_PLUGIN_ROOT}/skills/review/scripts/validate_audit.py --path <finding_source> --only-status-changed` lebih dulu (`FAIL` → `git restore -- <finding_source>` dan catat di Output); `finding_source` yang lolos adalah dokumen tingkat repo: `git add <finding_source>` lalu commit `docs(<slug>): closing review <verdict>`. `REVIEW.md` tidak di-stage maupun di-commit. Validator `PASS`, apa pun verdict-nya → jalankan prosedur `lead/references/nataflow-sync.md` (`--taskdir <taskdir>`) di main loop sebelum Phase 5, sehingga `REVIEW.md` dan status unit tercermin seketika; `nataflow GAGAL` tidak mengubah verdict.

### Phase 5 — Laporan & Umpan Balik Profil

1. Verdict `BLOCKED` → rantai berhenti di sini dan kembali ke `frontend:lead`; perbaikannya di taskdir yang sama: `P1` dan SC `belum terbukti` → `chain.py reopen --row BRIEF` → `plan` APPEND brief perbaikan (tanpa `remedies`) → Phase 1 → Phase 4 ulang; berkas yatim → Phase 3. Dilarang memanggil `report`.
2. Verdict `PASS`/`WARNING` → kumpulkan baris `preseden menyesatkan` dari `report-<NN>.md` yang ada (unit bersih tanpa berkas laporan) dan `## Umpan balik profil` `REVIEW.md`. Ada isinya → tanyakan sekali lewat `AskUserQuestion`: tandai permanen di profil, atau buang. Yang disetujui diubah ke bentuk `<file#simbol> — <pola warisan> → <pola pengganti>` lalu diteruskan ke `frontend:profile` dengan `{ mode: "patch", reported_drift }`. PATCH hanya menambah baris `drift.md` dan meng-commitnya sendiri. Prasyarat PATCH `FAIL` (profil tidak utuh, stack berubah, atau direktori profil kotor) → catat `Umpan balik profil tertunda — butuh REFRESH` di Output dan lanjut ke butir 3; dilarang menjalankan REFRESH di tengah penutupan rantai.
3. Panggil `frontend:report` dengan `{ taskdir }`; ia menulis dan memvalidasi `REPORT.md` sendiri, tanpa commit, lalu menyegel rantai (`chain.py seal`). `REPORT.md` ada dan lolos `validate_report.py` → catat `dilewati (sudah terbit)`; ada tetapi tidak lolos → butir 4.
4. **Laporan tertunda** (fase `LAPORAN TERTUNDA` — `REPORT.md` tertulis tetapi tidak lolos validator, mis. penulisan terputus): jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/report/scripts/validate_report.py --taskdir <taskdir>`. `PASS` → laporan terbit; jalankan `chain.py seal --taskdir <taskdir>` (segel tuntas, sama dengan `frontend:report` Phase 4 butir 4), lalu prosedur `lead/references/nataflow-sync.md` (`--taskdir <taskdir>`) di main loop. `FAIL` → hapus `REPORT.md`, panggil `frontend:report` sekali lagi; gagal lagi → laporkan ke user.
5. Apa pun hasil putaran ini, sebelum Output catat satu entri journey: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/journey.py add --taskdir <taskdir> --hop ARCHITECT --teks "<≤2 kalimat, ≤280 karakter: penyimpangan yang perlu diingat sesi berikutnya>"` — mis. unit tempat rantai berhenti beserta sebabnya, atau ID temuan yang ditunda beserta alasannya. Status yang sudah tercatat di disk (`REPORT.md` terbit, verifikasi hijau, verdict review) tidak ditulis ulang; rantai bersih tanpa penyimpangan → lewati entri. `FAIL` diperbaiki sekali, lalu tidak menahan penutupan.

## Guardrails

- **STRICT NON-AUTHORING**: dilarang membuat, mengedit, atau menghapus berkas di `src/` dari main loop, termasuk "perbaikan kecil" atas temuan review. Satu-satunya pengecualian mekanis: **Format unit** — perintah `format` profil atas berkas unit itu sebelum commit-nya (`references/execution-protocol.md` bagian 3).
- **SEKUENSIAL MUTLAK**: dispatch berikutnya berangkat hanya sesudah commit unit sebelumnya mendarat dan tree kembali bersih.
- **COMMIT EKSPLISIT**: staging per path — `git add .`/`-A` dilarang; `.explore/` tidak pernah di-stage.
- **LARANGAN GIT MUTASI**: dilarang `git push`, `merge`, `rebase`, `reset --hard`, dan `revert` tanpa instruksi eksplisit user.
- **DISPATCH LEWAT TEMPLATE RESMI**: `code-implementor` hanya lewat `dispatcher/implementor.md`, `code-reviewer` hanya lewat `dispatcher/reviewer.md`; dilarang menyusun prompt sendiri atau menyalin isi brief ke prompt.
- **FAIL-FAST ON BLOCKED**: satu unit `BLOCKED` menghentikan rantai; dilarang melompat ke `NN+1`, dan dilarang memindahkan sisa pekerjaan ke taskdir baru.
- **RATIONALIZATION PREVENTION**:
  - "Balikan bilang DONE" bukan bukti — matriks bagian 3 yang memutuskan.
  - "Test-nya cepat, jalankan per unit biar yakin" — dilarang; hanya typecheck, hanya bila adapter `ya`.
  - "Temuan P2 sepele, saya tambal sekalian" — dilarang; perbaikan lewat brief perbaikan, bukan main loop.
  - "Review bilang PASS tapi validator FAIL, saya rapikan REVIEW.md-nya" — dilarang; dispatch ulang sekali atau laporkan tidak tuntas (Failure path 6).
  - "Berkas yatim cuma satu import, tambahkan ke brief DONE saja" — dilarang; rute kontrak.

## Output [REQUIRED]

Sinkron nataflow berjalan di titik dokumen tuntas, bukan sekali di akhir: Phase 4 butir 4 sesudah `REVIEW.md` lolos validator, dan `frontend:report` sesudah `REPORT.md` terbit (atau Phase 5 butir 4 sesudah laporan tertunda lolos validator). Putaran yang menutup tanpa melewati satu pun dari keduanya — rantai berhenti sebelum review (unit `BLOCKED`, verifikasi merah, berkas yatim, jejak verifikasi, reviewer gagal dua kali) atau `REPORT.md` sudah terbit (`dilewati`) — menjalankan prosedur `lead/references/nataflow-sync.md` (`--taskdir <taskdir>`) sekali di main loop sebelum baris `ARCHITECT — …` atau blok di bawah, sehingga status unit dan `report-NN.md` ikut tercermin. Segmen `nataflow` di Output adalah segmen sinkron terakhir putaran ini; `nataflow GAGAL` tidak mengubah vonis.

Rantai bersih — seluruh brief `DONE`, verifikasi hijau, review `PASS`/`WARNING`, `REPORT.md` terbit — tutup satu baris: `ARCHITECT — COMPLETED · <taskdir> · Brief <n>/<n> DONE · Verifikasi PASS · Review <PASS|WARNING> (P2 <n>) · REVIEW.md @ head <sha7> · REPORT.md terbit · nataflow <segmen>`, ditambah baris `Umpan balik profil` bila ada. Selain itu sajikan blok berikut dan hapus baris bernilai `—`:

```markdown
### ARCHITECT — <BLOCKED | TERTAHAN>
- **Rantai**: <taskdir> · Brief <n>/<m> DONE · berhenti di brief-<NN> | di penutup
- **Sebab**: <baris matriks bagian 3 | galat kompilasi baru | verifikasi penutup MERAH | review BLOCKED>
- **Cacat eksekusi**: <brief-NN · berkas · galat> | —
- **Berkas yatim**: <path · brief penyentuh terakhir @ sha> | —
- **Review**: <PASS | WARNING | BLOCKED> · REVIEW.md @ head <sha7> | tidak dinilai (rantai terhenti)
- **Rute**: <chain.py reopen --row BRIEF → plan APPEND (remedi | perbaikan) | chain.py reopen --row CONTRACT → contract → plan APPEND | MINOR: reopen BRIEF → escalate FAST_FORWARD>
- **Umpan balik profil**: <file:baris — pola → pengganti> | —
- **Nataflow**: <segmen>
```

**Serah-terima.** `Rantai selesai — kembali ke frontend:lead di main loop.` Dilarang membuka rantai baru sendiri.

## Failure path

1. **Tree kotor sebelum dispatch pertama**: hentikan di Precondition; kotoran yang bukan milik rantai adalah kerja user.
2. **Balikan implementor absen, rusak, atau terpotong, tree bersih**: kegagalan dispatch — ulangi sebanyak `max_dispatch_retry` dengan slot sama; brief tetap `READY`.
3. **Balikan absen, rusak, atau terpotong, tree kotor**: HENTIKAN, tampilkan berkas kotor, eskalasi ke user; dilarang retry, rollback otomatis, dan commit.
4. **Commit unit gagal** (hook, lock): `land_unit.py` sudah mengembalikan status brief dan melepas index unit; ulangi sekali sesudah memeriksa penyebabnya; tetap gagal → pastikan status brief `READY` di disk (status `DONE` tanpa commit unit berkode menahan rantai sebagai fase `TERPUTUS` di Check 4), hentikan, dan serahkan riwayat git ke user. Dilarang `--no-verify`.
5. **Perintah verifikasi melewati batas waktu**: `run_verification.py` membunuh pohon prosesnya pada `--timeout` (default 300 detik) dan mencatat `TIMEOUT`. Nilainya merah dan tidak pernah dianggap hijau, juga bila baseline ikut `TIMEOUT` (berkas hasil menandainya `TIMEOUT warisan`). Langkahnya:
   - ulangi Phase 4 butir 1 **sekali** dengan `--timeout` 3× lipat;
   - masih `TIMEOUT` → `AskUserQuestion`: perbaiki perintah atau lingkungannya (`frontend:profile` REFRESH, baseline diukur ulang seperti cabang 126/127, lalu ulangi Phase 4), atau hentikan rantai (taskdir tetap `PENUTUP`, atau `chain.py abandon` atas keputusan user).

   fe tidak punya opsi "terima tidak terverifikasi", karena `validate_review.py` memvonis `TIMEOUT` sebagai `BLOCKED`.
6. **Reviewer gagal dua kali**: sebelum berhenti, bersihkan tree — hapus `REVIEW.md` yang tidak sah dan pulihkan suntingan `finding_source` yang belum ter-commit (`git restore -- <finding_source>`); lalu laporkan review tidak tuntas. `REPORT.md` tidak dipanggil.
7. **Detached HEAD, rebase, atau `git am` yang berhenti**: hentikan di Precondition; minta user kembali ke branch sah.

## STYLE

- Kalimat imperatif aktif, Bahasa Indonesia baku, istilah git dan stack dipertahankan.
- Sha ringkas 7 karakter di tabel dan Output.
- Rujuk `references/execution-protocol.md` per bagian bernomor; dilarang menyalin tabelnya ke sini.
