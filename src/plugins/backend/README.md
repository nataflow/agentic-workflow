# backend

Plugin Claude Code untuk kerja backend lintas-stack: Java Spring, Go, Node, Bun, Rust, PHP, dan
CodeIgniter 4. Tiga belas skill dan enam subagent, dengan satu gerbang masuk, `backend:tech-lead`, yang
memutuskan lane, risk level, dan taskdir dari kode sebelum satu brief ditulis atau satu berkas `src/`
disentuh. Dua pengecualian: `backend:ticket` mencatat tiket teknis kecil untuk dikerjakan nanti tanpa
menyentuh kode, dan `backend:discuss` membuka diskusi teknis read-only yang berakhir di tiket atau kesimpulan.

Plugin ini sengaja generic. Pengetahuan spesifik-repo hidup di `.claude/profile/backenddev/`, disiapkan
sekali lewat skill `profile`. Pengetahuan spesifik-stack hidup di satu adapter
`skills/profile/stacks/<stack>.md`, dipilih dari field `stack` `index.json`. Kontrak adapternya ada di
`skills/profile/stacks/_CONTRACT.md`.

| `stack` | Penanda deteksi (manifest) |
|---|---|
| `java-spring` | `pom.xml` groupId `org.springframework.boot`, atau Gradle/`libs.versions.toml` memuat `org.springframework.boot` |
| `go` | `go.mod` require langsung (bukan `// indirect`): gin, fiber, echo, chi, gorilla/mux, grpc-go |
| `node` | `package.json` `dependencies`: `@nestjs/core`, express, fastify, koa, `@hapi/hapi`, hono (tanpa penanda Bun) |
| `bun` | `elysia`, atau `hono` + `bun.lockb`/`bun.lock`/`bunfig.toml` tanpa nest/express |
| `rust` | `Cargo.toml`: axum, actix-web, rocket, warp, poem, salvo |
| `php-codeigniter` | `composer.json` require `codeigniter4/framework` |
| `php` | `composer.json` require laravel, symfony/framework-bundle, slim, laminas-mvc, yii2 |

## Instalasi

```
/plugin marketplace add <owner>/<repo>          # atau path lokal: ./path/ke/agentic-workflow
/plugin install backend@nataflow
```

Marketplace `nataflow` memuat keempat plugin repo ini. Lihat `README.md` di root repo untuk memilih
plugin dan cara keempatnya hidup berdampingan.

**Prasyarat**: `python3` ≥ 3.12 di `PATH`, `git`, dan repo git dengan `base_branch` yang jelas. Semua skrip hanya memakai stdlib. Toolchain
stack repo sendiri (build, test) dibutuhkan untuk baseline profil.

Lalu di tiap repo backend, sekali: `/backend:profile`, atau cukup ajukan permintaan kerja pertama.
`tech-lead` merutekan lane `PROFILE` lebih dulu bila profil belum ada.

## Tiga Belas Skill

| Skill | Titik masuk user | Peran |
|---|---|---|
| `backend:tech-lead` | ya | gerbang tiap permintaan: lane, risk, taskdir, re-entry |
| `backend:profile` | ya | deteksi stack dan pemindaian arsitektur ke `.claude/profile/backenddev/` |
| `backend:debug` | ya | pembuktian rantai kausal `file:line` ke `RCA.md` |
| `backend:audit` | ya | sapuan 6 konvensi arsitektur ke `backenddev/issues/` |
| `backend:document-api` | ya | endpoint nyata dipetakan ke `docs/api/` |
| `backend:ticket` | ya | tiket teknis cepat berbukti `path:baris`, lokal tanpa commit, dicerminkan ke nataflow |
| `backend:discuss` | ya (hanya user) | diskusi teknis read-only berpijak profil; penelusuran luas lewat `discuss-explorer`; keluar ke `backend:ticket` atau kesimpulan |
| `backend:architect` | ya | orkestrasi sekuensial brief READY dan review penutup |
| `backend:analyst` | — | orkestrasi rantai TASK/PRD/brief dan gerbang approval |
| `backend:task` | — | akar rantai `TASK.md` |
| `backend:system-analysis` | — | hop PRD |
| `backend:plan` | — | brief READY |
| `backend:report` | — | `REPORT.md` penutup |

Enam skill tanpa tanda "titik masuk user" ber-`user-invocable: false`. Model tetap memanggilnya lewat tool
Skill, tetapi skill itu tidak muncul di menu `/`, dan mengetik `/backend:plan` tidak menjalankan apa
pun. Untuk memulai, melanjutkan, atau memulihkan rantai, panggil `/backend:tech-lead`. Sebaliknya,
`backend:discuss` ber-`disable-model-invocation: true`: hanya jalan bila user mengetik `/backend:discuss`.

## Enam Subagent

| Agent | Tools | Peran |
|---|---|---|
| `code-explorer` | Read, Grep, Glob, Write | penelusur bukti `file:line`; menulis laporan utuh hanya ke laci `.explore/` dan membalas amplop ringkas ≤15 baris, dipagari hook `guard_bash.py` |
| `code-implementor` | Read, Grep, Glob, Edit, Write, Bash | menerapkan satu brief READY, dipagari hook `guard_bash.py` |
| `code-reviewer` | Read, Grep, Glob, Bash, Write | menilai diff merge-base terhadap kontrak gabungan brief; menulis `REVIEW.md`, dipagari hook `guard_bash.py` |
| `prd-reviewer` | Read, Grep, Glob | vonis PRD `Approved`/`Issues Found`, termasuk kesamaan PRD dengan sumber tersepakati (tiket cepat, salinan kontrak fullstack) |
| `brief-reviewer` | Read, Grep, Glob | audit helikopter seluruh brief terhadap PRD dan TASK |
| `discuss-explorer` | Read, Grep, Glob | penelusur fakta kode untuk `backend:discuss`; prompt dan balikan inline, tanpa berkas laporan |

## Lane

`tech-lead` memilih tepat satu dari tujuh lane (Keputusan 1, `skills/tech-lead/SKILL.md`). Bila lebih dari
satu cocok, presedensinya:

```
PROFILE → EXEC_BRIEF → AUDIT_SWEEP → DEFECT_RCA → PLANNING → API_DOCS → EXPLORE_FACT
```

| Lane | Rute |
|---|---|
| `PROFILE` | `profile` (GENERATE, REFRESH, atau MIGRATE) |
| `EXEC_BRIEF` | `architect` |
| `AUDIT_SWEEP` | `audit` |
| `DEFECT_RCA` | `debug` → `RCA.md`; bila `ROOT_CAUSE_CONFIRMED` → `plan` dengan `entry_mode: RCA` |
| `PLANNING` | `analyst`, termasuk perbaikan temuan `backenddev/issues/` dan `REVIEW.md` (`finding_source`) serta tiket analyst `READY` (`ticket_source`) |
| `API_DOCS` | `document-api` |
| `EXPLORE_FACT` | dijawab di Fase 1 `tech-lead`, berhenti |

Risk level: `BREAKING`, `MAJOR`, `MINOR`. Bila ragu, pilih yang lebih tinggi. `strict_mode` menaikkan satu
tingkat.

## Rantai Planning

`backend:analyst` memilih panjang rantai dari sumbu kontrak (`skills/analyst/references/chain-rules.md`
§1.2–1.4):

| Sumbu kontrak (PRD) | Chain | Lane di `TASK.md` |
|---|---|---|
| aktif | `PRD_BRIEF` | `PRD_CONVERSION` |
| nol | `BRIEF` | `DIRECT_BRIEF` |

- **Tidak ada BRD (0.31.0).** Aturan bisnis disepakati di tiket (`analyst:intake`, atau `backend:ticket` untuk
  keputusan yang terjawab satu pertanyaan), bukan di rantai ini. Sumbu bisnis (§1.1) tinggal gerbang henti: butir
  yang aktif ditanyakan sekali di Fase 1 `analyst`, jawabannya ditulis `task` sebagai `- Keputusan user: …` di
  `## Description`, dan yang tidak terjawab menutup rantai dengan vonis `BUTUH_TIKET_ANALYST` sebelum `TASK.md`
  ditulis.
- **PRD hanya untuk kontrak yang belum disepakati.** PRD terbit bila `risk: BREAKING`, bila ada delta kontrak
  (endpoint, DTO, transisi status, validasi lintas-field, permission) yang tidak tertulis konkret di sumber
  tersepakati, atau bila ada permukaan tanpa bukti `file:line`. Sumber tersepakati: `## Perubahan` kartu
  `backend:ticket`, dan salinan `CONTRACT.md` tiket delegasi fullstack. PRD yang tetap terbit menyalin delta sumber
  itu persis, tidak merundingkannya ulang; `prd-reviewer` menagih kesamaannya.
- `BREAKING` → `PRD_BRIEF`; `MAJOR` → keduanya; `MINOR` → hanya `BRIEF` (MINOR dengan sumbu kontrak aktif
  dinaikkan ke MAJOR).
- Chain hanya naik, maksimal 2 transisi per taskdir, dan maksimal 2 re-entry. Hitungannya ada di
  `## Counters` `TASK.md`, dijaga `chain_counters.py`.
- `status: APPROVED` pada PRD hanya ditulis `backend:analyst`, sesudah reviewer `Approved` dan
  persetujuan user.

## Serah Terima Eksekusi

Vonis `READY_FOR_IMPLEMENTATION` tidak langsung memberangkatkan `architect`. Konteks sesi planning sudah
menumpuk elisitasi, PRD, laporan explorer, dan brief, sedangkan `architect` bekerja mekanis di atas brief
terkunci. `tech-lead` berhenti dan menawarkan pilihan ke user:

```
a. /clear  → /model sonnet (opsional) → /backend:tech-lead lanjutkan <taskdir>
b. /compact fokus taskdir <taskdir> → /backend:tech-lead lanjutkan <taskdir>
atau balas "lanjut" untuk mengeksekusi di sesi yang sama
```

Plugin tidak dapat menjalankan `/clear`, `/compact`, atau `/model`; pilihannya milik user. Jalur lanjutan
membaca state dari disk dan langsung merutekan ke `architect` tanpa eksplorasi ulang. `/clear` paling hemat:
`architect` mulai dari konteks dasar sesi, sedangkan ringkasan `/compact` tetap terbawa di tiap gilirannya.

**Serah terima PRD (0.21.0).** Pada chain ber-PRD (`PRD_BRIEF`), PRD yang baru disetujui juga
berhenti di gerbang (vonis `analyst` `PRD_APPROVED_SERAH_TERIMA`) dengan opsi yang sama sebelum `plan` berangkat:
fase `plan` tidak membutuhkan prosa skill hulu dan proses penulisan PRD yang menumpuk di sesi itu. "lanjutkan
<taskdir>" merutekan taskdir ber-hop ledger terbuka ke `analyst`, yang melanjutkan hop `BRIEF` lewat resume.

Nuansa percakapan yang tidak tertulis di dokumen rantai dibawa `{taskdir}/JOURNEY.md`, ditulis
`skills/_common/journey.py`: satu baris per titik (`TECH_LEAD`, `PRD`, `READY`, `REVIEW`,
`ARCHITECT`), maksimal dua kalimat dan target 280 karakter (281–360 diterima dengan `WARN`; titik di backtick,
singkatan seperti `mis.`, dan `v1.` tidak memecah kalimat), maksimal 40 entri. Isinya keputusan user dan alasannya,
bukan status. Tidak ada skrip gerbang yang membacanya, dan bila bertentangan dengan disk, disk menang.

## Artefak di Repo Pengguna

```
.claude/profile/backenddev/
  index.json           project, stack, architecture, root_namespace, source_root,
                       commit_convention, base_branch, branch_convention, plugin
  stack.md · module-structure.md · domain-map.md · surface-map.md
  code-conventions.md · anti-patterns.md · invariants.md · commands.md
backenddev/
  docs/                              diabaikan git, tidak pernah di-commit (lihat di bawah)
    .gitignore                       `*` — ditulis `docs_git.py`, ikut mengabaikan dirinya
    .explore/<slug>.md               laci dispatch gerbang
    2609231200-order-refund/         <YYMMDDhhmm>-<slug>
      TASK.md  PRD.md  RCA.md
      brief-01-<unit>.md             READY → DONE | BLOCKED | SUPERSEDED
      report-01.md                   laporan brief yang gagal (ditulis architect dari amplop implementor)
      HALT.md  REVIEW.md  REPORT.md
      JOURNEY.md                     keputusan antar sesi (journey.py), bukan sumber status
      .explore/                      scratch skill hilir; laporan explorer utuh
  tickets/                           diabaikan git, tidak pernah di-commit (Langkah 40)
    .gitignore                       `*` — ditulis `ticket.py new`
    2611211030-tambah-username/      <YYMMDDhhmm>-<slug>
      TICKET.md                      DRAFT → READY (bersegel) | CANCELLED
  issues/
    README.md                        indeks temuan audit
    2026-09-23-001-issues.md
docs/api/<slug>.md
```

**Dokumen taskdir di luar git.** Isi `backenddev/docs/` hanya hidup di disk dan dicerminkan ke nataflow;
riwayat git repo hanya memuat kode, profil, laporan audit, dan dokumentasi API. Prasyarat penuh `tech-lead`
menulis penanda `backenddev/docs/.gitignore` (berisi `*`) sebelum menilai tree. Titik yang dulu dikunci
commit kini dikunci materai di disk oleh `skills/_common/doc_seal.py`: `base_commit` akar `TASK.md`,
`approved_seal` PRD, dan `sidik_kontrak` tiap brief. Repo yang sudah meng-commit dokumen taskdir
dimigrasikan sekali lewat `skills/_common/docs_git.py migrate` sesudah persetujuan user (gerbang merutekannya
otomatis; `skills/tech-lead/references/gate-lifecycle.md` bagian 0).

Skill `profile` Fase 5 menambahkan `.backenddev/` ke `.gitignore` bila belum ter-ignore, lalu melaporkannya
sebagai "Menunggu commit".

**Profil lokasi lama.** Versi sebelumnya menulis profil langsung di `.claude/profile/`. Profil lama milik
backend memicu lane `PROFILE` mode MIGRATE, yang menjalankan
`skills/profile/scripts/migrate_profile.py`. Skrip ini memindah berkas lewat `git mv`, menulis
`"plugin": "backenddev"` ke `index.json`, dan tidak meng-commit. Commit `docs: migrate backend profile`
dilakukan `tech-lead` di Fase 5. Profil lama milik plugin lain tidak dibaca dan tidak ditimpa.

## Branch dan Commit

- Branch kerja selalu bercabang dari `base_branch` profil, bukan dari HEAD aktif, dengan nama
  `branch_convention` + slug (mis. `feat/<slug>`). Gerbang berhenti bila `base_branch` kosong, HEAD detached,
  bukan repo git, atau working tree kotor di luar `.explore/`.
- Staging selalu dengan path eksplisit. `git add .`/`-A` dilarang. Push, merge, rebase, `gh pr create`,
  `branch -d`, dan pindah branch hanya dengan izin user.

| Pemilik | Yang di-commit | Yang dikunci di disk (tanpa commit) |
|---|---|---|
| `tech-lead` | profil, laporan audit, `docs/api/` | pencabutan `HALT.md` (`doc_seal.py cabut-halt`), brief `DONE` tanpa commit → `READY` (`doc_seal.py buka-done`) |
| `task` | — | akar `TASK.md` (`doc_seal.py root`) |
| `analyst` | — | approval PRD (`doc_seal.py approve`), tutup ledger (`doc_seal.py tick`), eskalasi chain |
| `plan` | penanda `OBSOLETE`/`DROPPED` di `finding_source` | batch brief (`doc_seal.py lock-briefs`) |
| `code-implementor` | `src/**` (+ `finding_source` bertanda `FIXED`), dengan pesan `commit_message` brief (`wip(...) [BLOCKED]` bila terblokir) | status brief |
| `code-reviewer` | baris indeks `backenddev/issues/README.md` | `REVIEW.md` |
| `architect` | — | `HALT.md`, koreksi status `READY → DONE` |
| `report` | — | `REPORT.md` |

`audit` dan `debug` tidak meng-commit sendiri; `system-analysis` menyerahkan draft di disk.

## Hook

`hooks/hooks.json` memasang dua hook.

**SessionStart** (`python3 hooks/detect.py --plugin backend`, matcher `startup|resume|clear|compact`,
timeout 5 detik) menyuntik blok `<backend-tech-lead-gate>` sekali per sesi. Blok itu berisi stack
terdeteksi, status profil, dan aturan bahwa `backend:tech-lead` jalan lebih dulu untuk tiap permintaan
kerja, termasuk susulan. `hooks/detect.py` identik byte-per-byte dengan milik `frontend` dan dipakai juga
oleh skrip prasyarat, sehingga vonis hook sama dengan vonis skrip.

- **Kapan menyuntik**: profil `.claude/profile/backenddev/` ada, atau salah satu manifest memuat penanda di
  tabel stack. Manifest dicari di root git, workspace terdeklarasi (npm/pnpm workspaces, `go.work`, anggota
  Cargo), `apps/*`, `packages/*`, `services/*`, dan anak langsung root, maksimal 200 kandidat. Direktori
  seperti `node_modules`, `vendor`, `docs`, `test(s)`, `examples`, dan direktori berawalan titik dilewati;
  pola workspace `.`/kosong dilewati dan manifest yang tak terbaca tidak menghentikan pemindaian. Di tempat
  lain hook diam.
- **Status profil**: ADA; di lokasi lama → MIGRATE; belum ada atau milik plugin lain → tetap lewat
  `tech-lead`, yang menawarkan GENERATE; JSON rusak, tanpa stack, stack tidak dikenal, field `plugin` asing
  pada profil sendiri, atau tidak lengkap → REFRESH.
- **Pengecualian**: tiket teknis cepat (`backend:ticket`), jawaban atas klarifikasi rute yang sudah diputuskan,
  pengetahuan umum, operasi VCS atas kerja selesai, slash command atau skill yang diketik user dan bukan milik
  plugin ini beserta susulannya (`/analyst:*`, `/product:*`, `/quickdev:*`, `/nataflow:*`, atau skill user seperti
  `/planning` dan `/discus-mode`), `/backend:discuss` yang diketik user sampai user mengizinkan keluar ke tiket
  atau kesimpulan, dan opt-out sesi dari user ("abaikan hook", "jangan lewat plugin") yang
  berlaku sampai user meminta kembali ke gerbang.
- **Opt-out `.claude/workflow`**: lihat Hidup Berdampingan.

**PreToolUse** (`python3 hooks/guard_bash.py hook`, matcher `Bash|Edit|Write`, timeout 10 detik) berlaku
untuk subagent `backend:code-implementor`, `backend:code-explorer`, dan `backend:code-reviewer`, dan menolak bila ragu (fail-closed). Implementor hanya
boleh menjalankan git read-only (`status`, `diff`, `log`, `show`, `rev-parse`, `ls-files`),
`git add <path>` eksplisit di dalam lease, `git rm [-q] [--] <path>` hanya atas baris beraksi `delete`
`## File scope` (B6), dan `git commit -m` satu baris. Rantai perintah, pipe, pengalihan,
substitusi, dan ekspansi shell (`$`, backtick, brace `{a,b}`) ditolak, begitu pula glob (`*`, `?`, `[`)
sebelum `--`, karena nama berkas hasil ekspansinya dapat menjadi flag; operator dinilai sesudah tokenisasi,
jadi `<T>` atau `->` di dalam kutip tetap satu argumen. Edit/Write hanya boleh ke path lease. Lease ditulis `architect` sebelum dispatch
(`guard_bash.py lease --brief <path>`) ke `<git-dir>/nataflow/lease-backend.json`, di luar
working tree. Isinya `## File scope` brief (ditambah daftar `delete` terpisah), berkas brief, dan `finding_source` — tanpa `report-NN.md`, yang
disimpan `architect` dari badan laporan amplop jalur gagal (37 B2). Tanpa lease,
semua Bash/Edit/Write implementor ditolak. Untuk `backend:code-explorer`, hook yang sama hanya
mengizinkan Edit/Write ke laporan `backenddev/docs/[<taskdir>/].explore/*.md`. `backend:code-reviewer` hanya
boleh git read-only (ditambah `merge-base` dan `symbolic-ref` bentuk baca — tanpa `-d`/`--delete`/`-m`, maksimal
satu argumen posisi, sehingga HEAD tidak dapat dipindah), `ls`, serta `git add`/`git commit -m` dan
Edit/Write atas `<taskdir>/REVIEW.md` dan `backenddev/issues/README.md`; `reset`, `checkout`, `push`, build,
dan test ditolak.

## Penegakan Mekanis

Tiap skill punya `skills/<skill>/scripts/check_preconditions.py` yang dijalankan sebelum fase pertamanya
(`--json` dan `--root` tersedia; exit 0 = PASS, 1 = FAIL). `tech-lead` memakai `--read-only` di Fase 0 dan
`--re-entry` di Fase 5. Primitif bersamanya ada di `skills/_common/`:

| Skrip | Peran |
|---|---|
| `_common/precondition_lib.py` | parser frontmatter, taskdir, chain, status git, profil, dan materai approval PRD (`approved_seal`); mengimpor `hooks/detect.py` |
| `_common/docs_git.py status\|ensure\|migrate` | penanda ignore `backenddev/docs/` dan migrasi sekali jalan repo lama; salinan identik dengan frontend |
| `_common/doc_seal.py root\|approve\|lock-briefs\|tick\|cabut-halt\|buka-done\|status` | materai dokumen taskdir di disk, pengganti commit dokumen |
| `_common/brief_status.py` | status brief dan penulis tunggalnya |
| `_common/run_verification.py baseline\|closing` | verifikasi baseline dan penutup, log mesin di `.explore/` |
| `_common/verify_scope.py` | diff commit/worktree terhadap `File scope` brief; kontrak brief wajib sama dengan `sidik_kontrak`-nya |
| `_common/sync_payload.py` | sinkron nataflow taskdir atau dokumen repo; `--push` memanggil server dan mencetak satu baris segmen, tanpa `--push` argumen tool per fase (lihat Sinkron nataflow) |
| `_common/nataflow_sync.py` | pustaka sinkron nataflow (config, key, mesin `--push`), salinan identik di lima lokasi |
| `_common/nataflow_client.py` | klien MCP Streamable HTTP stdlib untuk `--push`, salinan identik di lima lokasi |
| `plan/scripts/scaffold_brief.py` | kunci matriks alokasi, lalu kerangka brief |
| `plan/scripts/validate_briefs.py` | validasi batch dan per-brief, ronde review brief |
| `analyst/scripts/chain_counters.py` | plafon eskalasi, re-entry, amandemen akar, dan ronde reviewer; menolak tabel yang diturunkan tangan (log `.explore/counters-log.json`) |
| `architect/scripts/symbol_map.py` | peta simbol pada sha tertentu, dicocokkan dengan `Anchor` dan deklarasi baru di `## Steps` brief (`--brief`); mode anchor ringkas tanpa `lines` |
| `architect/scripts/close_brief.py` | satu vonis penutup per brief: sisa berkas, scope, simbol, cabut lease |
| `architect/scripts/review_diff.py` | diff utuh `<merge-base>..HEAD` (tanpa `backenddev/`, `.claude/`) ke `.explore/review/diff.patch` untuk `code-reviewer`, supaya ia tidak membaca diff per berkas lewat `git show` (B13) |
| `_common/render_prompt.py` | render template dispatcher ke `.explore/prompt/`; prompt subagent satu baris: ringkasan maksud (paragraf pertama prompt jadi) + kalimat rujukan berkas |

## Pemulihan

- **`tech-lead` Fase 3** memakai ulang taskdir yang belum tuntas. Brief BLOCKED atau `HALT.md` aktif (bukan `DICABUT`) → `PLANNING`
  pada taskdir yang sama dengan `reentry_reason`; brief READY → `architect`; dokumen DRAFT, atau hop ledger yang masih terbuka sesudah dokumen hulunya APPROVED → `analyst`.
  Taskdir tanpa ledger `## Chain` (lane `DEFECT_RCA`, backfill `EXEC_BRIEF`) dirutekan ke `plan` jalur RCA atau
  `debug`, bukan `PLANNING`. Taskdir baru hanya dibuat bila semua brief DONE/SUPERSEDED **dan** `REPORT.md`
  sudah terbit, atau bila plafon `analyst` tertembus dan user memilih merumuskan ulang permintaannya.
- **`tech-lead` Fase 5** (re-entry rantai) meng-commit artefak tingkat repo yang menunggu, lalu mengikuti tabel pengirim
  balik di `skills/tech-lead/references/gate-lifecycle.md` §6. Temuan P1 `REVIEW.md` dikerjakan di taskdir
  yang sama lewat `PLANNING` + `finding_source`.
- **`architect`** mulai dari brief READY pertama. Rantai dianggap tuntas hanya bila `REVIEW.md` dan
  `REPORT.md` sama-sama ada. `REVIEW.md` yang ujung `range:`-nya tertinggal dari commit kode terakhir dianggap basi dan
  memicu review ulang. Matriks lengkapnya ada di `skills/architect/references/lifecycle-recovery.md`.

## Sinkron nataflow (opsional)

Artefak taskdir dan dokumen repo dapat dicerminkan ke nataflow. Dokumen taskdir hanya ada di disk (tidak
di-commit), jadi nataflow satu-satunya salinannya di luar mesin ini; dokumen repo tetap ter-commit. Sinkron
tidak menulis berkas dan tidak meng-commit, dan kegagalannya tidak menahan rantai.

- **Aktif per repo** lewat `.claude/nataflow.json` (ter-commit, dibaca juga oleh `analyst`, `frontend`, dan
  `quickdev`): `url` endpoint MCP (wajib), `workspaces` (objek alias → UUID workspace;
  kosong → workspace milik key, satu entri → otomatis, lebih dari satu → user memilih saat task baru atau
  dokumen repo disinkron), `pic_id`, dan `repo` (default: remote `origin` ternormalisasi). Berkas absen → dilewati, dan prasyarat `task` mencetak `[PERINGATAN]` karena dokumen taskdir lalu
  hanya ada di disk; ada tetapi rusak (termasuk `mcp_server` lama) → `GAGAL`. MCP key di `.claude/nataflow.local.json` (`{"mcp_key": "…"}`, tidak pernah di-commit; di repo git wajib diabaikan git, bila tidak sinkron menolak berjalan). Skrip memanggil server sendiri lewat `url`; server tidak perlu didaftarkan di Claude Code.
- **Jangkar**: satu taskdir = satu workdir `backenddev:<repo>:<path taskdir>`, tertaut ke task tiket bila
  `TASK.md` membawa `ticket_source` — tiket analyst (taskdir frontend dari tiket yang sama bernaung di task itu
  juga) atau tiket `backend:ticket` — atau ke task baru dari `TASK.md`.
- **Tiket cepat**: `ticket.py sync --push` sesudah `approve` membuat atau memperbarui task beridentitas
  `{"source":"backenddev","ticket_key":<ticketdir>}` (judul H1, `summary` dari `## Ringkasan`, deskripsi kartu); tiket pernah-READY yang
  dibatalkan menjadikan task-nya `cancelled`. Tiket DRAFT tidak disinkron.
- **Yang didorong** (isi disk): `TASK.md` berakar terkunci (`base_commit`); `PRD.md` hanya `APPROVED`
  dengan materai utuh; brief yang sudah dikunci (`sidik_kontrak`), semua status; `RCA.md`, `report-NN.md`,
  `HALT.md` (termasuk yang dicabut), `REVIEW.md`, `REPORT.md`. Dokumen yang pernah tercermin tetap diperbarui
  selama berkasnya masih di disk; yang hilang dibiarkan dengan isi terakhirnya di server. `.explore/` tidak
  pernah ikut. Laporan `audit`, `docs/api/`, dan profil (ter-commit, dari `HEAD`) didorong ke workspace; yang
  dihapus dari git ditandai `removed: true`.
- **Kapan** (main loop saja, langsung saat dokumen disetujui atau tuntas — bukan di akhir rantai): `task`
  sesudah akar terkunci (semua lane); `analyst` Fase 4 sesudah PRD `APPROVED` dan Fase 6 sesudah batch brief
  terkunci (brief tidak punya approval user, kunci batch adalah titik approval-nya); `architect` sesudah
  `REVIEW.md` terbit, atau sebelum laporan penutup bila rantai berhenti sebelum review; `report` sesudah
  `REPORT.md` tertulis. `tech-lead` Fase 5 menyapu sisanya (`plan` jalur `RCA`, `debug`, dokumen repo) sesudah
  artefak repo yang menunggu di-commit, tanpa menyinkron ulang `architect` dan `analyst` yang sudah menyinkron.
  Prosedurnya di `skills/tech-lead/references/nataflow-sync.md`; subagent tidak berubah.
- **Status**: workdir `done` bila `REPORT.md` ada, `blocked` bila `HALT.md` belum dicabut atau brief `BLOCKED`, selain itu
  `active`. Task naik ke `in_progress` sejak workdir terbit (akar terkunci); task milik taskdir ini menjadi `done`
  saat `REPORT.md` terbit, sedangkan task tiket baru `done` bila seluruh workdir di bawahnya (backend maupun
  frontend, dibaca lewat `list_workdir`) sudah `done`/`abandoned`. Status task tidak pernah diturunkan.
- **Hemat token**: `sync_payload.py --push` memanggil server sendiri dan hanya mendorong dokumen yang berbeda dari manifest remote; isi dokumen tidak pernah lewat konteks model, model hanya membaca satu baris segmen.
- **Gagal tidak memblokir**: slot **Nataflow** laporan `task`, `analyst`, `architect`, `report`, dan re-entry
  `tech-lead` memuat `dilewati` atau `GAGAL: <sebab>`. Ulangi lewat `/backend:tech-lead` ("sinkron ulang taskdir <slug>").

## Hidup Berdampingan

- **frontend**: profil terpisah; plugin lain itu memakai `.claude/profile/frontenddev/`, plugin ini
  `.claude/profile/backenddev/`. Di repo
  fullstack kedua hook menyala dengan deteksinya masing-masing. backend hanya melihat `dependencies`
  server, jadi manifest frontend tidak memicunya.
- **analyst**: tiket `READY` diserahkan ke `/backend:tech-lead` lewat parameter `ticket_source`
  (path `analyst/tickets/<YYMMDDhhmm>-<slug>/TICKET.md`). `AC-{n}`/`BR-{n}` kartu dirujuk `TAC-{n}`/`TBR-{n}`;
  tiap `TAC-{n}` dipikul `SC-{n}` atau tercatat di `## Out of Scope` (`validate_doc.py` T10), dan tiket yang
  disunting sesudah approve ditolak prasyarat `task` check 7. Kontrak lengkap:
  `skills/tech-lead/references/gate-scope.md` bagian 4 B-2. Skill `backend:analyst` berbeda dari plugin
  `analyst`. Permintaan teknis kecil yang sudah jelas tidak perlu lewat analyst: `/backend:ticket` menulis
  kartu teknis di `backenddev/tickets/` yang diserahkan lewat `ticket_source` yang sama (B-2 butir 7).
- **quickdev**: permintaan `/quickdev:*` dilewati gerbang. Untuk repo yang sepenuhnya memakai quickdev,
  tulis `.claude/workflow`.
- **`.claude/workflow`**: berkas teks berisi nama plugin yang boleh menggerbangi repo, dipisah spasi, koma,
  atau baris. Bila berkas ada dan tidak memuat `backend`, hook SessionStart backend diam. Contoh: isi
  `quickdev` → hook backend dan frontend diam; isi `frontend, quickdev` → hanya frontend yang
  menyala; berkas kosong → tidak ada plugin yang boleh. Bila berkas tidak ada, hook berjalan normal.

## Keterbatasan yang Diketahui

- Filter `.explore` di gerbang git terlalu longgar (direktori ter-track bernama `.explore` ikut lolos), dan
  merge/rebase/cherry-pick yang menggantung belum dideteksi. Pastikan tree bersih sebelum memulai rantai.
- Stacktrace untuk `debug` dioper sebagai argumen shell. Tempel log dari sumber yang dipercaya saja.
- Instruksi yang dimuat sebelum membaca kode besar (sekitar 90 ribu token untuk rantai penuh).
- Hook memagari tulis `code-explorer` hanya sampai pola laci `backenddev/docs/[<taskdir>/].explore/*.md`;
  kewajiban menulis tepat ke path `Berkas laporan` dari pendispatch ditegakkan lewat prompt, bukan hook.
- Hook tidak jalan di Windows yang hanya punya `py`/`python` tanpa `python3`.
