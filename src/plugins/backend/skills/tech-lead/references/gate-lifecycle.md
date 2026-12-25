# Taskdir Provisioning, Branch Isolation & Batas Dokumen — `tech-lead`

Panduan pendamping gerbang: prosedur penamaan direktori kerja, resolusi branch dari base branch, baseline build sebelum delegasi, serta batas wewenang gerbang atas dokumen spesifikasi pada plugin `backend`.

______________________________________________________________________

## 0. Dokumen Taskdir di Luar Git — Migrasi Sekali Jalan

Dokumen taskdir (`backenddev/docs/`) tidak pernah di-commit (Langkah 24): ia hidup di disk, dikunci lewat materai `doc_seal.py`, dan dicerminkan ke nataflow (bagian 6 butir 2a). Prasyarat penuh dan `--re-entry` (check 3) menulis penanda ignore `backenddev/docs/.gitignore` — berisi `*`, ikut mengabaikan dirinya sendiri, tidak pernah di-commit — sebelum menilai tree. `«docs_git.py»` dan rujukan `«nama.py»` lain di berkas ini: Peta skrip `SKILL.md`.

Repo yang masih menyimpan berkas `backenddev/docs/` ter-track gagal di check 3 dengan ringkasan `MIGRASI: …`:

1. `python3 «docs_git.py» status --plugin backend` — sajikan jumlah berkas ter-track dan taskdir era git yang masih terbuka (ber-`TASK.md`, tanpa `REPORT.md`, tanpa `base_commit`).
2. Satu `AskUserQuestion`: *Lepas `backenddev/docs/` dari git (berkas tetap di disk)* · *Batal*. Bila ada taskdir terbuka, sebut bahwa taskdir itu tidak dapat dilanjutkan sesudah migrasi karena gerbang menuntut `base_commit`, dan tambahkan opsi *Selesaikan rantai terbuka dulu dengan versi plugin sebelumnya*.
3. Setuju → `python3 «docs_git.py» migrate --plugin backend --answer -` dengan jawaban user apa adanya lewat stdin, ditambah `--terima-terbuka` hanya bila user menerima taskdir terbuka tidak dilanjutkan. Skrip menolak bila index memuat perubahan ter-stage lain, dan commit-nya hanya berisi penghapusan dari index (`chore: lepas backenddev/docs dari git`).
4. Ulangi prasyarat penuh, lalu lanjutkan rute tertunda.

Dilarang menjalankan `git rm --cached` sendiri, meng-commit penanda ignore, atau `git add -f` atas path di bawah `backenddev/docs/`.

______________________________________________________________________

## 1. Penamaan & Pemakaian Ulang Taskdir

Format wajib `backenddev/docs/<YYMMDDhhmm>-<slug>/` — timestamp dari `date +%y%m%d%H%M`, slug dari `feature_slug` (kebab-case, 2–4 kata, pola `<domain>-<jenis-kerja>`). Evaluasi direktori eksisting selalu lewat `ls backenddev/docs/` sebelum satu direktori baru dibuat; state machine pemulihan sesi selengkapnya di `decisions.md` bagian 4.

| Kondisi terdeteksi | Tindakan |
| --- | --- |
| Parameter `taskdir` diisi dan direktorinya ada di disk | Pakai ulang. Dilarang membuat timestamp baru untuk pekerjaan yang sama |
| Taskdir memuat brief `BLOCKED` atau `HALT.md` aktif | Lane `PLANNING` taskdir sama, `reentry_reason` = brief-NN + sebab `report-NN.md`/`HALT.md`; `plan` menerbitkan pengganti ber-`supersedes` atau perbaikan ber-`repairs`. `HALT.md` `verdict: SCOPE` ditanyakan ke user lebih dulu (`SKILL.md` Fase 5). Jangan menutupinya dengan taskdir baru. `HALT.md` ber-`status: DICABUT` (`doc_seal.py cabut-halt`, 24 K11) hanya jejak dan tidak menahan apa pun: abaikan, lalu nilai baris lain tabel ini (25 R7) |
| Taskdir **tanpa ledger `## Chain`** (lane `DEFECT_RCA`, backfill `EXEC_BRIEF`) memuat brief `BLOCKED`, `HALT.md` aktif, atau `REVIEW.md` ber-`P1` | Bukan lane `PLANNING` — `analyst` tidak punya hop untuk dibuka dan prasyarat check 7-nya FAIL. `RCA.md` `ROOT_CAUSE_CONFIRMED` ada → `backend:plan` `entry_mode: RCA` dengan `reentry_reason` (`--write-matrix --append`, pengganti ber-`supersedes`/`repairs`); tidak ada → `backend:debug` lebih dulu, lalu jalur `RCA` |
| Taskdir memuat brief `READY` | Rutekan ke `backend:architect` |
| Taskdir memuat `PRD.md` berstatus `DRAFT` | Rutekan ke `backend:analyst`; gerbang dokumennya milik skill itu (bagian 4) |
| Taskdir berledger `## Chain` dengan hop belum tercentang (`[ ]`/`[~]`) dan tak satu baris di atas cocok — mis. `PRD.md` `APPROVED` dengan hop `BRIEF` terbuka (serah terima bagian 6a butir 5), sisa brief `DRAFT` dari `plan` yang terputus, atau hop `PRD` yang tertahan vonis `BUTUH_TIKET_ANALYST` dan aturannya kini disepakati | Rutekan ke `backend:analyst` pada taskdir sama **tanpa** `reentry_reason` — hop terbuka bukan re-entry, dan prasyarat check 7 `analyst` (`Resume: hop <HOP>`) menetapkan titik masuknya. `lane`, `risk`, dan `chain` dibaca dari frontmatter `TASK.md`, bukan diturunkan ulang (32 H4) |
| Seluruh brief `DONE`/`SUPERSEDED` **dan** `REPORT.md` terbit, atau permintaannya memang baru | Buat taskdir bertimestamp baru. `REVIEW.md` ber-`P1` bukan rantai selesai: perbaikannya berjalan di taskdir yang sama |
| Plafon `analyst` tertembus dan user memilih **rumuskan ulang** (`SKILL.md` `## Failure path` butir 7) | Buat taskdir dan branch baru dari base untuk permintaan yang dirumuskan ulang. Taskdir lama dibiarkan apa adanya sebagai riwayat dan tidak dirutekan lagi kecuali user memintanya eksplisit |

- Tambah suffix `-v2` dan konfirmasikan ke user sebelum dipakai jika slug hasil turunan bentrok dengan taskdir lain yang masih aktif.
- Salin laporan `code-explorer` gerbang ke laci taskdir sesudah direktorinya siap: `mkdir -p <taskdir>/.explore && cp backenddev/docs/.explore/<slug>.md <taskdir>/.explore/gate-<slug>.md`, satu berkas per slug yang dispatch gerbang ini hasilkan. Salin, bukan pindah: lane tanpa taskdir tetap memerlukan laci gerbang sebagai satu-satunya rumah laporannya. Dilarang menyalin seluruh isi laci gerbang — laci itu menumpuk lintas task, dan laporan task lain yang ikut terbawa akan dipanen Tahap 0 skill hilir sebagai konteks yang salah. Prefiks `gate-` menjaga salinan itu dari ditimpa slug dispatch hilir; `slug:` di frontmatter tidak diubah, dan itulah yang dikutip skill hilir saat menyebut asal fakta warisan. Berkas salinan tetap berstatus laci kerja: tidak dicerminkan dan, seperti seluruh `backenddev/docs/`, tidak pernah di-stage.
- Lewati seluruh bagian 1–3 jika lane bernilai `EXPLORE_FACT` atau `PROFILE`; keduanya tidak pernah mengalokasikan taskdir maupun branch.

### 1a. TASK.md — Amandemen & Backfill

`TASK.md` adalah akar rantai: `PRD.md` dan tiap `brief-<NN>` adalah turunannya. Penulisan awalnya milik `backend:task`, dan frontmatter `chain:` beserta ledger `## Chain`-nya milik `backend:analyst`. Setiap taskdir yang berujung di `backend:architect` wajib berakar: lane `PLANNING` lewat `analyst` — taskdir perbaikan temuan `backenddev/issues/` dan `{taskdir}/REVIEW.md` berdiri di dalamnya, lane `DEFECT_RCA` lewat panggilan gerbang ke `task` sesudah branch kerja diisolasi (`SKILL.md` Fase 3 butir 2a, `chain` kosong), lane `EXEC_BRIEF` lewat backfill di bawah. Taskdir yang dibuat sebelum aturan ini dan tidak berakar berada di luar cakupan: `report` menolaknya di prasyarat, dan penutupannya dilakukan manual. Dua operasi di bawah ini milik gerbang dan dilarang didelegasikan ke hilir.

**Amandemen.** Gerbang mengubah `TASK.md` hanya pada tiga pemicu di tabel ini. `TASK.md` tidak di-commit (bagian 0), jadi riwayat amandemen tidak disimpan di luar isi terakhirnya dan cermin nataflow yang diperbarui sesudahnya; dilarang menambahkan seksi `## Amendments`.

| Pemicu | Yang berubah |
| --- | --- |
| `analyst` melaporkan kriteria akar terbukti salah atau kurang | Butir `## Success Criteria` terkait; butir gugur dicoret **dengan ID tetap** (`- [ ] ~~**SC-2**: …~~`), bukan dihapus — butir tercoret tetap dihitung dalam penomoran |
| User menyisipkan permintaan susulan yang masih di dalam batas | Satu butir `## Success Criteria` baru, bernomor sesudah butir terakhir (termasuk yang tercoret) |
| `plan` jalur `RCA` kembali membawa pemicu eskalasi (`plan/references/entry-rules.md` bagian 1C) dan user memilih naik ke rantai ber-PRD | Frontmatter `lane: PRD_CONVERSION`, `chain: PRD_BRIEF`, `risk:` `MINOR` → `MAJOR` (`MAJOR`/`BREAKING` tetap); seksi `## Chain` baru berisi hop `PRD` dan `BRIEF` belum tercentang; klausa `— verifikasi:` tiap `SC-{n}` ditulis ulang ke kolom alat ukur `PRD_CONVERSION` tanpa mengubah prosa hasilnya |

Pembaruan `chain:`, ledger `## Chain`, dan `risk:` saat eskalasi chain **bukan** amandemen gerbang: ketiganya dieksekusi `analyst` di dalam fase planning menurut `analyst/references/chain-rules.md` bagian 3. Satu-satunya pengecualian adalah pemicu ketiga: taskdir `DEFECT_RCA` belum memikul `chain` yang dapat dinaikkan `analyst`, sehingga gerbang menuliskannya sekali, lalu `analyst` masuk lewat jalur resume Fase 0-nya pada hop `PRD`.

Setiap amandemen: jalankan ulang `python3 «validate_doc.py» --kind task --taskdir <taskdir>` tanpa `--fresh` (self-test akar `task/templates/task-template.md` bagian 2, termasuk T8a untuk pemicu ketiga), tanpa commit; `base_commit` tidak berubah (`gate-scope.md` bagian 3). Perubahannya tercermin lewat sinkron bagian 6 butir 2a.

- Buat taskdir baru jika susulan user melanggar butir `## Out of Scope`; dilarang melebarkan akar dengan menghapus batas yang pernah ditetapkan.
- Hentikan amandemen dan buat taskdir baru jika amandemen menyentuh lebih dari separuh butir `## Success Criteria`.

**Backfill.** Untuk taskdir yang belum memuat `TASK.md`:

- Panggil `backend:task` sebelum `backend:architect` berangkat jika lane `EXEC_BRIEF` masuk ke taskdir tanpa `TASK.md`, dengan `lane` bernilai `EXEC_BRIEF`, `chain` dikosongkan, `evidence` diambil dari tabel `## File scope` brief eksisting, dan `## Success Criteria` disusun dari gabungan Acceptance Criteria brief `READY`. Backfill, seperti penulisan akar `DEFECT_RCA` saat provisioning, dipanggil gerbang langsung tanpa melewati `analyst`.
- Lewati backfill jika seluruh brief di taskdir itu sudah `DONE`; akar untuk kerja yang sudah tuntas tidak menambah kemampuan verifikasi apa pun.
- Dilarang mengarang butir yang tidak terbukti di brief saat backfill. Tulis kriteria yang tidak dapat ditarik dari brief eksisting di `## Out of Scope` beralasan `tidak terekam di brief`.

______________________________________________________________________

## 2. Resolusi Branch dari Base Branch

Branch kerja **wajib bercabang dari `base_branch`**, bukan dari `HEAD` aktif. Mencabangkan branch kerja di atas branch kerja lain membuat diff `merge-base` milik `code-reviewer` memuat pekerjaan pihak lain.

1. Tetapkan `base_branch` dari parameter; ambil dari frontmatter profil jika kosong.
   - Hentikan eksekusi segera jika keduanya kosong atau bernilai `tidak terdeteksi`. Dilarang menebak branch acuan.
2. Pastikan `git status --porcelain` kosong di luar laci kerja `.explore/`.
   - Tampilkan daftar berkas uncommitted dan minta user stash atau commit lebih dulu jika working tree kotor. Dilarang merapikannya sendiri.
   - Berkas di bawah segmen `.explore/` adalah laporan `code-explorer`, bukan artefak rantai: abaikan, jangan ditampilkan sebagai berkas kotor, dan jangan minta user membereskannya.
3. Turunkan `<branch_name>` dari `branch_convention` profil, dengan `<slug>` diisi slug taskdir (misal `feat/order-split`).
4. Eksekusi checkout menurut kondisi:

| Kondisi | Perintah |
| --- | --- |
| `HEAD` detached atau bukan repositori git | **BERHENTI SEGERA** — dilarang membuat branch maupun taskdir |
| `<branch_name>` sudah ada | `git checkout <branch_name>` — sesi re-entry, taskdir lama dipakai ulang |
| Selain itu | `git checkout <base_branch>` (no-op bila sudah di sana), lalu `git checkout -b <branch_name>` |

______________________________________________________________________

## 3. Baseline Build Sebelum Delegasi

Berlaku untuk lane yang menyentuh `src/` — `PLANNING` dan `EXEC_BRIEF`. Tujuannya memverifikasi stabilitas branch acuan sebelum mutasi kode dilakukan.

1. Setelah branch kerja aktif, jalankan perintah `build` sesuai `## Commands` profil.
2. Catat `Baseline Build: hijau` di laporan gerbang dan lanjut ke framing delegasi jika baseline hijau.
3. Laporkan kegagalan apa adanya dan minta keputusan user sebelum delegasi jika baseline merah sebelum perubahan apa pun. Dilarang membebankan kegagalan pra-perubahan ke implementor.
4. Catat `Baseline Build: tidak dijalankan` beserta alasannya jika skrip build tidak ada atau tidak dapat dieksekusi, dependensi tak terunduh, atau toolchain hilang; jangan menggagalkan rute karenanya.

Baseline dinyatakan **merah** hanya jika kompilasi atau test gagal di atas `base_branch` bersih sebelum satu berkas pun diubah. Kegagalan lingkungan pada butir 4 **bukan** merah.

______________________________________________________________________

## 4. Gerbang Dokumen — Dipindahkan ke `analyst`

Verifikasi anggaran `## Open questions`, penyajian ringkasan eksekutif, persetujuan user, dan materai approval `PRD.md` (`doc_seal.py approve`, satu-satunya jalur tulis `status: APPROVED`) seluruhnya milik `backend:analyst`. Rumah kanoniknya di `analyst/references/chain-rules.md` bagian 4, dan dilarang ditulis ulang di sini.

Gerbang menyentuh dokumen rancangan hanya pada satu titik: taskdir eksisting yang memuat `PRD.md` berstatus `DRAFT`, atau hop ledger yang masih terbuka sesudah dokumen hulunya `APPROVED` (bagian 1), dirutekan kembali ke lane `PLANNING`, dan `analyst` melanjutkan rantainya dari hop yang belum tercentang di ledger `## Chain`. Dilarang membaca ulang, menyunting, atau menyetujui dokumen itu di gerbang.

______________________________________________________________________

## 5. Aturan Tepi Gerbang Masuk

Dua kondisi yang dievaluasi di `SKILL.md` seksi `### Gerbang Masuk` butir 4:

1. **Permintaan Baru di Tengah Rantai Hilir**: Tahan permintaan baru yang disisipkan user saat skill hilir sedang berjalan sampai rantai aktif menutup, lalu masukkan sebagai pemicu gerbang tersendiri. Subagent yang sedang berjalan dilarang memproses permintaan di luar briefnya.
2. **Berkas Non-`src/` Berefek Runtime**: Berkas konfigurasi runtime per environment, skrip migrasi database, berkas manifest, serta konfigurasi pipeline build tetap memerlukan aktivasi gerbang — perlakukan sebagai perubahan kode dan klasifikasikan lewat Keputusan 2.
   - Klasifikasikan migrasi destruktif (`DROP`, `ALTER` penyempitan tipe, `NOT NULL` atas kolom terisi) dan perubahan setelan skema penyimpanan sebagai `BREAKING`.
   - Klasifikasikan bump versi dependensi dan penambahan properti opsional berdefault sebagai `MINOR`, kecuali menyentuh dependensi keamanan atau driver database.

## 6. Re-entry Fase 5 — Commit Artefak & Tabel Pengirim Balik

Dijalankan tiap kali skill hilir menutup dengan instruksi `kembali ke backend:tech-lead`. Butir 4–5 (`P1` dan `BLOCKED`) tinggal di `SKILL.md` Fase 5.

1. Jalankan skrip prasyarat dengan `--re-entry`; berkas kotor di zona artefak (`.claude/profile/backenddev/`, `backenddev/issues/`, `docs/api/`, `.gitignore` akar bila selisihnya terhadap HEAD semata baris `.backenddev/` tulisan `backend:profile` Fase 5, dan — hanya selama masa transisi MIGRATE — penghapusan berkas profil backend di lokasi lama `.claude/profile/<berkas>`) memang menunggu commit butir 2. Dokumen taskdir `backenddev/docs/` diabaikan git dan tidak pernah tampak kotor. Berkas di `.claude/profile/frontenddev/` atau sisa milik plugin lain di `.claude/profile/` bukan artefak gerbang ini dan tidak ikut di-stage. Identifikasi pengirim balik, baca laporan penutupnya, dan periksa status artefaknya.
2. Commit artefak tingkat repo yang masih menunggu: profil dari `backend:profile` dan laporan beserta indeks `backenddev/issues/` dari `audit`. Dokumen taskdir — termasuk `RCA.md` dari `debug` — tidak pernah ikut: ia dicerminkan lewat butir 2a. Gunakan staging path eksplisit; dilarang `git add .` atau `-A` (`gate-scope.md` bagian 3). Stage **tiap path** yang disebut slot `Menunggu commit` laporan pengirim — pada `profile` itu termasuk `.gitignore`, yang memikul baris ignore `.backenddev/`. Berkas itu tertinggal di luar commit berarti ia tiba di `architect` sebagai working tree kotor, lalu berakhir jadi commit susulan tanpa brief pengklaim yang dihukum `code-reviewer` di penutup taskdir.
2a. **Sinkron nataflow** (15 B5, 26 S5): sesudah butir 2 dan sebelum langkah lanjut ditentukan, jalankan `nataflow-sync.md` (direktori referensi ini) di main loop. Target: `--repo-docs audit` / `api` / `profile` untuk pengirim `audit` / `document-api` / `profile`, dan `--taskdir <taskdir pengirim>` untuk pengirim lain. Satu dorongan dari disk ini menangkap brief terkunci `READY`/`DONE`/`BLOCKED`/`SUPERSEDED`, `RCA.md`, `report-NN.md`, `HALT.md` (termasuk yang dicabut), `REVIEW.md`, `REPORT.md`, dan amandemen akar. Pengecualian: pengirim `architect` dan pengirim `analyst` bervonis `READY_FOR_IMPLEMENTATION` sudah menyinkron taskdir-nya sesudah mutasi disk terakhirnya (`architect` di titik review/laporan atau sebelum laporan penutup, `analyst` di Fase 6 butir 0) — salin segmen `Nataflow` laporannya apa adanya, jangan sinkron ulang; laporan keduanya tanpa segmen → sinkron seperti biasa. Segmennya masuk slot **Nataflow** `### TECH-LEAD RE-ENTRY DECISION`; `GAGAL` tidak menahan butir 3 dan diulang lewat rute "sinkron ulang taskdir" (`gate-scope.md` bagian 1).
3. Tentukan langkah lanjut berdasarkan pengirim balik:
   - Pengirim `backend:profile`: Ulangi Fase 0 dan lanjutkan rute tertunda.
   - Pengirim `analyst` menembus plafon (Failure path 4, 5, 7, 8, 9): `SKILL.md` `## Failure path` butir 7 — tanyakan ke user rumuskan ulang di taskdir baru atau hentikan; dilarang memberangkatkan ulang `PLANNING` atas taskdir itu.
   - Pengirim `analyst` bervonis `READY_FOR_IMPLEMENTATION`: **titik serah terima eksekusi** — jalankan bagian 6a; `backend:architect` berangkat di giliran ini hanya bila user memilih lanjut tanpa membersihkan konteks. Bervonis `BUTUH_TIKET_ANALYST` (48 D2): rantai berhenti dan tidak diberangkatkan ulang. Sebutkan ke user aturan atau pertanyaan yang belum disepakati apa adanya dari laporan `analyst`, lalu arahkan ke `/analyst:intake` — tiket baru, atau perubahan tiket `ticket_source`-nya bila rantai berangkat dari tiket; sesudah tiketnya `READY`, permintaan masuk lagi lewat gerbang dengan `ticket_source`. Taskdir yang `TASK.md`-nya belum ditulis dibiarkan; yang hop `PRD`-nya tertahan dilanjutkan dari hop itu sesudah aturannya disepakati (bagian 1). Dilarang menulis `BRD.md`, menanyakan aturannya sendiri di gerbang, memutuskannya atas nama user, atau memanggil `analyst:intake` tanpa diminta user. Bervonis `NOT_READY_FOR_IMPLEMENTATION`: baca predikat yang gagal, selesaikan akar masalahnya lewat `SKILL.md` `## Failure path` butir 7, lalu berangkatkan ulang lane `PLANNING` pada taskdir yang sama **dengan `reentry_reason` terisi predikat yang gagal beserta ID-nya**; taskdir berledger tercentang penuh yang berangkat tanpa parameter itu tidak punya hop yang dapat dijalankan `analyst` dan berhenti seketika. Dilarang merutekan ke `architect` atas rantai bervonis itu, dan dilarang menyentuh artefak rancangannya sendiri. Menyerahkan rantai tertahan: perlakuan yang sama.
   - Pengirim `analyst` bervonis `PRD_APPROVED_SERAH_TERIMA`: **titik serah terima PRD** — jalankan bagian 6a butir 5; `backend:analyst` berangkat ulang di giliran ini (hop `BRIEF`, rute bagian 1) hanya bila user memilih lanjut tanpa membersihkan konteks. Dilarang memanggil `backend:plan` langsung dari gerbang (32 H3).
   - Pengirim `analyst` membawa **amandemen akar** yang sudah disetujui user di Fase 4a-nya (`analyst/references/chain-rules.md` bagian 5): tulis ulang butir `## Success Criteria` / `## Out of Scope` `TASK.md` sesuai rumusan yang diserahkan, jalankan ulang `python3 «validate_doc.py» --kind task --taskdir <taskdir>` (bagian 1a) tanpa `--fresh` dan tanpa commit, lalu berangkatkan ulang lane `PLANNING` pada taskdir yang sama. Ini satu dari tiga pemicu amandemen gerbang (bagian 1a); dilarang menambah, menghapus, atau menafsirkan ulang butir di luar rumusan yang diserahkan `analyst`.
   - Pengirim `debug` menyerahkan `RCA.md` `ROOT_CAUSE_CONFIRMED`: Rutekan ke `plan` lewat Keputusan 2 (`decisions.md` bagian 7). Jika `INCONCLUSIVE`: kembalikan ke user dengan daftar bukti tambahan; dilarang merutekan ke `plan`.
   - Pengirim `plan` jalur `RCA` menyerahkan brief `READY` terkunci (`doc_seal.py lock-briefs`): Rutekan ke `backend:architect` pada taskdir yang sama. Brief belum terkunci (tanpa `sidik_kontrak`) atau self-review tidak tuntas: selesaikan akar masalahnya lewat `SKILL.md` `## Failure path` butir 5 lebih dulu; dilarang memberangkatkan `architect` di atas batch yang belum terkunci. Ini satu-satunya pengirim balik `plan` yang sampai ke gerbang — lane planning pulang ke `backend:analyst`.
   - Pengirim `plan` jalur `RCA` berhenti membawa **pemicu eskalasi** (`plan/references/entry-rules.md` bagian 1C — perbaikan menuntut DTO, endpoint, kolom baru, transisi status, atau permission): sajikan pemicunya beserta buktinya, lalu tanyakan via `AskUserQuestion` apakah perbaikan naik ke rantai ber-PRD. Naik → amandemen pemicu ketiga bagian 1a pada taskdir yang sama, lalu berangkatkan lane `PLANNING` dengan `evidence` menyertakan `{taskdir}/RCA.md` beserta `file:line` rantai kausalnya; `analyst` melanjutkan dari hop `PRD`. Ditolak → kembalikan ke user dengan pemicu yang menahan; dilarang merutekan ulang ke `plan` jalur `RCA` atas perbaikan yang sama. Taskdir baru tidak dibuat: `RCA.md` dan riwayatnya tetap di taskdir ini.
   - Pengirim `audit` menyerahkan laporan temuan: Sajikan ringkasan per severity, lalu tanyakan via `AskUserQuestion` temuan yang ditindaklanjuti — seleksi batch beserta filter statusnya mengikuti `gate-scope.md` bagian 6, berplafon 7 temuan per taskdir. Temuan terpilih diproses lewat Keputusan 2 (`decisions.md` bagian 7), lalu `SKILL.md` Fase 3 memprovisi taskdir baru dan rutekan ke lane `PLANNING` dengan `request` menyebut berkas laporan beserta ID tiap temuan terpilih, `evidence` berisi `file:line` tiap temuan itu, dan `finding_source` berisi path berkas laporannya. Dilarang menetapkan chain di sini.
   - Pengirim `architect` menutup `TERTAHAN (scope brief-NN)`: sajikan berkas atau simbol di luar scope beserta SHA-nya dari `{taskdir}/HALT.md`, tanyakan via `AskUserQuestion` apakah commit itu di-reset user atau diterima. Diterima → `python3 «doc_seal.py» cabut-halt --taskdir {taskdir} --alasan "scope diterima user"` (`HALT.md` menjadi `status: DICABUT` dan tetap di disk sebagai jejak), kemudian berangkatkan ulang `backend:architect`. Di-reset → user me-reset commit unit itu sendiri; `HALT.md` di disk tidak ikut hilang, jadi cabut dengan `--alasan "commit di-reset user"`. Brief unit itu masih `DONE` di disk tanpa commit pembuktinya, jadi kembalikan ke `READY` lewat `python3 «doc_seal.py» buka-done --taskdir {taskdir} --brief <NN> --alasan "commit di-reset user"` (satu-satunya jalur `DONE → READY`; menolak bila commit unit masih terbukti atau tree kotor), lalu klasifikasikan ulang brief itu lewat lane `PLANNING` (`plan` boleh menerbitkan pengganti ber-`supersedes` atas brief `READY`). Dilarang menjalankan reset dari gerbang.
   - Pengirim `architect` gagal prasyarat check 3 **brief `DONE` tanpa commit unit** (tree bersih): sajikan brief-nya, tanyakan via `AskUserQuestion` apakah kode unit itu memang tidak ada di repo (commit di-reset, atau `DONE` ditulis tanpa commit). Ya → `python3 «doc_seal.py» buka-done --taskdir {taskdir} --brief <NN> --alasan "<jawaban user>"`, lalu berangkatkan ulang `backend:architect`, yang men-dispatch ulang brief itu. Tidak (kode ada di commit lain atau belum di-commit) → kembalikan ke user; dilarang menebak SHA atau menulis status brief sendiri.
   - Pengirim `architect` menutup dengan `HALT.md` ber-`verdict` `COMPILE` atau `STRAY` (`SYMBOL` — hanya `HALT.md` sebelum backend 0.25.0; sejak B1 simbol di luar anchor menjadi `WARN` yang dinilai `code-reviewer` — diperlakukan seperti `SCOPE`: butir `TERTAHAN (scope brief-NN)` di atas): berangkatkan lane `PLANNING` pada taskdir yang sama dengan `reentry_reason` menyebut `{taskdir}/HALT.md`; `plan` menambah baris `repairs` yang mencabut penanda itu. Taskdir tanpa ledger `## Chain`: rute bagian 1 (`plan` jalur `RCA` atau `debug`), bukan `PLANNING`.
   - Pengirim `architect` menutup `COMPLETED` atau `COMPLETED (WARNING)` (severity `CLEAN`, `P3`, atau `P2`): Nyatakan rantai selesai, sebut branch aktif dan taskdir final. Pada `WARNING`, sebut ID `P2` beserta tawaran taskdir perbaikan baru (tidak otomatis). Rutekan ke `backend:document-api` hanya jika user memintanya eksplisit.
   - Pengirim `architect` mengisi slot **`Umpan balik profil`**: tanyakan lewat `AskUserQuestion` apakah preseden itu ditandai permanen di profil. Ya → jalankan `backend:profile` dengan `reported_anti_patterns` berisi entri itu apa adanya, lalu commit profilnya lewat butir 2. Tidak → buang, jangan simpan sebagai catatan. Pertanyaan ini berdiri sendiri dan tidak menahan penutupan rantai. Preseden yang terbukti menyesatkan saat eksekusi tidak pernah tertangkap sapuan statis `profile`; tanpa kanal ini pengetahuannya mati bersama taskdir dan rantai berikutnya menyalin preseden yang sama.
   - Pengirim `document-api` menyerahkan `docs/api/` belum ter-commit: Commit lewat butir 2, lalu nyatakan rantai selesai.

## 6a. Serah Terima Eksekusi & Journey (Langkah 30)

Rantai planning dan eksekusi boleh berjalan di sesi berbeda. Fase `architect` bekerja mekanis di atas brief terkunci, sedangkan konteks sesi planning sudah menumpuk elisitasi, PRD, laporan explorer, dan brief. State rantai dipulihkan dari disk; nuansa percakapan dibawa `{taskdir}/JOURNEY.md` yang ditulis `«journey.py»` (Peta skrip `SKILL.md`).

1. **Journey bukan sumber kebenaran.** Fase 0 membacanya lewat `python3 «journey.py» show --taskdir <taskdir>` tiap kali `taskdir` diberikan, sebagai konteks keputusan; tidak ada skrip gerbang yang membacanya. Bila isinya bertentangan dengan ledger, materai, status brief, atau commit, disk menang dan pertentangannya disebut di laporan. Satu entri = satu atau dua kalimat keputusan dan alasannya (opsi yang ditolak, permintaan khusus user), bukan aktivitas ("melanjutkan pekerjaan") dan bukan status. `FAIL` dari skrip (teks terlalu panjang, lebih dari dua kalimat, plafon entri) diperbaiki sekali; masih `FAIL` → lanjut tanpa entri dan sebut di laporan, journey tidak pernah menahan rantai.
2. **Penulis gerbang.** Fase 4 sebelum langkah pertama rute: `python3 «journey.py» add --taskdir <taskdir> --hop TECH_LEAD --teks "<≤2 kalimat, ≤280 karakter: lane, risk, dan alasan rute yang tidak tertulis di TASK.md>"`. Fase 5 butir 4 (`P1`): hop `REVIEW`, berisi temuan yang dipilih user beserta alasannya.
3. **Titik serah terima** — pengirim `analyst` bervonis `READY_FOR_IMPLEMENTATION` (bagian 6 butir 3): pastikan entri `READY` ada (`python3 «journey.py» show --taskdir <taskdir> --json`; tidak ada → tulis satu dari laporan `analyst`), tulis `### TECH-LEAD RE-ENTRY DECISION` dengan **Status Rantai** `TERTAHAN (serah terima)` dan **Langkah Lanjut** berisi blok di bawah apa adanya, lalu berhenti. Pengecualian IRON LAW "langkah pertama di giliran yang sama" berlaku hanya di titik ini.

   ```
   Rantai siap dieksekusi. Journey dicatat di <taskdir>/JOURNEY.md.
   Hemat konteks sebelum architect (pilih salah satu):
     a. /clear  → /model sonnet (opsional) → /backend:tech-lead lanjutkan <taskdir>
        (paling hemat: architect mulai dari konteks dasar sesi)
     b. /compact fokus taskdir <taskdir>; state dari disk, keputusan di JOURNEY.md
        → /backend:tech-lead lanjutkan <taskdir>
        (ringkasan compact tetap terbawa di tiap giliran architect)
   Atau balas "lanjut" untuk mengeksekusi di sesi ini tanpa membersihkan konteks.
   ```

   Plugin tidak dapat menjalankan `/clear`, `/compact`, atau `/model`; pilihannya milik user. Balasan "lanjut" di sesi yang sama → rutekan ke `backend:architect` seperti biasa.
4. **Lanjutan serah terima** — `request` hanya meminta melanjutkan `taskdir` yang diberikan, dan entri journey terakhir (`python3 «journey.py» show --taskdir <taskdir> --json`, unsur terakhir `entri`) ber-hop `READY` atau `PRD`: Fase 0 (termasuk `journey.py show`), lalu prasyarat penuh `--re-entry` (Fase 5 butir 1), lalu rutekan langsung menurut baris bagian 1 yang cocok dengan disk — brief `READY` → `backend:architect` dengan `taskdir` dan `base_branch` profil; hop ledger terbuka → `backend:analyst` dengan `taskdir` serta `lane`, `risk`, dan `chain` dari frontmatter `TASK.md` (32 H4). Fase 1–4 dilewati: bukti rute adalah artefak terkunci di disk (brief `sidik_kontrak`, materai `approved_seal`, ledger), dan prasyarat skill tujuan menagihnya sendiri. Disk menang atas journey: hop journey hanya membuka jalur cepat ini, tujuannya tetap baris bagian 1 — entri `PRD` dengan brief `READY` di disk berangkat ke `architect`, dan entri `READY` dengan hop ledger yang terbuka kembali berangkat ke `analyst`. Branch kerja taskdir sudah ada — checkout bila belum aktif, tanpa mencabangkan ulang dan tanpa baseline build gerbang (`architect` Fase 0 butir 3a mengukur baseline merge-base). `request` membawa permukaan baru di luar taskdir → gerbang biasa.
5. **Titik serah terima PRD** (32 H3) — pengirim `analyst` bervonis `PRD_APPROVED_SERAH_TERIMA` (bagian 6 butir 3): pastikan entri journey terakhir ber-hop `PRD` (tulisan `analyst` Fase 4 butir 6; tidak ada → tulis satu dari laporan `analyst`), tulis `### TECH-LEAD RE-ENTRY DECISION` dengan **Status Rantai** `TERTAHAN (serah terima PRD)` dan **Langkah Lanjut** berisi blok di bawah apa adanya, lalu berhenti. Pengecualian IRON LAW yang sama dengan butir 3 berlaku di titik ini. Fase `plan` menulis brief dari disk (`PRD.md` termaterai, laci `.explore/`, `JOURNEY.md`); konteks sesi planning — prosa skill hulu, penulisan PRD, laporan explorer yang sudah dipanen — tidak ia butuhkan, tetapi tanpa pembersihan ia dibawa di tiap giliran `plan`.

   ```
   PRD disetujui. Journey dicatat di <taskdir>/JOURNEY.md.
   Hemat konteks sebelum plan (pilih salah satu):
     a. /clear → /backend:tech-lead lanjutkan <taskdir>
        (paling hemat: plan mulai dari konteks dasar sesi)
     b. /compact fokus taskdir <taskdir>; state dari disk, keputusan di JOURNEY.md
        → /backend:tech-lead lanjutkan <taskdir>
        (ringkasan compact tetap terbawa di tiap giliran plan)
   Atau balas "lanjut" untuk menulis brief di sesi ini tanpa membersihkan konteks.
   ```

   Balasan "lanjut" di sesi yang sama → rutekan ke `backend:analyst` lewat baris hop terbuka bagian 1. Tidak ada state baru: "sudah berhenti di serah terima PRD" hanya tercatat di journey.
