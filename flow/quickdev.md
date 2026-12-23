# Alur Plugin `quickdev`

> `quickdev` (v0.14.0) adalah alur kerja ringan untuk repo backend, frontend, dan fullstack, terutama repo kecil yang masih awal development. Plugin ini punya tiga skill (`plan → execute → review`), tanpa taskdir, tanpa subagent, tanpa hook, tanpa profil repo, dan hanya satu skrip pengunci rencana (ditambah pustaka sinkron nataflow opsional). Setiap tugas punya **satu berkas rencana** (`plan/<task>.md`), sedangkan perubahan kodenya boleh menyentuh banyak berkas dan layer. Pakai plugin ini untuk perubahan kecil sampai menengah yang tidak butuh BRD/PRD, ledger approval, atau review subagent. Plugin ini juga cocok untuk stack yang tidak dilayani `backend`/`frontend` (Nuxt, FastAPI, Django, Rails), atau untuk kerja yang sengaja dibuat ringan di repo yang sudah memakai kedua plugin itu. Kerja berisiko (kontrak API, migrasi skema, perubahan lintas modul yang butuh jejak keputusan) sebaiknya naik ke `backend:tech-lead` atau `frontend:lead`. Sejak 0.12 (Langkah 34), `profile`, `explore`, dan `clarify` dihapus: penelusuran dan klarifikasi menjadi fase `plan`, dan perintah verifikasi dibaca dari manifest ke Section 4 rencana.

## Peta Komponen

Path relatif terhadap `src/plugins/quickdev/`.

| Komponen | Jenis | Peran singkat | Berkas |
|---|---|---|---|
| `quickdev:plan` | skill | Membaca manifest (tipe repo, perintah verifikasi), menelusuri kode terkait, mengklarifikasi celah, lalu menulis `plan/<task>.md` sebagai `DRAFT` dan menguncinya jadi `APPROVED` sesudah user menyetujui | `skills/plan/SKILL.md` |
| `quickdev:execute` | skill | Mengukur baseline segar, menerapkan langkah rencana, memverifikasi dengan perintah Section 4, dan memperbaiki regresi dalam cakupan rencana | `skills/execute/SKILL.md` |
| `quickdev:review` | skill | Menilai diff sejak `Base-Commit` terhadap rencana dan konvensi kode di sekitarnya dalam 7 dimensi, tanpa mengubah berkas, lalu menawarkan commit hasil eksekusi atas pilihan user (Q2) | `skills/review/SKILL.md` |
| `plan_lock.py` | script | Pengunci rencana: sidik Section 1–5 (`Plan-Hash`, `Hash-Scope: body`), penurunan mode eksekusi (termasuk predikat tree bersih mode `awal`), baseline segar terikat `Base-Commit`, segel verifikasi (`Verified-Hash`/`Tree-Hash`), penulisan blok `## Execution Status`, penanda ignore direktori rencana (Q1), commit hasil eksekusi tersegel (`commit`, Q2), ringkasan naratif (`summary`), task nataflow acuan (`task`), dan sinkron nataflow beserta dokumen report dan pengecekan tipe dokumen (`sync-payload`, Q4) | `skills/_common/plan_lock.py` |
| `nataflow_sync.py` | pustaka | Config `.claude/nataflow.json`, identitas repo, argumen task/workdir/dokumen, dan diff manifest remote. Salinan identik lintas plugin | `skills/_common/nataflow_sync.py` |
| Prosedur sinkron nataflow | referensi | Satu perintah `sync-payload --push` untuk rencana (DRAFT maupun APPROVED) dan report; dipakai `plan` (Fase 4, Fase 5, unlock, sinkron ulang) dan `execute` | `skills/plan/references/nataflow-sync.md` |
| Panduan migrasi | dokumen | Pindah dari 0.11 (enam skill, profil) ke 0.12, dari 0.12 ke 0.13 (alur berantai), dari 0.13 ke 0.14 (task acuan, report), dan dari 0.14 ke 0.15 (rencana di luar git, commit hasil di akhir review) | `MIGRATION_v0.11.x_to_v0.12.0.md`, `MIGRATION_v0.12.x_to_v0.13.0.md`, `MIGRATION_v0.13.x_to_v0.14.0.md`, `MIGRATION_v0.14.x_to_v0.15.0.md` |
| Manifest plugin | konfigurasi | Nama, versi, deskripsi | `.claude-plugin/plugin.json` |

Hanya `plan` yang memakai `disable-model-invocation: true`, jadi alur selalu dimulai user dengan `/quickdev:plan`. `execute` dan `review` boleh dipanggil model supaya rantai berjalan tanpa jeda (39): approval *Setujui & eksekusi* memanggil `execute` langsung, `execute` yang `COMPLETED` memanggil `review` langsung, dan pilihan *Perbaiki semua temuan* di review memanggil `execute` (remediasi) langsung (Q5). Gerbang keduanya ada di `plan_lock.py` (`verify`/`start`/`status`), bukan di frontmatter. Status selain `COMPLETED` tetap berhenti dan menunggu user.

## Alur Utama

```mermaid
flowchart TD
    U["Permintaan user"] --> CO{"Blok gerbang backend/frontend aktif<br/>dan alur belum dipilih?"}
    CO -->|ya| ASK["AskUserQuestion: quickdev atau gerbang engineer"]
    ASK -->|"gerbang engineer"| ENG["backend:tech-lead / frontend:lead"]
    ASK -->|quickdev| PL
    CO -->|"tidak, atau /quickdev:* eksplisit"| PL["/quickdev:plan: manifest, telusur, klarifikasi"]
    PL --> DR["tulis plan/{task}.md DRAFT"]
    DR --> AP{"User setuju eksplisit?"}
    AP -->|"minta revisi"| DR
    AP -->|"Setujui & eksekusi / Setujui saja"| LK["plan_lock.py lock: APPROVED + Plan-Hash<br/>+ penanda plan/.gitignore"]
    LK --> AE{"Jawaban approval"}
    AE -->|"Setujui & eksekusi: dipanggil langsung"| EXE["quickdev:execute: start, baseline, langkah, verifikasi, close"]
    AE -->|"Setujui saja: user ketik /quickdev:execute"| EXE
    EXE --> ES{"Status penutup execute"}
    ES -->|BLOCKED| BL{"Pilihan user"}
    BL -->|"lanjut (mode resume)"| EXE
    BL -->|"revisi rencana"| UL["plan_lock.py unlock --reason"]
    UL --> DR
    BL -->|rollback| RB["Rollback hanya atas perintah eksplisit user"]
    ES -->|VERIFICATION_MANUAL_REQUIRED| MAN["User jalankan perintah manual,<br/>lalu /quickdev:execute (mode manual)"]
    MAN --> ES
    ES -->|"COMPLETED: dipanggil langsung"| RV["quickdev:review: diff sejak Base-Commit"]
    RV --> RS{"Status review"}
    RS -->|NO_CHANGES| NC["Berhenti tanpa temuan"]
    RS -->|"REVIEWED tanpa MINOR"| DONE{"Tawaran commit"}
    RS -->|"REVIEWED dengan MINOR"| MQ{"Perbaiki minor atau commit"}
    MQ -->|"perbaiki semua temuan minor: dipanggil langsung (maks 2 putaran)"| EXE
    MQ -->|"opsi commit"| DONE
    RS -->|CHANGES_REQUIRED| RQ{"AskUserQuestion"}
    RQ -->|"perbaiki semua temuan: dipanggil langsung (maks 2 putaran)"| EXE
    RQ -->|"revisi rencana"| UL
    RQ -->|"terima apa adanya"| DONE
    DONE -->|"branch aktif / branch baru"| CMT["plan_lock.py commit: berkas tersegel close saja"]
    DONE -->|"jangan dulu"| LATER["Hasil uncommitted; execute berikutnya menawarkannya lewat MILIK:"]
```

Panah plan → execute (*Setujui & eksekusi*), execute `COMPLETED` → review, dan review → execute (*Perbaiki semua temuan*) berjalan langsung; panah lain adalah **tawaran** yang menunggu user mengetik perintahnya. Tidak ada langkah persiapan tingkat repo: `plan` membaca manifest dan menelusuri kode untuk setiap tugas. Titik tengah alur ini adalah `plan/<task>.md`. Isinya, termasuk tabel perintah verifikasi Section 4, dikunci oleh sidik `Plan-Hash` saat user menyetujuinya. Setelah itu `execute` hanya boleh mengubah checkbox Section 3 dan blok `## Execution Status`. `review` menilai hasilnya terhadap rencana itu dan membuka tiga jalan: perbaiki temuan, termasuk MINOR (remediasi, maksimal 2 putaran), revisi rencana, atau terima apa adanya. Rencana tidak pernah di-commit (penanda `plan/.gitignore`, Q1); satu-satunya commit quickdev adalah hasil eksekusi yang tersegel, atas pilihan user di akhir review (Q2).

## Alur per Skill

### `quickdev:plan`

- **Pemicu / kapan dipakai**: user ingin mengerjakan fitur, bug, atau perubahan di repo lewat alur ringan.
- **Prasyarat**:
  - Permintaan menyebut area yang dapat ditelusuri.
  - Repo bisa dibaca. Untuk pencarian: `Glob`/`Grep` bila tersedia, bila tidak Bash baca-saja (`git ls-files | grep`, `grep -rn`, `rg`).
  - Izin tulis ke `plan/`.
  - `python3` 3.12+.
- **Langkah**:
  1. **Fase 0: konteks repo.** Validasi `task_name` (kebab-case). Pindai manifest di root atau `target_dir` (monorepo tanpa `target_dir` → tanyakan workspace). Tentukan tipe repo: backend, frontend, atau fullstack (butuh minimal satu berkas route server nyata). Baca perintah typecheck, lint, test, dan build dari `scripts`/konfigurasi runner; jenis tanpa runner dicatat `TIDAK_ADA`. Tandai Risiko `menyentuh DB/jaringan` atau `menulis artefak`. Tidak ada perintah yang dijalankan. Bila blok gerbang engineer ada dan `.claude/workflow` belum ada, tawarkan penanda itu (ditulis hanya atas persetujuan user).
  2. **Fase 1: telusur kode.** Tentukan **skala**:
     - `kecil`: ≤2 berkas, tanpa perubahan kontrak publik, skema, atau env → `trace_depth=1`, cukup definisi, pemanggil langsung, dan test berkas target;
     - `standar`: rantai pemanggil per layer (backend: route → middleware → service → data access → skema; frontend: page → komponen → hook/state → API client → DTO), konsumen simbol yang berubah, skema DB, env, dan test terkait.

     Setiap path dan simbol yang masuk rencana wajib terbukti (`path:baris`). Topik tidak ditemukan → perluas sekali, lalu lapor nol temuan. Simbol di > 10 modul → tanyakan modul target. Sebelum merencanakan simbol baru, cari kemampuan serupa yang sudah ada dan pakai ulang. Bugfix → akar masalah dibuktikan `path:baris`, bukan hanya gejalanya; belum terbukti → celah Fase 2. Hasil telusur tidak dilaporkan tersendiri.
  3. **Fase 2: klarifikasi.** Nol celah → fast-path tanpa pertanyaan. Ada celah → batch `AskUserQuestion` maksimal `batch_limit` (default 3, maksimal 4) dan 2 batch, dengan konteks temuan dan satu opsi `(Recommended)`. Fokus mengikuti tipe repo (backend: endpoint, payload, status code, DB, auth; frontend: navigasi, tata letak, cabang state, URL, validasi form; fullstack: boundary UI ↔ route server). Jawaban delegasi → pola yang terbukti di kode, dikonfirmasi sekali. Celah tersisa sesudah batch ke-2 → *asumsi tertulis di Section 1*, *perkecil lingkup*, atau *batal*.
  4. **Fase 3: dekomposisi dan tulis rencana.** Langkah atomik hanya untuk layer tersentuh (backend: skema → DTO → data access → service → route → test; frontend: types → API client → state → komponen → page → test), masing-masing dengan path, simbol, dan kriteria selesai; konsumen terdampak → langkah "sesuaikan konsumen".
     - Metadata: `Status: DRAFT`, `Author`, `Date`; `Nataflow-Task: <uuid>` hanya lewat `plan_lock.py task --ref … --plan` bila ada task acuan.
     - Rencana tidak di-commit: `lock` menulis penanda `<plan_dir>/.gitignore` (`*`, mengabaikan dirinya sendiri) bila direktorinya belum diabaikan, kecuali rencana di root repo atau direktorinya memuat berkas ter-track selain rencana quickdev (`PERINGATAN`).
     - Isi: Section 1 Overview & Objectives (akar masalah bugfix, keputusan klarifikasi, asumsi, acceptance criteria `AC-<n>`, `Alternatif ditolak` bila ada lebih dari satu pendekatan, out of scope), 2 Architecture & Layer Impact (modul berbukti `path:baris`, kemampuan existing yang dipakai ulang, berkas acuan konvensi, risiko kompatibilitas mundur/data existing/konkurensi/keamanan/performa atau `-`), 3 Atomic Implementation Steps (checkbox `- [ ]`), 4 Verification & Testing Strategy (tabel `Jenis | Perintah | Cwd | Risiko` + skenario happy path, error/validasi, batas nilai, dan edge case yang dipetakan ke `AC-<n>`), 5 Rollback & Contingency (bila `include_rollback`).
  4a. **Task acuan (Fase 0 butir 1a, 41 D1).** User menyebut task nataflow (`#12` atau UUID) → `plan_lock.py task --ref` membacanya lewat `get_task`; judul dan description menjadi `task_spec`. `TASK FAIL` → *Sebutkan task lain* · *Lanjut tanpa task acuan* · *Batal*. Sesudah rencana ditulis, `task --ref <uuid> --plan` menautkannya (`Nataflow-Task`, hanya saat DRAFT, tidak bisa diganti). quickdev tidak pernah membuat task baru atau mengubah isi task acuan.
  5. **Fase 4: approval gate.** Lebih dulu cerminkan draf ke nataflow (prosedur sinkron, 41 D2) supaya user bisa membacanya di sana; `GAGAL` menahan approval sampai user memilih *Coba lagi* atau *Lanjut tanpa cermin nataflow*. Lalu Sajikan ringkasan gerbang 3–4 kalimat beserta path rencana (bukan daftar langkah), sebut alternatif yang ditolak dan perintah bertanda DB/jaringan, tutup dengan baris yang meminta user membaca rencana lengkap, lalu `AskUserQuestion`: *Setujui & eksekusi (Recommended)*, *Setujui saja*, atau *Revisi (sebut poinnya)*. Persetujuan mencakup izin menjalankan perintah Section 4 kecuali yang bertanda DB/jaringan.
     - User minta revisi → perbarui rencana, tetap `DRAFT`, cerminkan ulang, ajukan ulang.
     - User minta revisi pada rencana yang sudah dieksekusi → langkah yang teksnya berubah dikembalikan ke `- [ ]`.
     - User setuju → jalankan `plan_lock.py lock --plan … --answer -` dengan jawaban user apa adanya lewat heredoc berkutip (`<<'QD_EOF'`).
  6. **Fase 5.** Setelah `LOCK PASS` (baris `INFO:`/`PERINGATAN:` penanda ignore disalin ke baris `GIT:`), sinkron nataflow (`references/nataflow-sync.md`), lalu set status `PLAN_APPROVED`. Tidak ada commit. *Setujui & eksekusi* → panggil `quickdev:execute` langsung lewat tool `Skill`; *Setujui saja* → tawarkan `/quickdev:execute`.
  7. **Rute sinkron ulang.** "sinkron ulang `<plan_path>`" hanya menjalankan prosedur sinkron atas rencana yang sudah ada, lalu menutup dengan `SINKRON — <plan_path> · nataflow <segmen>`, tanpa menyentuh rencana.
- **Subagent yang didispatch**: Tidak ada.

```mermaid
flowchart TD
    P0["Fase 0: manifest, tipe repo, perintah verifikasi"] --> P1["Fase 1: telusur kode (kecil / standar)"]
    P1 --> P2{"Fase 2: ada celah?"}
    P2 -->|tidak| P3["Fase 3: tulis plan/{task}.md Status DRAFT"]
    P2 -->|ya| Q["AskUserQuestion, maks 2 batch"]
    Q -->|"terjawab, atau asumsi dipilih user"| P3
    Q -->|"dibatalkan"| TH["PLAN — TERTAHAN, tanpa berkas"]
    P3 --> CD["Fase 4: cermin draf ke nataflow (GAGAL → coba lagi / lanjut tanpa cermin)"]
    CD --> P4{"Fase 4: jawaban user"}
    P4 -->|revisi| P3
    P4 -->|setuju| LK["plan_lock.py lock"]
    LK -->|"LOCK FAIL"| FIX["Perbaiki sebab, jangan tulis APPROVED dengan tangan"]
    FIX --> LK
    LK -->|"LOCK PASS"| SY["Sinkron nataflow, PLAN_APPROVED"]
    SY -->|"Setujui & eksekusi"| OK["Panggil quickdev:execute langsung"]
    SY -->|"Setujui saja"| OF["Tawarkan /quickdev:execute"]
```

- **Output / artefak**: `plan/<task>.md` berstatus `APPROVED`, dengan `Approved-At`, `Approval` (kutipan jawaban user), `Hash-Scope: body`, dan `Plan-Hash` yang ditulis skrip. Ringkasan terminal memuat `TIPE`, `KLARIFIKASI`, `VERIFIKASI`, dan `KUNCI: Plan-Hash <12 hex>`. Status: `PLAN_APPROVED`.
- **Gerbang & commit**:
  - `Status: APPROVED` hanya boleh ditulis oleh `plan_lock.py lock`.
  - Skill tidak menjalankan perintah verifikasi, build, test, atau migrasi.
  - Section 1–5 rencana yang sudah `APPROVED` tidak boleh diubah langsung. Revisi harus lewat `unlock --reason`, lalu revisi, lalu `lock` lagi. Blok `## Execution Status` dipertahankan.
  - Rencana format lama (tanpa `Plan-Hash`) harus di-`unlock` dan disetujui ulang.
  - Skill tidak meng-commit, men-stage, atau men-stash apa pun; rencana diabaikan git dan tercermin ke nataflow.
- **Lanjut ke**: `quickdev:execute` (`plan_path=<plan_dir>/<task_name>.md`), langsung atau lewat tawaran sesuai jawaban approval.

### `quickdev:execute`

- **Pemicu / kapan dipakai**: rencana sudah `APPROVED`. Skill yang sama dipanggil ulang untuk melanjutkan kerja (`resume`), mencatat verifikasi manual (`manual`), atau memperbaiki temuan review (`remediasi`).
- **Prasyarat**:
  - `plan_lock.py verify` → `VERIFY PASS`.
  - Pagar working tree sesuai mode, lihat tabel mode di bawah.
  - Runtime dan toolchain aktif.
  - Tool `Edit`/`Write`/`Bash` dan `python3` 3.12+.
- **Langkah**:
  1. **Fase 0.** Jalankan `plan_lock.py start --plan <plan_path>` (tambah `--findings --findings-text -` bila `review_findings` diisi; teks bebas selalu lewat stdin dengan heredoc berkutip) sebelum mengubah apa pun. `plan_path` kosong → diambil dari ringkasan quickdev terakhir di percakapan, atau dari `plan/*.md` lewat `status --json`. Skrip menjalankan `verify`, menurunkan mode, dan menulis blok `## Execution Status`.

     | Keadaan rencana | Mode | Tindakan |
     |---|---|---|
     | `verify` FAIL | — | berhenti, ke `quickdev:plan` |
     | tanpa blok, nol `[x]`, tree bersih selain direktori rencana | `awal` | `Base-Commit` = HEAD atau `none`; baseline segar sebelum mutasi pertama |
     | tanpa blok, nol `[x]`, tree kotor atau bukan repo git | — | `START FAIL` **sebelum** blok ditulis. Seluruh kotoran hasil rencana lain yang `COMPLETED` dan segelnya cocok → baris `MILIK: <rencana>`, `execute` menawarkan `plan_lock.py commit --plan <rencana>` lalu `start` ulang (Q2); selain itu user commit/stash lalu memanggil ulang |
     | blok `IN_PROGRESS`/`BLOCKED`, ada `[x]` tanpa blok, blok terminal dengan langkah `[ ]` baru, atau segel penutup basi | `resume` | pagar tree ke berkas Section 3; batalkan centang terakhir yang berkasnya tidak berubah; lanjut dari `[ ]` pertama dengan edit idempoten; semua `[x]` → langsung Fase 3 |
     | blok `IN_PROGRESS`/`BLOCKED` dengan `Remediation-State: OPEN` | `remediasi` lanjutan | temuan dicetak ulang dari `Findings-<n>`; ronde tidak bertambah |
     | blok `COMPLETED` + `--findings` | `remediasi` | petakan temuan ke berkas Section 3; `Remediation-Round` +1, `Remediation-State: OPEN`, plafon 2 |
     | blok `VERIFICATION_MANUAL_REQUIRED`, semua `[x]`, segel cocok | `manual` | `AskUserQuestion`: lolos → `confirm`; gagal → `close --status BLOCKED --blocked-step verifikasi` |
     | blok `COMPLETED`, semua `[x]`, segel cocok, tanpa temuan | `selesai` | tidak ada kerja, tawarkan `review` |

     `start` mencetak `PERINGATAN:` bila `Base-Commit` bukan leluhur HEAD, `INFO:` bila HEAD maju, `BASELINE:` bila baseline segar sudah terkunci, dan baris penanda ignore bila rencana dikunci versi lama (Q1). Mode `awal`: perintah Section 4 bertanda `menyentuh DB/jaringan` ditanyakan sekali (*Jalankan* · *Lewati*), lalu semua perintah dijalankan sebelum mutasi dan ringkasannya dikunci lewat `plan_lock.py baseline`.
  2. **Fase 1: loop per langkah** (atau per temuan pada mode remediasi). Edit berkas mengikuti berkas acuan konvensi di Section 2 rencana, periksa sintaks dan impor, lalu centang `- [x]`. Bila terjadi error dan `stop_on_error=true`, jalankan `close --status BLOCKED --blocked-step <n>`. `stop_on_error=false` melanjutkan langkah yang tidak bergantung pada langkah gagal, lalu menutup `BLOCKED` di langkah gagal pertama. Kerja parsial dibiarkan di working tree.
  3. **Fase 2: test.** Lengkapi skenario Section 4 (happy path, error/validasi, batas nilai, edge case), tetapi hanya di berkas test yang tercantum di rencana. Skenario tanpa berkas test dicatat sebagai celah rencana. Framework test baru tidak boleh dipasang.
  4. **Fase 3: full verification gate.** Jalankan perintah tabel Section 4 dari `Cwd`, masing-masing dengan timeout 300000 ms. Perintah bertanda DB/jaringan yang belum diizinkan di pemanggilan ini ditanyakan lewat `AskUserQuestion`; migrasi tidak pernah dijalankan. Lint `--fix` hanya boleh untuk berkas yang disentuh. Pembanding: baseline segar (`BASELINE:`); tanpa baseline tercatat, galat di luar berkas rencana = `UNVERIFIED`. Galat dicocokkan per berkas + aturan/nama test, tanpa nomor baris:
     - pembanding `PASSED` → galat apa pun sekarang = regresi;
     - pembanding `FAILED` → galat yang tercatat (jumlahnya tidak bertambah) = bawaan, galat lain = regresi;
     - pembanding `SKIPPED`, `TIMEOUT`, atau baseline absen → tidak ada pembanding; bila gagal karena lingkungan, hasil akhirnya `VERIFICATION_MANUAL_REQUIRED`.

     Regresi di berkas Section 3 diperbaiki, maksimal `max_fix_iterations` kali (default 3). Regresi yang menuntut berkas di luar Section 3 → `BLOCKED`.
  5. **Fase 4.** Jalankan `close --status COMPLETED|VERIFICATION_MANUAL_REQUIRED --verification -`. Skrip menolak `COMPLETED` bila masih ada `- [ ]`, menutup ronde remediasi yang `OPEN`, dan menyegel `Verified-Hash` + `Tree-Hash`. Lalu `summary --summary -` menulis ringkasan naratif 1–3 kalimat ke blok (`Summary`, pembuka report; segel tidak basi). Susun laporan, lalu `COMPLETED` (termasuk `COMPLETED (manual)` dan putaran remediasi) memanggil `quickdev:review` langsung lewat tool `Skill`, dengan perubahan dibiarkan uncommitted.
  6. **Sinkron nataflow.** Sesudah **tiap** `close`/`confirm` yang PASS (termasuk `BLOCKED` di Fase 0, 1, 3, dan Failure path), prosedur sinkron mendorong rencana beserta blok eksekusinya dan dokumen report `quickdev.report` (`<task>.report.md`: ringkasan naratif, AC, checklist, berkas berubah sejak `Base-Commit`, verifikasi, temuan review), lalu menggeser task ke `done` saat `COMPLETED*`. Hasilnya baris `NATAFLOW:` ringkasan, disalin apa adanya (Q4); `GAGAL` tidak mengubah status terminal.
- **Subagent yang didispatch**: Tidak ada.

```mermaid
flowchart TD
    S["plan_lock.py start"] --> V{"verify PASS?"}
    V -->|tidak| F1["Berhenti, kembali ke quickdev:plan"]
    V -->|ya| M{"Mode dari berkas rencana"}
    M -->|"tree kotor / bukan git"| SF["START FAIL tanpa menulis blok<br/>MILIK: → tawarkan commit hasil rencana lain<br/>selain itu user commit/stash lalu panggil ulang"]
    M -->|awal| A["Base-Commit = HEAD atau none<br/>izin perintah DB/jaringan, baseline segar"]
    M -->|"resume (termasuk verifikasi basi)"| R["Pagar tree ke berkas Section 3<br/>lanjut dari langkah kosong pertama"]
    M -->|remediasi| RM["Petakan review_findings ke Section 3<br/>Remediation-Round +1 (lanjutan: tetap), plafon 2"]
    M -->|manual| MN{"Verifikasi manual lolos?"}
    M -->|selesai| SL["Tawarkan quickdev:review"]
    MN -->|ya| CF["plan_lock.py confirm: COMPLETED (manual)"]
    MN -->|gagal| CB["close BLOCKED, blocked-step verifikasi"]
    A --> L["Loop langkah: edit berkas, centang checkbox"]
    R --> L
    RM --> L
    L --> LE{"Error langkah?"}
    LE -->|"ya dan stop_on_error"| BL["close BLOCKED"]
    LE -->|tidak| T["Fase 2: lengkapi test yang direncanakan"]
    T --> VF{"auto_verify?"}
    VF -->|false| VM["close VERIFICATION_MANUAL_REQUIRED"]
    VF -->|true| RUN["Perintah Section 4 (timeout 5 menit)<br/>dibanding baseline segar"]
    RUN -->|"lingkungan belum siap"| VM
    RUN --> RG{"Regresi baru?"}
    RG -->|tidak| OK["close COMPLETED, panggil quickdev:review langsung"]
    RG -->|"ya, di berkas Section 3"| FX["Perbaiki, maks max_fix_iterations"]
    FX --> RUN
    FX -->|"plafon habis"| BL
    RG -->|"ya, di luar Section 3"| BL
```

- **Output / artefak**:
  - Kode dan test yang berubah, dibiarkan uncommitted.
  - `plan_path` dengan checklist tercentang dan blok `## Execution Status` (`Status`, `Base-Commit`, `Remediation-Round`, `Remediation-State`, `Findings-<n>`, `Baseline`, `Baseline-Commit`, `Verification`, `Blocked-Step`, `Verified-Hash`, `Tree-Hash`, `Timestamp`).
  - Ringkasan maksimal 17 baris.
  - Status: `COMPLETED` | `VERIFICATION_MANUAL_REQUIRED` | `BLOCKED`.
- **Gerbang & commit**:
  - Rencana wajib lolos `verify`.
  - Di `plan_path`, hanya baris checkbox Section 3 dan blok eksekusi yang boleh berubah. Blok itu hanya ditulis `plan_lock.py`.
  - Perbaikan dibatasi ke berkas Section 3.
  - Skill **tidak meng-commit hasilnya sendiri dan tidak merge**. Satu-satunya commit adalah hasil rencana lain yang sudah `COMPLETED` (baris `MILIK:`), atas pilihan user.
  - Rollback (`git checkout`, `reset`, `stash`, hapus berkas) hanya dengan persetujuan eksplisit user.
- **Lanjut ke**:
  - `COMPLETED` → `quickdev:review`, dipanggil langsung.
  - `VERIFICATION_MANUAL_REQUIRED` → user menjalankan perintah manual, lalu `quickdev:execute` (mode `manual`).
  - `BLOCKED` → `quickdev:execute` (mode `resume`, atau `remediasi` lanjutan bila ronde masih `OPEN`), `quickdev:plan` (revisi), atau rollback.

### `quickdev:review`

- **Pemicu / kapan dipakai**: dipanggil langsung oleh `execute` yang `COMPLETED`/`COMPLETED (manual)`, atau diketik user (`/quickdev:review`), untuk menilai diff sebelum hasilnya di-commit.
- **Prasyarat**:
  - `plan_lock.py verify` → PASS.
  - `plan_lock.py status --json` → `execution.Status` ∈ {`COMPLETED`, `COMPLETED (manual)`} dan `consistent: true`. `consistent: false` mencakup segel basi (kode atau rencana berubah sesudah `close`) → kembali ke `execute` mode `resume`.
  - Direktori kerja adalah repo git yang valid.
  - Minimal satu berkas berubah di luar `plan/`. Bila nol, hasilnya `NO_CHANGES`.
  - Rencana ada.
  - `python3` 3.12+.
- **Langkah**:
  1. **Fase 1: diff.**
     - Tetapkan `<BASE>`: `base_ref`, lalu `Base-Commit`, lalu `HEAD`. Untuk `Base-Commit: none`, pakai tree kosong. `base_drift` ≠ `-` (base bukan leluhur HEAD) tanpa `base_ref` → berhenti dan tanyakan `base_ref` ke user.
     - Kumpulkan berkas tracked (`git diff <BASE>`) dan untracked (`git ls-files --others --exclude-standard`), tanpa `plan/` (dan `Profile:` rencana 0.11 bila tercatat). Ambil diff `-U3`.
     - Terapkan filter `scope_paths`.
     - Bila review jalan di sesi yang sama dengan `execute`, tandai `sesi-sama=ya`.
  2. **Fase 2: kontrak pembanding.** Ekstrak langkah, berkas target, strategi verifikasi, dan `AC-<n>` Section 1 (bila ada) dari rencana; dimensi Kualitas Test menagih bukti tiap `AC-<n>`. Rekonstruksi konvensi dari Section 2 rencana dan berkas sejenis di direktori yang sama, masing-masing dengan bukti `path:baris` di luar diff. Hitung selisih dua arah: *scope creep* (berkas berubah tapi tidak direncanakan) dan *langkah terlewat* (direncanakan tapi tidak berubah).
  3. **Fase 3: tujuh dimensi.** Setiap dimensi wajib diberi vonis `CLEAN` atau daftar temuan:
     1. Korektness Logika
     2. Kepatuhan Kontrak Plan
     3. Konvensi Repo & Layer (temuan mengutip bukti pembanding di luar diff)
     4. Keamanan
     5. Error Handling
     6. Kualitas Test
     7. Regresi Cakupan (wajib mencari pemanggil secara nyata)
  4. **Fase 4: verifikasi bukti.** Buka ulang tiap baris kandidat temuan dan buang yang tidak terbukti. Beri severity `BLOCKER`/`MAJOR`/`MINOR`, deduplikasi, dan tulis rekomendasi imperatif (tanpa patch).
  5. **Fase 5: status.** Hasilnya `CHANGES_REQUIRED` bila ada minimal satu BLOCKER/MAJOR, atau MINOR dengan `strict=true`. Selain itu `REVIEWED`.
     - `CHANGES_REQUIRED` → `AskUserQuestion`: *Perbaiki semua temuan — remediasi putaran n+1/2 (Recommended)*, *Revisi rencana*, atau *Terima apa adanya*. Opsi pertama tidak ditawarkan bila `remediation_round` sudah 2.
     - `REVIEWED` dengan minimal satu temuan MINOR dan putaran < 2 → satu `AskUserQuestion` gabungan: *Perbaiki semua temuan minor (Recommended)* · *Commit di branch aktif* · *Commit di branch baru* · *Jangan dulu*.
     - **Remediasi berantai (Q5, membalik 39 A3)**: opsi perbaiki langsung memanggil `quickdev:execute <plan_path>` lewat tool `Skill`; `execute` mengambil temuan dari laporan ini sebagai `review_findings`, lalu memanggil review ulang sesudah `COMPLETED`. Review sendiri tetap tidak menyunting kode.
     - `REVIEWED` tanpa MINOR (atau plafon habis), atau *Terima apa adanya* → **tawaran commit** (Q2): subjek usulan `<feat|fix>: <tujuan Section 1> (#<kode task>)` (atau konvensi `git log` repo), lalu `AskUserQuestion`: *Commit di branch aktif (Recommended)* · *Commit di branch baru* · *Jangan dulu*. Dua opsi pertama menjalankan `plan_lock.py commit --plan <plan_path> --message - [--branch <nama>]`; hasilnya di baris `COMMIT:` ringkasan. Merge dan push tetap milik user.
     - Ringkasan memuat `NATAFLOW:`: segmen `execute` terakhir di percakapan apa adanya, atau `tidak diketahui (sesi baru)` beserta perintah sinkron ulang (Q4).
- **Subagent yang didispatch**: Tidak ada. Konsekuensinya, independensi review bergantung pada sesi. README menyarankan menjalankan ulang `/quickdev:review` di sesi baru untuk putaran terakhir.

```mermaid
flowchart TD
    R0["Precondition: verify + status --json"] -->|"status bukan COMPLETED atau consistent false"| BK["Kembali ke quickdev:execute"]
    R0 -->|"verify FAIL"| BP["Kembali ke quickdev:plan"]
    R0 -->|lolos| R1["Fase 1: diff sejak BASE, tracked + untracked"]
    R1 -->|"nol berkas"| NC["NO_CHANGES"]
    R1 --> R2["Fase 2: kontrak plan + konvensi berbukti, selisih dua arah"]
    R2 --> R3["Fase 3: tujuh dimensi"]
    R3 --> R4["Fase 4: verifikasi bukti + severity"]
    R4 --> R5{"Ada BLOCKER/MAJOR,<br/>atau MINOR dengan strict?"}
    R5 -->|tidak| RV["REVIEWED"]
    RV -->|"ada MINOR, putaran < 2"| MN{"Perbaiki minor atau commit"}
    MN -->|"perbaiki semua temuan minor"| EXE
    MN -->|"opsi commit"| OF
    RV -->|"tanpa MINOR"| OF{"Tawaran commit"}
    OF -->|"branch aktif / branch baru"| CM["plan_lock.py commit --message - [--branch]"]
    OF -->|"jangan dulu"| UC["Hasil tetap uncommitted"]
    R5 -->|ya| CR{"CHANGES_REQUIRED: pilihan user"}
    CR -->|"perbaiki semua temuan (bila belum 2 putaran)"| EXE["Skill quickdev:execute (remediasi)<br/>temuan dari laporan ini, lalu review ulang"]
    CR -->|"revisi rencana"| PL["quickdev:plan (unlock, revisi, lock)"]
    CR -->|"terima apa adanya"| OF
```

- **Output / artefak**: laporan terminal, tanpa berkas; ditambah satu commit hasil bila user memilihnya. Isinya blok per temuan (Lokasi, Bukti, Dimensi, Dampak, Rekomendasi), tabel cakupan 7 dimensi, dan ringkasan maksimal 17 baris. Status: `REVIEWED` | `CHANGES_REQUIRED` | `NO_CHANGES`.
- **Gerbang & commit**:
  - Tidak mengubah berkas. Git yang boleh dipakai hanya `diff`, `status`, `log`, `ls-files`, `rev-parse`, dan `hash-object -t tree /dev/null`. Dari `plan_lock.py` hanya `verify` dan `status`, ditambah `commit` sesudah jawaban eksplisit user atas tawaran commit.
  - Rencana dan checklist tidak boleh diubah.
  - Severity tidak boleh diturunkan demi mendapat `REVIEWED`.
- **Lanjut ke**: `execute` (remediasi), `plan` (revisi), user (merge/push), atau tidak ada (`NO_CHANGES`).

## Subagent

Tidak ada. README menyebutkan "semua kerja berlangsung di percakapan utama", dan `plugin.json` menegaskan "tanpa taskdir, subagent, maupun profil repo". Akibatnya:

- tidak ada reviewer independen seperti di `backend`/`frontend`;
- `review` hanya menandai `sesi-sama=ya` bila jalan di sesi yang sama dengan `execute` (selalu begitu saat dipanggil langsung oleh `execute`), lalu menyarankan putaran terakhir di sesi baru.

## Hooks & Guard

**Hooks: tidak ada.** quickdev tidak punya `hooks/`. Hook SessionStart milik `backend` dan `frontend` menyuntik blok gerbang (`<backend-tech-lead-gate>` / `<frontend-lead-gate>`) di repo yang manifestnya cocok. Teks gerbang itu (`hooks/gate_text.py` di kedua plugin) mengecualikan permintaan yang memanggil atau melanjutkan `/quickdev:*`.

**Guard dan pengaman lain:**

| Guard | Mekanisme |
|---|---|
| Titik masuk oleh user | `disable-model-invocation: true` hanya di `plan`. `execute` dipanggil `plan` hanya atas jawaban *Setujui & eksekusi*; `review` dipanggil `execute` hanya sesudah `COMPLETED`; `execute` (remediasi) dipanggil `review` hanya atas pilihan *Perbaiki semua temuan* / *Perbaiki semua temuan minor* (Q5), berplafon 2 putaran |
| Koeksistensi | Blok gerbang engineer + `/quickdev:*` eksplisit → lanjut. Permintaan baru tanpa pilihan alur → tanya sekali (quickdev atau gerbang engineer). Dilarang memakai `backend:*`/`frontend:*` sebagai pengganti langkah |
| Penanda `.claude/workflow` | Berkas ini ada tetapi tidak memuat `quickdev` → skill melapor dan bertanya dulu sebelum lanjut |
| Kunci rencana (`plan_lock.py`) | Sidik sha256 atas `## 1.` sampai sebelum `## Execution Status` (CRLF → LF, spasi ujung dibuang, `[x]` dihitung sebagai `[ ]`), ditandai `Hash-Scope: body`. Heading dan checklist di dalam code fence diabaikan; fence tak tertutup → FAIL. Rencana 0.4.0 tanpa `Hash-Scope` dan rencana 0.5–0.11 ber-`Hash-Scope: profile+body` (sidik ditambah baris `Profile:`) diverifikasi dengan rumusnya masing-masing. `execute`/`review` menolak rencana yang sidiknya berbeda |
| Perintah verifikasi terkunci | Tabel Section 4 ikut disidik, jadi perintah yang dijalankan `execute` adalah perintah yang disetujui user |
| Penulisan atomik | `Plan.save()` menulis ke berkas sementara lalu `os.replace`, jadi sesi yang putus tidak meninggalkan rencana setengah tertulis. Mode berkas asli dipertahankan; isi yang tidak berubah tidak ditulis ulang |
| Pagar working tree | Mode `awal`: `start` sendiri menolak tree kotor di luar direktori rencana (dan `Profile:` rencana 0.11 bila tercatat) **sebelum** menulis `Base-Commit`. Mode `resume`/`remediasi`: perubahan hanya di berkas Section 3 dan `plan/` |
| Pagar cakupan perbaikan | Perbaikan regresi dan temuan review hanya di berkas Section 3. Di luar itu → `BLOCKED` |
| Plafon | `max_fix_iterations` (default 3) per eksekusi. `REMEDIATION_CAP = 2` putaran remediasi (`start --findings` menolak putaran ke-3); ronde yang terputus dilanjutkan tanpa menambah hitungan |
| Baseline aman | `plan` tidak menjalankan perintah apa pun. `execute` menanyakan perintah bertanda `menyentuh DB/jaringan` sebelum dijalankan, timeout 5 menit per perintah, migrasi/pengubah data tidak pernah dijalankan |
| Baseline terikat commit | `plan_lock.py baseline` hanya menerima ringkasan di HEAD = `Base-Commit` dengan tree bersih, satu-satunya pembanding regresi. Galat dicocokkan tanpa nomor baris |
| Segel verifikasi | `close` menyegel `Verified-Hash` (= `Plan-Hash`) dan `Tree-Hash` (isi berkas yang berbeda dari `Base-Commit` + untracked). Berubah sesudahnya → `consistent: false`, `confirm` FAIL, `start` → `resume` |
| Teks bebas lewat stdin | Nilai `-` dibaca dari stdin (heredoc `<<'QD_EOF'`), satu per panggilan; `--blocked-step` dirapatkan satu baris; kunci metadata/blok ganda → FAIL |
| Review tanpa mutasi berkas | Hanya perintah git baca dan `plan_lock.py verify`/`status`; `commit` hanya sesudah jawaban eksplisit user atas tawaran commit |
| Rencana di luar git | `lock`/`start` menulis penanda `<plan_dir>/.gitignore` (`*`); dilewati bila sudah diabaikan, rencana di root repo, atau direktori berbagi berkas ter-track lain |

**Subperintah `plan_lock.py`:**

| Subperintah | Dipanggil oleh | Syarat | Efek |
|---|---|---|---|
| `lock` | `plan` Fase 4 | `Status: DRAFT`, `--answer` tidak kosong, Section 3 punya checkbox, Section 1–5 tidak kosong, fence tertutup | Tulis `Status: APPROVED`, `Approved-At`, `Approval` (dikutip, maks 300 karakter), `Hash-Scope: body`, `Plan-Hash`; lalu penanda `<plan_dir>/.gitignore` beserta baris `INFO:`/`PERINGATAN:` (Q1) |
| `verify` | Precondition `execute`/`review`; juga dijalankan di dalam `start`/`baseline`/`close`/`confirm` | `APPROVED`, `Plan-Hash` ada dan sama dengan sidik sekarang (sesuai `Hash-Scope`) | `VERIFY PASS` / `VERIFY FAIL` |
| `start` | `execute` Fase 0 | `verify` lolos. Mode `awal` butuh repo git dan tree bersih di luar direktori rencana. Remediasi baru butuh `COMPLETED`, `--findings-text`, dan putaran < 2 | Menurunkan mode, menulis blok (`IN_PROGRESS`, `Base-Commit`, `Remediation-Round`, `Remediation-State`, `Findings-<n>`). `Base-Commit` tidak pernah ditimpa. Bila `Base-Commit` belum ada saat resume, diisi dengan `Base-Note`. Mencetak `TEMUAN:`, `PERINGATAN:`, `INFO:`, `BASELINE:`, dan memastikan penanda ignore (rencana versi lama). `START FAIL` tree kotor yang seluruhnya hasil rencana lain `COMPLETED` bersegel cocok → baris `MILIK: <rencana>` (Q2) |
| `baseline` | `execute` Fase 0 (mode `awal`) | Blok `IN_PROGRESS`, HEAD = `Base-Commit`, tree bersih, ringkasan tidak kosong | Tulis `Baseline` (maks 600 karakter) dan `Baseline-Commit` |
| `close` | `execute` (penutupan / BLOCKED) | Blok berstatus `IN_PROGRESS`, atau `VERIFICATION_MANUAL_REQUIRED` → `BLOCKED` | Tulis status terminal, `Verification`, `Blocked-Step`. Menolak `COMPLETED` bila masih ada `[ ]`. `BLOCKED` butuh `--blocked-step`. `COMPLETED`/`VERIFICATION_MANUAL_REQUIRED` menyegel `Verified-Hash` + `Tree-Hash` dan menutup ronde remediasi |
| `summary` | `execute` sesudah tiap `close` | Blok sudah ditutup (bukan `IN_PROGRESS`), teks 1–600 karakter | Tulis `Summary` (pembuka dokumen report). `start` putaran berikutnya mengosongkannya |
| `confirm` | `execute` mode `manual` | Semua `[x]`, blok `VERIFICATION_MANUAL_REQUIRED`, jawaban user tidak kosong, segel cocok | `COMPLETED (manual)` + `Manual-Confirmation` |
| `status` | `review` (`--json`) | — | Ringkasan: `hash_ok`, `hash_scope`, `profile` (rencana 0.11; `-` untuk rencana baru), jumlah langkah, `remediation_round`/`remediation_open`/`open_findings`, `base_drift`/`commits_since_base`, `baseline`, `consistent`/`inconsistency` (termasuk segel basi), blok eksekusi |
| `commit` | `review` Fase 5 (tawaran commit), `execute` Failure path 7 (`MILIK:`) | `verify` lolos, blok `COMPLETED*`, `consistent`, repo git, `--message` tidak kosong; `--branch` sah dan belum ada | Stage berkas yang disegel `close` (berbeda dari `Base-Commit`, tanpa direktori rencana) yang masih uncommitted, ditambah berkas rencana bila masih ter-track; `add -A` + `commit --only`. `--branch` → `checkout -b` lebih dulu. `COMMIT SKIP` bila semua sudah ter-commit; `COMMIT GAGAL` (exit 3) beserta perintah manual (Q2) |
| `unlock` | `plan` (revisi) | `APPROVED`, `--reason` tidak kosong | `Status: DRAFT`, `Plan-Hash: -`, `Unlock-Reason`. Blok eksekusi dipertahankan |
| `sync-payload` | prosedur sinkron (`plan`, `execute`) | `.claude/nataflow.json` ada dan sah (absen → `SKIP` sebelum rencana dibaca). `--plan`: rencana DRAFT atau APPROVED dengan `## 1.` (41 D2) | Tidak menulis berkas. `--push` (prosedur): memeriksa `list_document_types` lebih dulu (Q4), memanggil server sendiri, dan mencetak satu baris segmen (29). Tanpa `--push`: argumen `task`/`workdir`/`list_document` tanpa isi; `--remote -`: dokumen yang sha, tipe, atau metadatanya berbeda dari manifest remote |
| `task` | `plan` Fase 0 butir 1a dan Fase 3 | `.claude/nataflow.json` dan MCP key sah, `--ref` kode/UUID, task bukan `cancelled`; `--plan` hanya untuk rencana DRAFT tanpa tautan lain | Mencetak judul, status, workspace, sumber, dan description task (`get_task`). `--plan` menulis `Nataflow-Task: <uuid>`. Tidak menulis apa pun ke server |

**Keterbatasan yang diakui README**:

- Kunci rencana adalah bukti audit, bukan pencegahan mutlak: model tetap bisa memanggil `unlock` lalu `lock` sendiri. Keduanya tercatat di `Approval:`/`Unlock-Reason:`.
- Konteks repo dideteksi ulang di setiap rencana; murah di repo kecil, berulang di repo besar.
- `Findings-<n>` dipotong 300 karakter dan `Baseline` 600 karakter. Remediasi berantai langsung di sesi review; remediasi yang diketik user (`/quickdev:execute`) paling andal di sesi yang sama.
- `Tree-Hash` tidak menyegel isi submodule dan berkas ter-ignore.
- Independensi review bergantung pada sesi.

## Artefak & Siklus Status

| Artefak | Lokasi | Ditulis oleh | Catatan |
|---|---|---|---|
| Rencana | `plan/<task>.md` (`plan_dir`, `task_name` kebab-case) | `plan` (isi), `plan_lock.py` (metadata kunci + blok eksekusi), `execute` (checkbox) | Satu berkas per tugas dan satu-satunya sumber spesifikasi dan perintah verifikasi bagi `execute`/`review`. **Diabaikan git** lewat penanda `<plan_dir>/.gitignore`; rencana yang sudah ter-track di repo lama tetap ter-track (Q1) |
| Penanda alur | `.claude/workflow` | `plan` Fase 0, atas persetujuan user | `quickdev` → hook backend/frontend diam. `frontend quickdev` → hanya hook frontend menyala |
| Laporan review | Terminal | `review` | Tidak menjadi berkas |
| Perubahan kode | Working tree (uncommitted), lalu commit hasil | `execute`; commit lewat `plan_lock.py commit` | Commit atas pilihan user di akhir `review` (branch aktif / branch baru / jangan dulu) |
| Cermin nataflow (opsional) | Server MCP nataflow | prosedur sinkron | Workdir `quickdev:<repo>:<path rencana>` di bawah task acuan (`Nataflow-Task`) atau task milik quickdev ber-`workdir_key`; dokumen `quickdev.plan` (isi disk, sejak DRAFT) dan `quickdev.report` (sesudah blok eksekusi tertutup). Status workdir: `COMPLETED*` → `done`, `BLOCKED` → `blocked`, selain itu `active`. Task: DRAFT tidak menggeser (task baru `todo`), `in_progress` sejak rencana terkunci (28 T1), `done` saat `COMPLETED*`; task acuan lewat aturan saudara (seluruh workdir-nya tuntas) |

Section 4 rencana berupa tabel `Jenis | Perintah | Cwd | Risiko` (typecheck, lint, test, build; `TIDAK_ADA` bila tanpa runner), lalu skenario test. Ringkasan baseline di blok eksekusi memakai format `<jenis>=<status>[<berkas> <aturan/nama test>×<n>; …]` dengan status `PASSED`, `FAILED`, `TIMEOUT`, `SKIPPED`, atau `TIDAK_ADA`.

**Siklus metadata `Status:` rencana:**

```mermaid
stateDiagram-v2
    [*] --> DRAFT : plan Fase 3 menulis berkas
    DRAFT --> DRAFT : revisi atas feedback user
    DRAFT --> APPROVED : plan_lock.py lock (jawaban user + Plan-Hash)
    APPROVED --> DRAFT : plan_lock.py unlock (dengan alasan)
    APPROVED --> [*] : dipakai execute dan review (verify)
```

**Siklus blok `## Execution Status`:**

```mermaid
stateDiagram-v2
    state "COMPLETED (manual)" as COMPLETED_MANUAL
    [*] --> IN_PROGRESS : start mode awal (tulis Base-Commit)
    IN_PROGRESS --> COMPLETED : close, semua langkah tercentang, verifikasi hijau
    IN_PROGRESS --> VERIFICATION_MANUAL_REQUIRED : close, auto_verify false atau lingkungan belum siap
    IN_PROGRESS --> BLOCKED : close, error langkah, regresi di luar rencana, atau plafon perbaikan habis
    IN_PROGRESS --> IN_PROGRESS : start lagi (sesi putus; remediasi OPEN dilanjutkan)
    BLOCKED --> IN_PROGRESS : start mode resume, atau remediasi lanjutan bila ronde OPEN
    VERIFICATION_MANUAL_REQUIRED --> COMPLETED_MANUAL : confirm (user menyatakan lolos, segel cocok)
    VERIFICATION_MANUAL_REQUIRED --> BLOCKED : close BLOCKED (verifikasi manual gagal)
    VERIFICATION_MANUAL_REQUIRED --> IN_PROGRESS : start resume (langkah baru atau segel basi)
    COMPLETED --> IN_PROGRESS : start findings (remediasi, maks 2 putaran)
    COMPLETED --> IN_PROGRESS : start resume (langkah baru atau segel basi)
    COMPLETED_MANUAL --> IN_PROGRESS : start findings (remediasi) atau resume
    COMPLETED --> [*] : review REVIEWED, commit hasil atas pilihan user
    COMPLETED_MANUAL --> [*] : review REVIEWED, commit hasil atas pilihan user
```

Urutan git: `plan` (tanpa commit; rencana diabaikan git) → `execute` → `review` → `plan_lock.py commit` atas pilihan user (hasil tersegel saja). Merge dan push milik user.

## Handoff Lintas Plugin

- **Naik ke plugin engineer.** Kerja berisiko (kontrak API, migrasi skema, perubahan lintas modul yang butuh jejak keputusan) dan repo besar dengan konvensi mapan sebaiknya lewat `backend:tech-lead` atau `frontend:lead`, yang memakai taskdir, brief, dan profil repo. quickdev tidak mengirim artefaknya ke plugin itu. Pilihan alur diambil user lewat `AskUserQuestion` bila blok gerbang engineer aktif dan permintaannya baru.
- **Tidak saling menggantikan.** Setiap skill quickdev dilarang memakai `backend:*`/`frontend:*` sebagai pengganti langkahnya. quickdev tidak membaca `.claude/profile/<plugin>/` milik backend/frontend.
- **Hidup berdampingan dengan hook engineer.** Gerbang `backend`/`frontend` mengecualikan `/quickdev:*` dan susulan di tengah skill quickdev. Untuk repo yang sepenuhnya memakai quickdev, tulis `.claude/workflow`:

  | Isi `.claude/workflow` | Efek |
  |---|---|
  | `quickdev` | Hook backend dan frontend diam |
  | `frontend quickdev` | Hanya hook frontend yang menyala |
  | (berkas tidak ada) | Perilaku normal |

- **analyst / backend:ticket / frontend:ticket.** Task tiket yang dicerminkan ke nataflow bisa menjadi task acuan quickdev (`plan_lock.py task --ref`): kartu tiket (description task) menjadi spesifikasi rencana, workdir quickdev menempel di task itu, dan task baru `done` bila seluruh workdir di bawahnya tuntas. Tanpa acuan, task cermin quickdev tetap task baru ber-`workdir_key`.
- **Config nataflow bersama.** `.claude/nataflow.json` yang sama dibaca `analyst`, `backend`, dan `frontend`; quickdev tidak membaca `analyst/nataflow.json` lama.

## Titik Gagal & Pemulihan

| Kondisi | Skill | Perilaku | Pemulihan |
|---|---|---|---|
| Permintaan tanpa area yang dapat ditelusuri | plan | Bertanya sebelum Fase 0 | User menyebut fitur, bug, atau berkas |
| Monorepo tanpa `target_dir` | plan | `AskUserQuestion` workspace target | Pilih workspace |
| Manifest tanpa runner untuk suatu jenis | plan | Baris Section 4 `TIDAK_ADA`, tidak dikarang | — |
| Topik tidak ditemukan | plan | Perluas sekali, lalu lapor nol temuan | User menyebut berkas/simbol, rencanakan berkas baru bersama user, atau batal |
| Simbol ada di > 10 modul | plan | Minta konfirmasi modul target | — |
| Celah tersisa sesudah batch ke-2 | plan | `AskUserQuestion` | Asumsi tertulis di Section 1, perkecil lingkup, atau batal |
| Dialog klarifikasi dibatalkan | plan | Blok `PLAN — TERTAHAN`, tanpa menulis berkas | `/quickdev:plan` berikutnya melanjutkan dari blok itu |
| Nama task sudah dipakai rencana `APPROVED` | plan | — | Tawarkan `<task>-v2` atau revisi lewat `unlock` |
| `LOCK FAIL` | plan | Dilarang menulis `APPROVED` dengan tangan | Perbaiki sebabnya (bukan DRAFT, jawaban kosong, tanpa checkbox, Section kosong, fence tak tertutup) |
| `VERIFY FAIL` (DRAFT, tanpa `Plan-Hash`, Section 1–5 berubah, `Profile:` rencana 0.11 berubah, `Hash-Scope` asing) | execute / review | Berhenti tanpa mengubah kode | Pulihkan teks, atau `unlock` → revisi → `lock` di `quickdev:plan` |
| Tree kotor di mode `awal`, atau bukan repo git | execute | `START FAIL` sebelum blok ditulis, tanpa `Base-Commit`; baris `MILIK:` bila seluruh kotoran hasil rencana lain `COMPLETED` | `MILIK:` → commit hasil rencana itu (`plan_lock.py commit`) lalu `start` ulang; selain itu user meng-commit atau men-stash, lalu `/quickdev:execute` lagi |
| Commit hasil ditolak (segel basi, branch sudah ada / nama tidak sah) atau gagal (hook, gpg, identitas) | review / execute | `COMMIT FAIL` (exit 1) / `COMMIT GAGAL` (exit 3) beserta perintah manual | Segel basi → `/quickdev:execute` mode `resume`; branch → nama lain; gagal → bereskan sebabnya, commit manual, dilarang `--no-verify` |
| Direktori rencana tidak bisa diabaikan (root repo, berbagi berkas ter-track lain) | `plan_lock.py lock`/`start` | `PERINGATAN`, penanda tidak ditulis | Pakai `plan_dir` tersendiri, atau abaikan lewat `.gitignore` sendiri |
| `Base-Commit` bukan leluhur HEAD (rebase/amend) | execute / review | `start` mencetak `PERINGATAN:`; review berhenti sebelum membaca diff | User memilih `base_ref`, atau memakai base tercatat dengan catatan di baris `MODE` |
| Kode atau rencana berubah sesudah `close` (segel basi) | execute / review | `consistent: false`, `confirm` FAIL | `/quickdev:execute` → mode `resume` → verifikasi ulang → `close` menyegel ulang |
| Ronde remediasi terputus (sesi putus / `BLOCKED`) | execute | `start` → `remediasi` lanjutan dengan `Findings-<n>` tercatat | Lanjutkan temuan; ronde tidak bertambah |
| Baseline segar ditolak (HEAD bergeser / tree kotor) atau tidak tercatat | execute | `BASELINE FAIL` / baris `BASELINE:` absen | Lanjut tanpa pembanding; galat di luar berkas rencana dicatat `UNVERIFIED` |
| Perintah DB/jaringan ditolak user | execute | `<jenis>=SKIPPED` | Status akhir `VERIFICATION_MANUAL_REQUIRED`; user menjalankan manual → `execute` mode `manual` |
| Berkas di luar Section 3 berubah (resume/remediasi) | execute | Berhenti | Tanyakan user |
| Error langkah + `stop_on_error` | execute | `close BLOCKED --blocked-step <n>` | `/quickdev:execute` lagi → mode `resume` |
| Regresi menuntut berkas di luar Section 3 | execute | `BLOCKED` "(di luar rencana)" | `plan` (`unlock` → tambah langkah → `lock`), lalu `execute` mode `resume` |
| `max_fix_iterations` habis | execute | `BLOCKED` + tawaran rollback | Rollback hanya atas persetujuan user, atau revisi rencana |
| Lingkungan tidak bisa menjalankan verifikasi | execute | `VERIFICATION_MANUAL_REQUIRED` + daftar perintah manual | User menjalankan perintahnya → `execute` mode `manual` → `confirm` |
| Temuan review di luar cakupan rencana | execute | `BLOCKED` dengan daftar temuan; ronde tetap `OPEN` | Revisi lewat `quickdev:plan`, lalu `/quickdev:execute` melanjutkan ronde yang sama |
| Plafon remediasi habis | execute | `START FAIL`, kode tidak diubah | User memutuskan: terima, revisi rencana, atau perbaikan manual |
| `Remediation-Round` rusak / kunci metadata atau blok ganda / rencana bukan UTF-8 | `plan_lock.py` | `FAIL` rapi | Pulihkan dari riwayat git, jangan menebak |
| Eksekusi belum `COMPLETED`, atau `consistent: false` | review | Berhenti tanpa membaca diff | Kembali ke `quickdev:execute` (mode `manual` bila `VERIFICATION_MANUAL_REQUIRED`) |
| Nol perubahan sejak base | review | `NO_CHANGES` | Bila hasil sudah di-commit, ulangi dengan `base_ref=<Base-Commit>` |
| Diff terlalu besar | review | Lapor jumlah berkas/baris | User mempersempit lewat `scope_paths` |
| Berkas biner/generated | review | `SKIPPED (binary/generated)` di tabel cakupan | — |
| Bukti baris tidak terkonfirmasi | review | Kandidat dibuang, jumlahnya dicatat | — |
| `.claude/nataflow.json` rusak, server MCP mati, tool galat, sha ditolak, task ber-`workdir_key` kembar, atau workdir sudah menempel di task lain | plan / execute | Baris `NATAFLOW: GAGAL: <sebab>`; di Fase 4 `plan` approval ditahan (*Coba lagi* · *Lanjut tanpa cermin nataflow*); di titik lain status terminal tidak berubah, berkas tidak disentuh | Perbaiki sebabnya, lalu `/quickdev:plan` "sinkron ulang `<plan_path>`" |
| Tipe `quickdev.plan` belum terdaftar di server | `plan_lock.py sync-payload` | `list_document_types` (Q4) → `GAGAL: tipe dokumen …` beserta instruksi pendaftaran, sebelum tulisan apa pun | Admin mendaftarkan tipe di halaman Document Types, lalu sinkron ulang |
| Tipe `quickdev.report` belum terdaftar di server | `plan_lock.py sync-payload` | Rencana tetap tercermin; report tidak didorong; segmen berakhir `· report GAGAL: tipe dokumen …` beserta instruksi pendaftaran | Admin mendaftarkan tipe di halaman Document Types, lalu sinkron ulang |
