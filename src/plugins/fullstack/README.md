# fullstack

Plugin untuk **memahami seluruh aplikasi dari satu root**: folder non-git yang menampung repo-repo aplikasi, baik
satu proyek maupun banyak proyek di satu perusahaan.

```
wms/                    company/
├── api/       (git)    ├── wms/
└── frontend/  (git)    │   ├── api/       (git)
                        │   └── frontend/  (git)
                        └── erp/
                            ├── api/       (git)
                            └── frontend/  (git)
```

Plugin ini tidak menulis kode di repo anak. Ia membaca profil yang sudah dibuat `backend:profile` dan
`frontend:profile` di tiap repo, menjawab tiga jenis pertanyaan, dan sejak Langkah 44 menyiapkan kerja yang menyentuh
backend dan frontend sekaligus (bagian **Kerja Lintas BE+FE**):

| Jalur | Pertanyaan | Cara | Hasil |
|---|---|---|---|
| `PETA` | "aplikasi apa saja", "stack tiap repo", "siapa memanggil siapa", "repo mana yang belum diprofilkan" | skrip membaca profil dan git, tanpa membaca kode | `.fullstack/PETA.md` |
| `TELUSUR` | satu layar, fitur, endpoint, entitas, atau integrasi: di mana, dan siapa memanggil siapa | subagent `repo-scout` per repo, dipandu profil | `.fullstack/explore/<YYMMDDhhmm>-<slug>.md` |
| `ALUR` | bagaimana sesuatu bekerja di dalam satu repo atau lebih: langkah per layer, aturan bisnis, permukaan | subagent `backend-explorer` / `frontend-explorer` per repo, dipandu profil | `.fullstack/explore/<YYMMDDhhmm>-<slug>.md` berjalur `ALUR` |

Kerja perubahan kode tidak dilakukan di sini. Laporan menutup dengan arahan `cd <repo>` lalu `backend:tech-lead`
atau `frontend:lead`; kerja lintas BE+FE lebih dulu disepakati sebagai kontrak di root.

## Instalasi

```
/plugin marketplace add <owner>/<repo>          # atau path lokal: ./path/ke/agentic-workflow
/plugin install fullstack@nataflow
```

Jalankan Claude Code dari root multi-repo, lalu tanya langsung atau panggil `/fullstack:explore`. Prasyarat:
`python3` ≥ 3.12 dan `git`. Repo aplikasi perlu sudah diprofilkan. Repo tanpa profil tetap tercatat di peta, tetapi
tidak ditelusuri.

## Skill & Subagent

| Komponen | Peran |
|---|---|
| `fullstack:explore` | titik masuk pemahaman; memilih jalur dan lingkup, membangun peta, mendispatch subagent, menyusun laporan |
| `fullstack:lead` | titik masuk kerja lintas BE+FE; merutekan dari keadaan di disk, menampilkan status, menutup integrasi |
| `fullstack:ticket` | tiket teknis FE+BE yang sudah jelas di `.fullstack/tickets/`, berbukti explorer, disegel |
| `fullstack:contract` | kontrak BE+FE `CONTRACT.md` dari tiket READY, direview `contract-reviewer`, disegel |
| `fullstack:delegate` | memecah kontrak menjadi satu tiket per repo lewat `backend:ticket`/`frontend:ticket` mode delegasi |
| `fullstack:contract-reviewer` | subagent read-only (sonnet) penilai kontrak terhadap tiket sumber dan kode kedua repo |
| `fullstack:repo-scout` | subagent read-only (haiku, kuota 10 pemanggilan) yang menelusuri permukaan satu repo berprofil; mengembalikan bukti `path:baris`, tabel endpoint, dan tabel panggilan |
| `fullstack:backend-explorer` | subagent read-only (sonnet, kuota 20/40 pemanggilan) yang menelusuri alur di dalam satu repo backend: entry point, langkah per layer, aturan bisnis, batas transaksi, permukaan runtime |
| `fullstack:frontend-explorer` | subagent read-only (sonnet, kuota 20/40 pemanggilan) yang menelusuri alur di dalam satu repo frontend: route dan layar, komponen, hook/store, service HTTP, DTO, cache |

Kedua explorer diadaptasi dari `code-explorer` plugin `backend` dan `frontend`, tetapi berjalan dari root: profil
dibaca di `<root>/<repo>/`, tanpa `Write` dan tanpa laci taskdir, dan balikannya disusun skill menjadi laporan.
Semua pembacaan kode repo anak dari root lewat ketiga subagent ini, bukan subagent `Explore` bawaan.

## Peta Aplikasi

`workspace.py peta --write` menulis `.fullstack/PETA.md` dari profil saja:

- **Backend**: tabel domain dari `domain-map.md`, daftar permukaan runtime, dan baris `external:` (panggilan keluar)
  dari `surface-map.md`.
- **Frontend**: stack dan framework dari `index.json`, kutipan butir **Features Path** dan **Route Definitions** dari
  `structure.md`, dan nama permukaan dari `surface-map.md`.
- **Hubungan antar aplikasi**: frontend → backend untuk proyek yang punya tepat satu backend, dan pemetaan yang sudah
  dikonfirmasi di `layanan.json`. Panggilan keluar yang belum dipetakan tercantum sebagai "belum dipetakan".
- **Kesegaran profil**: jumlah commit yang menyentuh `source_root` sejak profil terakhir di-commit. Lebih dari 50
  commit, profil ditandai tertinggal dengan arahan REFRESH.
- **Belum terpetakan**: repo tanpa profil, profil rusak, atau baris profil di luar format, beserta arahannya.

## Alur

Jalur `ALUR` menjawab "bagaimana X bekerja": maksimal 4 explorer berjalan paralel dalam satu putaran, satu per repo
(atau per peran untuk repo berprofil ganda). Kedalaman `ringkas` secara default (satu alur utuh berbukti); `menyeluruh`
dipakai bila user meminta detail seperti cabang error atau transaksi. Laporan `ALUR` memuat `## Alur` (langkah
bernomor per repo), `## Aturan Bisnis`, dan `## Permukaan`, tanpa `## Jahitan`. Repo tanpa profil `VALID` ditolak
`explore.py new --jalur ALUR`. Alur yang memanggil repo lain berhenti di batas repo; penerimanya dicari lewat
`TELUSUR`, dan laporan kedua jalur saling memanen lewat `explore.py list`.

## Jahitan

Pada jalur `TELUSUR`, pemanggilan HTTP di frontend dan panggilan keluar backend dicatat sebagai **panggilan**, route
backend sebagai **endpoint**. `explore.py seam` mencocokkannya dan menulis tabel `## Jahitan`:

| Status | Arti |
|---|---|
| `COCOK` | target pasti, endpoint cocok ada di repo target |
| `TIDAK_ADA_DI_TARGET` | target pasti, endpoint cocok tidak ditemukan di yang disisir |
| `DUGAAN` | target belum pasti; path cocok dengan tepat satu calon repo |
| `AMBIGU` | target belum pasti; path cocok dengan lebih dari satu calon repo |
| `TAK_DIKENAL` | target belum pasti; tidak cocok dengan calon mana pun |
| `TAK_TERPANGGIL` | endpoint tanpa pemanggil dalam cakupan sisir (informasi, bukan cacat) |

Target dianggap pasti hanya bila (a) frontend memanggil di proyek yang punya tepat satu backend, atau (b) pemetaan
`<pemanggil> + <nama config>` → `<repo>` sudah dikonfirmasi user di `.fullstack/layanan.json`. Pemetaan dicatat lewat
nama config (mis. `WMS_API_URL`), bukan nilainya, karena scout dilarang membuka `.env*`.

```json
{
  "versi": 1,
  "peta": [
    {"pemanggil": "erp/api", "target": "WMS_API_URL", "repo": "wms/api", "prefix": "/api/v1"}
  ]
}
```

## Kerja Lintas BE+FE

Langkah 44 menyiapkan jalan supaya frontend tidak menunggu backend. Sejak backend 0.31.0 (Langkah 48) BRD backend
dihapus dan PRD hanya terbit untuk kontrak yang belum disepakati di tiket atau kontrak ini:

```
analyst:intake (bisnis) ─┐
                         ├─► fullstack:contract ─► fullstack:delegate ─┬─► <be>: backend:ticket ─► backend:tech-lead
fullstack:ticket (jelas) ┘    CONTRACT.md            delegate.py check  └─► <fe>: frontend:ticket ─► frontend:lead
                              bersegel                                         (paralel, sesi tiap repo)
```

1. **Tiket sumber.** Permintaan bisnis dielisitasi `analyst:intake` di root (`analyst/tickets/` tetap jalan di folder
   non-git). Permintaan teknis yang jelas ditulis `fullstack:ticket`.
2. **Kontrak.** `contract.py new` membuat `CONTRACT.md` dari tiket READY: `## Kondisi Sekarang` berbukti kedua repo,
   `## Cakupan AC` (tiap AC tiket bertag `BE`, `FE`, atau `BE+FE`), `## Endpoint` (sifat `baru`/`berubah`/`tetap`,
   status HTTP, tabel field `wajib`/`opsional`), `## Galat`, `## Aturan`. `approve` menuntut `check` PASS dan vonis
   `contract-reviewer` PASS atas sidik isi sekarang. Segelnya algoritma yang sama dengan tiket analyst dan tiket repo.
3. **Delegasi.** Satu tiket per repo lewat `ticket.py new --kontrak <CONTRACT.md> --induk-ac <n,…>`: salinan kontrak
   ikut ke ticketdir, batas AC naik ke 10, dan frontend boleh merancang layar baru. Salinan yang berubah membuat tiket
   `DRIFT` dan ditolak `ticket_source`. `delegate.py check` menagih tiap AC induk dipikul tiket READY.
4. **Kerja per repo.** Backend tidak menerbitkan PRD untuk endpoint dan aturan yang tertulis di kontrak (perluasan
   B4); frontend tidak menanyakan kesiapan API. Keduanya bisa dikerjakan bersamaan di sesi masing-masing.
5. **Integrasi.** `delegate.py status` menampilkan taskdir dan `REPORT.md` tiap tiket turunan; sesudah user
   mengonfirmasi uji integrasi, `delegate.py close` menutupnya dan `contract.py sync` menandai task induk `done`.

Nataflow: kontrak menjadi task induk `{"source":"fullstack","contract_key":…}` (config `.claude/nataflow.json` di
root); tiket turunan tetap task sendiri dengan `contract_key` di metadata sebagai rujukan sampai nataflow punya subtask.

## Mengecualikan Proyek atau Repo

Repo warisan, infra, atau proyek yang memang tidak perlu dipahami bisa dikecualikan lewat `.fullstack/abaikan`,
gaya `.gitignore`: satu pola per baris, `#` untuk komentar.

```
# proyek warisan, seluruh repo di dalamnya
legacy-erp
# satu repo
wms/api-lama
# semua repo bernama infra di proyek mana pun
*/infra
```

Pola tanpa `/` mengena nama proyek atau repo di tingkat mana pun; pola dengan `/` mengena path relatif root. Yang
dikecualikan tidak di-scan, tidak bisa di-scout, dan tidak dihitung plafon 60 repo, tetapi tetap disebut di seksi
`## Dikecualikan` `PETA.md`. Cukup minta "abaikan repo X" ke Claude, atau jalankan
`workspace.py abaikan tambah <pola>` / `hapus <pola>` / `list`.

## Artefak

Semua artefak tinggal di root, tidak di repo anak. Root bukan repo git, jadi tidak ada commit.

| Berkas | Penulis | Sifat |
|---|---|---|
| `.fullstack/PETA.md` | `workspace.py peta --write` | ditulis ulang utuh tiap kali dibangun |
| `.fullstack/explore/<YYMMDDhhmm>-<slug>.md` | kerangka `explore.py new` (`--jalur TELUSUR` atau `ALUR`), isi oleh skill, jahitan `explore.py seam --write` (`TELUSUR` saja) | frontmatter mencatat jalur dan SHA tiap repo; `list` menandai laporan basi |
| `.fullstack/layanan.json` | `explore.py layanan set/hapus` | pemetaan layanan yang dikonfirmasi user |
| `.fullstack/abaikan` | `workspace.py abaikan tambah/hapus`, atau disunting tangan | pola proyek/repo yang dikecualikan |
| `.fullstack/tickets/<YYMMDDhhmm>-<slug>/TICKET.md` | `tiket.py new`, isi oleh `fullstack:ticket` | DRAFT → READY bersegel → CANCELLED |
| `.fullstack/kontrak/<YYMMDDhhmm>-<slug>/CONTRACT.md` | `contract.py new`, isi oleh `fullstack:contract` | DRAFT → APPROVED bersegel → (`integrasi: SELESAI`) / CANCELLED |
| `<repo>/<backenddev\|frontenddev>/tickets/…/CONTRACT.md` | `ticket.py new --kontrak` plugin repo | salinan kontrak; tidak pernah disunting |

## Penegakan Mekanis

| Skrip | Menjaga |
|---|---|
| `skills/explore/scripts/check_preconditions.py` | root bukan repo git, ada repo, minimal satu profil `VALID`, `.fullstack/` bisa ditulis, `layanan.json` terbaca |
| `workspace.py scan` | peta proyek dan repo (dua tingkat, plafon 60 repo), pengecualian `.fullstack/abaikan`, status profil, kesegaran profil |
| `contract.py check` / `approve` | seksi kontrak, bukti di repo kontrak, AC = tiket sumber dan bertag kedua sisi, endpoint bersifat dan berstatus HTTP, tabel field atau bukti handler, review PASS atas sidik sekarang |
| `delegate.py check` / `close` | tiket turunan per repo bersegel kontrak sekarang, tiap AC bertag sisi dipikul tiket READY; penutupan hanya bila tiap tiket punya taskdir ber-`REPORT.md` |
| `tiket.py check` | seksi tiket, bukti di kedua repo, AC kanonik ≤ 8 |
| `explore.py check` | frontmatter, urutan seksi dan bentuk tabel per jalur, rujukan `<repo>/<path>:<baris>` menunjuk berkas dan baris yang ada, `## Jahitan` sama dengan `seam` (`TELUSUR`) atau tiap repo punya langkah alur berbukti (`ALUR`), arahan untuk profil rusak, celah untuk `DUGAAN`/`AMBIGU` (`TELUSUR`) atau rujukan di tiap baris tabel (`ALUR`), tanpa `TBD`/`TODO` |

## Batas Dengan Plugin Lain

- **backend / frontend**: sumber profil, dan sumber turunan kedua explorer. Di root satu proyek, gerbang keduanya hanya
  menunjuk repo miliknya dan menyebut `/fullstack:explore` untuk semua pemahaman kode repo anak, bukan `Explore`
  bawaan. Di root multi-proyek keduanya diam.
- **backend / frontend (Langkah 44)**: `ticket.py` kedua plugin punya mode delegasi (`--kontrak`, `--induk-ac`) dan
  `precondition_lib.contract_copy_problem` yang identik; salinan kontrak ditagih `ticket_source`.
- **analyst**: tiket READY di `analyst/tickets/` root menjadi sumber `fullstack:contract`. **product**: tidak terhubung.

## Sengaja Belum Ada

- Monorepo satu-git dan root lebih dari dua tingkat.
- Mengecualikan folder di dalam repo dari penelusuran scout.
- Explorer untuk repo tanpa profil, dan putaran kedua jalur `ALUR`.
- Pagar mekanis yang menolak subagent `Explore` bawaan di root (saat ini lewat teks skill dan gerbang).
- Pencocokan field DTO antar pemanggil dan penerima.
- Permukaan selain HTTP (messaging, gRPC, websocket, MCP).
- Ringkasan naratif di `PETA.md`; peta tetap mekanis.
- Sinkron peta atau laporan ke nataflow (kontrak sudah, Langkah 44).
- Relasi subtask asli di nataflow; tiket turunan merujuk induk lewat metadata `contract_key`.
- Lebih dari satu backend atau frontend dalam satu kontrak.
