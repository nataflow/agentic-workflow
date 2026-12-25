# PRD template — `system-analysis`

Dipakai di Fase 6 (`SKILL.md`) sebagai isi file `backenddev/docs/<YYMMDDhhmm>-<slug>/PRD.md`. Ikuti struktur ini persis — sembilan nama seksi dan urutannya adalah kontrak yang dibaca `plan` saat mengonversi PRD jadi brief. Dilarang mengganti, menambah, atau menghapus seksi.

PRD **tidak pernah** sampai ke `code-implementor`; yang ia baca hanya brief. Pembaca adalah penerjemah yang tidak membuat keputusan desain baru, sehingga setiap celah spesifikasi wajib ditutup konkret di PRD.

Tulis isi fenced block di bawah ini langsung ke berkas PRD, mulai dari `---` di baris pertama:

````markdown
---
title: <nama fitur/topik singkat>
status: DRAFT
---

# PRD: <title> — <yyyy-mm-dd>

## API contract

### <METHOD> <path>
<deskripsi satu baris: tujuan endpoint ini>
- Dasar: TAC-{n} / TBR-{n} tiket sumber | <baris sumber tersepakati: `tiket § Perubahan` atau `kontrak § Endpoint`> | keputusan teknis murni — <alasan singkat>

**Request field**

| Field | Tipe | Wajib | Validasi |
|---|---|---|---|
| `nama` | string | wajib | tidak boleh kosong, maks 100 karakter |

**Response sukses** (`200`/`201`)

```json
{ "id": 1, "nama": "contoh" }
```

**Error**

| Kondisi | Kode | Pesan |
|---|---|---|
| `nama` kosong | 400 | "nama wajib diisi" |
| duplikat | 409 | "nama sudah dipakai" |

<ulangi blok `### <METHOD> <path>` untuk tiap endpoint baru/berubah>

## Status lifecycle

| Dari | Ke | Aktor | Syarat | Efek samping | Dasar |
|---|---|---|---|---|---|
| DRAFT | SUBMITTED | pembuat | semua item terisi | notifikasi ke approver | TBR-2 |

<sebut transisi status yang baru/dihapus; "tidak ada perubahan lifecycle" bila memang tidak ada>

## Validation policy
<aturan validasi lintas-field dan urutan evaluasi saat terjadi kegagalan bersamaan>

## Permission & scope

| Endpoint | Role/permission | Scoping yang berlaku | Dasar |
|---|---|---|---|
| `POST /...` | `ORDER_CREATE` | store dari konteks user | TBR-4 |

## Impact map

<hasil Fase 4. Tabel ini wajib memuat tepat 16 baris berurutan 1–16, satu per dimensi bagian B ../references/analysis-protocol.md. Dimensi yang tidak berlaku tetap ditulis dengan vonis tidak relevan beserta jejak sapuannya; dilarang menghapus baris dimensi.>

| # | Dimensi | Vonis | Bukti | Mendarat di |
|---|---|---|---|---|
| 1 | Definisi persistensi & kolom berubah | terdampak | `Order.status` varchar(16) -> varchar(24) — `internal/order/entity.go:31` | Task breakdown #2 |
| 2 | Konsumen endpoint | tidak relevan | sapuan `POST /orders` di `src/`: nihil pemanggil internal | — |
| 3 | Transisi lifecycle | <terdampak \| tidak relevan> | <simbol / file:line, atau alasan penafian> | <Task breakdown #n \| —> |
| 4 | Mirrored path (queue, scheduler, worker, websocket) | | | |
| 5 | Permission & scope baru | | | |
| 6 | Cache yang di-invalidate | | | |
| 7 | Integrasi eksternal | | | |
| 8 | Backfill data lama | | | |
| 9 | Migration & urutan deploy | | | |
| 10 | Feature flag & fallback | | | |
| 11 | Test existing yang pecah | | | |
| 12 | Konfigurasi & environment properties | | | |
| 13 | Kompatibilitas enum & serialisasi | | | |
| 14 | Dokumentasi API & OpenAPI | | | |
| 15 | Pesan error & i18n | | | |
| 16 | Dampak query & indexing | | | |

## Migration requirements
<migration schema + backfill yang dibutuhkan, atau "tidak perlu" dengan alasan teknis. Bila tidak backward-compatible: urutan deploy eksplisit>

## Task breakdown

| Urutan | Deskripsi | Permukaan (modul / layer) | Bergantung pada | AC terkait | Kriteria selesai |
|---|---|---|---|---|---|
| 1 | <unit perubahan> | `internal/order` · layer service | — | AC-1 | <kondisi yang membuat unit ini dianggap tuntas> |

## Acceptance criteria

| AC | Skenario (Given/When/Then) | Cara verifikasi | Dasar | Akar |
|---|---|---|---|---|
| AC-1 | <kondisi awal → aksi → hasil yang diharapkan> | test otomatis \| QA manual: `<langkah konkret>` | TBR-3, TAC-2 | SC-1 |

## Open questions
<tulis eksplisit "Tidak ada — semua pertanyaan terjawab", atau cantumkan maksimal 3 pertanyaan non-blocking:
- **<pertanyaan konkret>** — terdampak: <seksi PRD yang berubah kalau jawabannya lain; dilarang `## Task breakdown`>; sementara dipakai: <asumsi aktif>
````

## Authoring rules

- **Status** selalu mulai `DRAFT`. Hanya `backend:analyst` yang mengubahnya jadi `APPROVED`, di gerbang dokumen Fase 4-nya dan sesudah persetujuan eksplisit user. Rumah kanonik kepemilikan itu `analyst/references/chain-rules.md` bagian 4; `system-analysis` dan gerbang `tech-lead` sama-sama dilarang menulis nilai itu.
- **`## API contract` tidak boleh setengah jadi.** Tiap endpoint wajib punya method + path, request field lengkap dengan tipe dan validasi per field, contoh response sukses, dan tabel error (`kondisi -> kode -> pesan`). Pindahkan field yang belum pasti ke `## Open questions`, dilarang membiarkan kolom kosong.
- **Kolom `Pesan` disalin, bukan dirumuskan.** Literal tiap cabang error diambil apa adanya dari seksi `### Error Surface` laporan `code-explorer` Profil S — huruf besar-kecil dan tanda bacanya ikut. `system-analysis` terikat guardrail **NOL SENTUHAN KODE** dan tidak membaca berkas sumber, sehingga pesan yang tidak sampai lewat laporan itu tidak punya jalur perolehan lain selain dikarang. Literal yang belum terbukti ditulis `<belum terbukti>` dan dinaikkan ke `## Open questions`; parafrase, terjemahan, dan "perapian" redaksional adalah cacat, karena string ini mengikat konsumen yang mencocokkannya.
- **Tipe kolom dan index berbukti, atau jadi asumsi bertoken.** Tipe, nullability, constraint, dan daftar index diambil dari berkas migrasi atau definisi entity lebih dulu; yang tidak terbukti dari kode boleh diambil lewat pembacaan skema read-only berkuota (`references/analysis-protocol.md` bagian A) dan **memikul penanda sumbernya** di kolom bukti. Yang tidak tertutup keduanya turun ke `## Open questions` berlabel `sementara dipakai:` beserta nilai yang diasumsikan — tidak pernah ditulis sebagai fakta.
- **Tiap keputusan teknis dirujuk lewat dua kolom terpisah.** Kolom `Dasar` di endpoint, lifecycle, permission, dan acceptance criteria wajib menyebut asalnya: `TAC-{n}`/`TBR-{n}` tiket `ticket_source`, baris sumber tersepakati yang disalinnya (`tiket § Perubahan`, `kontrak § Endpoint`, `kontrak § Aturan`), atau "keputusan teknis murni" disertai alasan singkat. PRD tidak merumuskan aturan bisnis: aturan yang tidak tertulis di tiket maupun terbukti di kode adalah kondisi berhenti `SKILL.md` Fase 2, bukan baris `Dasar`. Kolom `Akar`, khusus tabel `## Acceptance criteria`, wajib menyebut `SC-{n}` `## Success Criteria` `TASK.md` yang ditagih AC itu, atau `—` bila `TASK.md` absen. Dilarang menggabungkan kedua sumbu ke satu kolom: `Dasar` menjawab "kesepakatan atau keputusan mana", `Akar` menjawab "kriteria akar mana"; `Akar` ditagih skrip (self-test butir 1), `Dasar` dinilai penulis dan reviewer (butir 8b dan 8c).
- **Nol toleransi untuk "TBD".** Pindahkan pertanyaan yang belum terjawab ke `## Open questions` sebagai pertanyaan konkret, dan tulis seksi asalnya dengan data konkret yang sudah terverifikasi.
- **Anggaran `## Open questions`: target nol, batas maksimum tiga, dan "non-blocking" berpredikat operasional.** Fakta kode diselesaikan di Fase 1; keputusan user diklarifikasi di Fase 2. Sebuah entri disebut non-blocking hanya bila kolom `terdampak:`-nya **tidak menyebut `## Task breakdown`** — jawaban yang mengubah dekomposisi teknis membatalkan brief yang akan disusun `plan` di atasnya. Entri semacam itu memblokir: PRD berhenti di `DRAFT` dan approval tidak diajukan. **Predikat kedua tidak membaca `terdampak:` sama sekali, dan itu alasannya ada.** Predikat pertama menilai entri lewat kolom yang ditulis penulis entri itu sendiri — nol verifikasi silang, sehingga apa pun dapat dinyatakan non-blocking dengan menuliskan seksi lain di `terdampak:`. Predikat kedua menutupnya dengan membaca **isi asumsinya** terhadap dokumen: entri yang `sementara dipakai:`-nya menyebut nilai, tipe, nama field, nilai enum, nama role, atau ambang yang **muncul di** `## API contract`, `## Status lifecycle`, `## Validation policy`, `## Permission & scope`, atau `## Task breakdown` otomatis bervonis **memblokir**, apa pun isi `terdampak:`-nya. Asumsi yang sudah membentuk salah satu dari lima seksi itu bukan lagi asumsi sementara — ia kontrak yang belum diputuskan.

Dengan predikat kedua, `terdampak:` turun jadi dokumentasi niat penulis, bukan gerbang. Ini **rumah kanonik** kedua predikat tersebut; `plan/references/entry-rules.md` bagian 1 menegakkannya sebagai jaring pengaman di gerbang masuk, bukan definisi tandingan.
- **Sumber tersepakati disalin, tidak dirundingkan ulang (48 D7).** `ticket_source` berupa tiket cepat `backend:ticket` atau tiket delegasi bersalinan kontrak fullstack (`CONTRACT.md` di ticketdir) sudah menyepakati delta kontraknya lewat approval user. Tiap endpoint, field, galat, transisi status, validasi lintas-field, dan permission yang tertulis konkret di `## Perubahan` kartu atau di `## Endpoint`/`## Galat`/`## Aturan` salinan kontrak ditulis ke PRD **persis sumbernya** — method, path, nama, tipe, sifat wajib/opsional, kode, dan pesan — dengan `Dasar` menunjuk baris sumbernya. Dilarang menambah, mengganti nama, atau "merapikan" delta itu, dan dilarang menanyakannya ulang ke user. Yang dikerjakan PRD di atasnya adalah yang tidak ada di sumber: syarat dan efek samping transisi, urutan evaluasi validasi, `## Impact map`, `## Migration requirements`, dan `## Task breakdown`. Sumber yang ternyata tidak dapat dipenuhi kode adalah kondisi berhenti — tiket dibuka ulang di pemiliknya, bukan dikoreksi di PRD.
- **`## Impact map` bervonis penuh.** Enam belas baris wajib hadir dengan vonis eksplisit. Tiap baris `terdampak` memikul bukti simbol konkret (`file:line`, nama entity/kolom, nama cache, berkas test) dan kolom `Mendarat di` yang menunjuk nomor baris `## Task breakdown`. Lima dimensi rawan bocor (2, 4, 11, 13, 16) wajib menyertakan jejak sapuan konkret pada vonis `tidak relevan` — dilarang menulis prosa tanpa simbol.
- **`## Task breakdown` berhenti pada unit dan permukaan, bukan berkas.** Tiap baris menamai satu unit perubahan terisolasi beserta permukaannya — modul, layer menurut `## Layer taxonomy` adapter, atau berkas migrasi — dan setiap item migrasi, mirrored path, serta konfigurasi memiliki barisnya sendiri. **Dilarang menetapkan path berkas `src/` konkret, urutan berkas, atau nama kelas test**: pemilihan berkas beserta penamaannya adalah wewenang tunggal `plan`, yang membacanya dari profil repositori dan adapter stack. Menetapkannya di sini membuat PRD dan brief sama-sama berwenang atas hal yang sama, dan setiap perbedaan penamaan yang wajar berubah jadi tuntutan amandemen PRD. Kolom "Kriteria selesai" merujuk `AC-{n}`; kolom `Bergantung pada` menjadi arah DAG antar-unit yang diturunkan `plan` jadi urutan brief.
- **Cakupan `## Acceptance criteria`.** Tiap endpoint memiliki minimal satu AC jalur sukses; tiap baris tabel error memiliki AC sendiri. Kolom "Cara verifikasi" menetapkan **jenis** alat ukurnya, bukan namanya: `test otomatis` bila AC itu wajib digerbangi test, atau `QA manual: <langkah konkret>` bila tidak dapat digerbangi test. Nama kelas test tidak ditulis di sini — `plan` menamainya dari konvensi repo, dan Check I menagih tiap AC bertanda `test otomatis` punya berkas test di `## File scope` brief pengklaimnya. Frasa generik ("diuji manual", "dicek QA") tetap cacat.

## Self-test pra-reviewer

Dijalankan `system-analysis` atas `PRD.md` yang baru ditulis, sebelum `prd-reviewer` didispatch, lewat `skills/_common/validate_doc.py --kind prd --taskdir <taskdir>`. Validator menagih butir mekanis (ID check di kurung siku) dan menerapkan pengecualian butir 9 sendiri; butir `MANUAL` dinilai penulis memakai prosa di bawah. Satu `FAIL` berarti PRD diperbaiki seketika lalu validator dijalankan ulang. Butir 1–2 menyandingkan PRD dengan akarnya, butir 3–8 memeriksa integritas PRD sendiri, butir 8b menutup arah baliknya — kontrak yang tak punya akar di mana pun — dan butir 8c menyandingkannya dengan sumber tersepakati.

1. **Cakupan `SC-{n}`** [P3]: `TASK.md` ada → tiap `SC-{n}`-nya disebut minimal satu kolom `Akar`, dan tiap `SC-{n}` di kolom `Akar` ada di `TASK.md`. `TASK.md` absen → seluruh kolom `Akar` berisi `—`.
2. **Batas ruang lingkup hulu** [P4 MANUAL]: tidak satu pun endpoint, transisi status, aturan validasi, atau baris `## Task breakdown` menyentuh butir `## Out of Scope` `TASK.md`. Kontrak yang menyentuhnya dikembalikan ke `backend:analyst` sebagai permintaan amandemen akar (`analyst/references/chain-rules.md` bagian 5) dan menunggu keputusan user di sana — bukan diterbitkan diam-diam, bukan pula dibuang sendiri.
3. **Realitas verifikasi AC** [P5]: kolom "Cara verifikasi" bernilai persis `test otomatis`, atau `QA manual:` diikuti langkah konkret; frasa generik dan nama kelas test gagal — penamaan berkas test milik `plan`.
4. **Struktur & frontmatter** [P6]: frontmatter `title` dan `status: DRAFT`; tepat satu H1 `# PRD: …`; sembilan seksi baku dengan nama dan urutan persis template.
5. **`## Impact map` penuh** [P7]: tepat 16 baris bernomor 1–16, vonis `terdampak` atau `tidak relevan`. Baris `terdampak` memuat bukti simbol dan `Mendarat di` = `Task breakdown #<n>` yang ada; dimensi rawan bocor (2, 4, 11, 13, 16) memuat jejak sapuan bersimbol sekalipun `tidak relevan`.
6. **Nol placeholder** [P8]: nol `TBD`/`TODO`, dan tidak ada sel tabel kosong maupun seksi kosong di empat pilar kontrak (`## API contract`, `## Status lifecycle`, `## Validation policy`, `## Permission & scope`).
7. **Anggaran `## Open questions`** [P9]: maksimal tiga entri, tiap entri memuat `sementara dipakai:` dan `terdampak:`. `terdampak:` yang menyebut `## Task breakdown` memblokir — PRD tetap `DRAFT` dan approval tidak diajukan.
7b. **Silang isi asumsi** [P9b] — predikat kedua `## Authoring rules`, satu-satunya yang tidak bersandar pada kolom yang ditulis penulis entri: token ber-backtick di `sementara dipakai:` yang muncul di `## API contract`, `## Status lifecycle`, `## Validation policy`, `## Permission & scope`, atau `## Task breakdown` membuat entri itu **memblokir**, apa pun isi `terdampak:`-nya. Validator hanya melihat token ber-backtick — tulis nilai, tipe, nama field, enum, role, dan ambang asumsi dalam backtick.
8. **Nol penetapan berkas** [P10]: `## Task breakdown` dan `## Acceptance criteria` tidak memuat nama berkas sumber (ekstensi stack) maupun nama kelas test; kolom `Permukaan` menamai modul atau layer. Nama berkas migrasi dikecualikan — ia hidup di `## Migration requirements`.
8b. **Kecukupan kontrak** [P10b MANUAL] — arah balik butir 1, dan butir yang tetap berlaku sekalipun `TASK.md` absen: ambil tiap field `## API contract`, nilai enum `## Status lifecycle`, aturan `## Validation policy`, baris `## Permission & scope`, baris tabel `## Error`, dan baris `## Task breakdown`, lalu periksa masing-masing berakar pada `SC-{n}`, `TAC-{n}`/`TBR-{n}` tiket sumber, baris sumber tersepakati, atau permukaan berbukti `file:baris` hasil Fase 1. Yang tak berakar pada satu pun adalah kegagalan: hapus barisnya, dilarang dicarikan dasar susulan. Butir 1 memvonis akar yang tak punya kontrak; butir ini memvonis kontrak yang tak punya akar, dan tanpanya PRD boleh membengkak sebanyak apa pun asalkan tiap `SC-{n}` kebetulan tersebut di suatu tempat.
8c. **Kesamaan dengan sumber tersepakati** [P11 MANUAL] — hanya bila `ticket_source` berupa tiket cepat atau tiket delegasi (`## Authoring rules`, 48 D7): tiap endpoint, field, galat, dan aturan yang tertulis konkret di sumber muncul di PRD persis sama dan ber-`Dasar` baris sumbernya; nol delta sumber yang hilang, berganti nama, atau berubah tipe. Tanpa sumber semacam itu butir ini lolos tanpa dinilai.
9. **Pengecualian**: `TASK.md` absen melewati butir 1 (seluruh kolom `Akar` berisi `—`) dan butir 2. Butir 3–8b tidak pernah dilewati; pada PRD tanpa `TASK.md`, butir 8b menyusut ke permukaan Fase 1 dan sumber tersepakati sebagai akar yang tersisa.

Hasilnya: keluaran validator ditambah satu baris per butir `MANUAL` (`butir <n>: lolos` atau `butir <n>: <jumlah> gagal — <daftar ID>`), dan dispatch `prd-reviewer` dilarang berangkat sebelum seluruhnya lolos.

## Contoh terisi — `orders-api` (dipangkas, tidak tersalin ke artefak)

Impact map di contoh ini memuat 3 dari 16 baris; artefak nyata wajib memuat 16 baris.

````markdown
---
title: Pembatalan order berstatus PAID
status: DRAFT
---

# PRD: Pembatalan order berstatus PAID — 2026-09-05

## API contract

### POST /orders/{id}/cancel
Membatalkan order `PAID` milik toko pemanggil selama stoknya belum dikurangi.
- Dasar: TBR-1

**Request field**

| Field | Tipe | Wajib | Validasi |
|---|---|---|---|
| — | — | — | tanpa body; `id` dari path, wajib UUID |

**Response sukses** (`200`)

```json
{ "id": "6f1c…", "status": "CANCELLED" }
```

**Error**

| Kondisi | Kode | Pesan |
|---|---|---|
| order bukan milik toko pemanggil | 404 | "order tidak ditemukan" |
| status bukan `PAID` atau stok sudah dikurangi | 409 | "ORDER_ALREADY_FULFILLED" |

## Status lifecycle

| Dari | Ke | Aktor | Syarat | Efek samping | Dasar |
|---|---|---|---|---|---|
| PAID | CANCELLED | pemilik toko | `stock_deducted_at` kosong | stok tiap item dikembalikan | TBR-1, TBR-2 |

## Validation policy
Kepemilikan toko diperiksa sebelum status; kegagalan kepemilikan mengembalikan 404 tanpa membocorkan status.

## Permission & scope

| Endpoint | Role/permission | Scoping yang berlaku | Dasar |
|---|---|---|---|
| `POST /orders/{id}/cancel` | `ORDER_CANCEL` | store dari konteks user | TBR-1 |

## Impact map

| # | Dimensi | Vonis | Bukti | Mendarat di |
|---|---|---|---|---|
| 1 | Definisi persistensi & kolom berubah | tidak relevan | `orders.stock_deducted_at` sudah ada — `db/migrations/0031_orders.up.sql:9` | — |
| 2 | Konsumen endpoint | tidak relevan | sapuan `POST /orders/{id}/cancel` di `internal/`: nihil pemanggil (endpoint baru) | — |
| 3 | Transisi lifecycle | terdampak | `internal/order/state.go:27` | Task breakdown #1 |

## Migration requirements
Tidak perlu — kolom dan tabel yang dibutuhkan sudah ada.

## Task breakdown

| Urutan | Deskripsi | Permukaan (modul / layer) | Bergantung pada | AC terkait | Kriteria selesai |
|---|---|---|---|---|---|
| 1 | Daftarkan transisi `PAID → CANCELLED` | `internal/order` · state | — | AC-1 | `state.Can(PAID, CANCELLED)` true |
| 2 | Endpoint cancel + pengembalian stok | `internal/order` · handler, service | 1 | AC-1, AC-2 | test AC hijau |

## Acceptance criteria

| AC | Skenario (Given/When/Then) | Cara verifikasi | Dasar | Akar |
|---|---|---|---|---|
| AC-1 | order `PAID` stok belum dikurangi → `POST /orders/{id}/cancel` → 200, status `CANCELLED`, stok kembali | test otomatis | TBR-1, TBR-2 | SC-1, SC-3 |
| AC-2 | order `PAID` stok sudah dikurangi → `POST /orders/{id}/cancel` → 409 `ORDER_ALREADY_FULFILLED` | test otomatis | TBR-1, TAC-2 | SC-2 |

## Open questions
Tidak ada — semua pertanyaan terjawab
````
