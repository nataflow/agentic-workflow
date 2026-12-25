---
name: arch-review
description: Gunakan ketika struktur repo frontend secara keseluruhan perlu diaudit (lane REVIEW_AUDIT) - batas dan siklus antar fitur, letak folder terhadap skala repo, konsistensi dan bahasa Inggris penamaan, tanggung jawab berkas (SRP, DIP), kesederhanaan (KISS, DRY), serta keseragaman perilaku antar fitur selayer, diukur skrip lalu dibuktikan dari kode, sebelum refaktor struktur diajukan sebagai kerja baru; penilaian diff, satu fitur, atau taskdir tuntas milik frontend:review
---

## THE IRON LAW

- Read-only mutlak atas `src/`; perbaikan diajukan sebagai kerja baru lewat `frontend:lead`, tidak pernah ditulis di sini.
- Keluaran `measure_structure.py` adalah **kandidat**. Temuan lahir hanya sesudah kodenya dibuka dan dampaknya dapat disebut; kandidat tanpa dampak nyata dibuang, tidak diturunkan menjadi P3.
- Keputusan tim di profil menang atas standar umum: pola yang ditetapkan `structure.md`, `layer-adoption.md`, atau `invariants.md` bukan pelanggaran.
- P1 hanya untuk pelanggaran `invariants.md`. Prinsip (SRP, DIP, KISS, DRY) dan siklus berplafon P2.
- Tiap temuan menyebut **biaya**-nya: perubahan apa yang menjadi mahal atau berisiko bila dibiarkan. "Melanggar SOLID" bukan biaya.

## Precondition [REQUIRED]

1. Jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/arch-review/scripts/check_preconditions.py [--path <source root>] [--scale <small|medium|large>] [--write]`.
2. `PASS`: lanjut. `FAIL`: hentikan dan remediasi — path di luar repo atau bukan direktori → minta source root yang benar; profil/adapter → `frontend:profile`; `--write` dengan tree kotor → laporkan ke user.

## Parameter [REQUIRED]

- `path` — string — default `source_root` profil — source root yang diukur; monorepo diukur per aplikasi (`apps/web/src`).
- `scale` — string — default `""` — `small` | `medium` | `large`; kosong → diusulkan skrip dan dikonfirmasi user.
- `dimensions` — list — default semua — `modules`, `structure`, `naming`, `responsibility`, `simplicity`, `consistency`.
- `write` — boolean — default `""` — `true`: terbitkan temuan ke `frontenddev/reviews/` agar dapat menjadi `finding_source`; `false`: chat saja; kosong → ditanyakan bersama skala (Phase 1).

## Workflow

### Phase 0 — Acuan & Pengukuran

1. Baca profil: `structure.md`, `layer-adoption.md`, `invariants.md`, `drift.md`. Lalu `../contract/references/layer-patterns.md` bagian 4 (skala dan batas modul) dan 5 (penamaan), serta `## Layer taxonomy` adapter `stack`.
2. Jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/arch-review/scripts/measure_structure.py [--path <path>]`. Daftar yang terpotong `… n lagi` dibuka dengan `--limit` sebelum dimensinya dinilai.
3. Baris `PROFIL BASI` muncul (fitur belum tercatat, jumlah fitur berbeda dari disk, bukti menunjuk berkas atau simbol yang hilang) → acuan "profil menang" tidak lagi lengkap. Sebutkan isinya sebelum pertanyaan Phase 1 dan di laporan, sarankan `frontend:profile` REFRESH, lalu lanjutkan audit; fitur yang belum tercatat dinilai dari kodenya.
4. Baca baris cakupannya lebih dulu. Impor tak terselesaikan di atas 5% → grafnya tidak lengkap: sebut di laporan dan jangan menyimpulkan "tidak ada siklus".

### Phase 1 — Skala & Penerbitan

`scale` kosong → sajikan usulan skrip beserta alasannya lewat `AskUserQuestion` (opsi: usulan itu, dan skala di atas atau di bawahnya). Standar yang ditagih mengikuti skala terpilih; `pages/` atau API publik domain tidak ditagih di `small`.

`write` kosong → tanyakan dalam panggilan `AskUserQuestion` yang sama: terbitkan laporan ke `frontenddev/reviews/` (ter-commit, dapat menjadi `finding_source`) atau chat saja. `scale` sudah diisi dan `write` kosong → pertanyaan ini diajukan sendiri. User memilih terbit → jalankan ulang `check_preconditions.py [--path <path>] --scale <scale> --write` sebelum Phase 2; `FAIL` → sebut sebabnya dan lanjut sebagai laporan chat.

### Phase 2 — Enam Dimensi

Nilai tiap kandidat terhadap `references/structure-dimensions.md`: 1 Batas Modul · 2 Struktur & Skala · 3 Penamaan · 4 Tanggung Jawab · 5 Kesederhanaan · 6 Konsistensi Antar Fitur.

- Buka kode kandidat (read ber-offset, ≤60 baris per kandidat, maksimal 20 berkas) sebelum memutuskan. Kandidat di atas batas itu dinilai dari yang berdampak terbesar; yang tidak dibuka dicatat sebagai **Kandidat Belum Dibuka** beserta alasannya, terpisah dari yang gugur: kandidat yang tidak dibuka belum dinilai, bukan bersih.
- **Sapuan di luar skrip** [REQUIRED]: nol kandidat bukan bukti nol duplikasi. Jalankan daftar pencarian `references/structure-dimensions.md` bagian 5 sekali, dan sebut di laporan aturan yang dicari. Temuannya tunduk pada syarat yang sama: kode dibuka, biaya disebut.
- **Dimensi 6** dinilai berpasangan: buka berkas penyimpang dan satu anggota mayoritas kelompoknya (`seen_at`), lalu sebut perilaku yang berbeda. Kelompok tanpa penyimpang tidak dibuka satu per satu.
- Kandidat yang gugur dicatat beserta alasannya untuk Phase 4; satu alasan boleh menggugurkan sekelompok kandidat.
- Kandidat yang sudah tercatat di `drift.md` disebut `sudah tercatat di drift.md`, tidak dilaporkan sebagai temuan baru.
- Gejala dengan satu penyebab digabung menjadi satu temuan (mis. empat pasang fitur yang saling impor karena satu pembuat URL).

### Phase 3 — Triase

Severity menurut tabel `references/structure-dimensions.md` bagian 7. Verdict: `BLOCKED` ⇔ P1 > 0; `WARNING` ⇔ P2 > 0; selain itu `PASS`. Urutkan perbaikan dari yang paling murah dan memutus paling banyak ketergantungan. Dilarang mengusulkan pemindahan seluruh repo sekaligus.

### Phase 4 — Laporan

- Chat saja: skala, tabel enam dimensi, temuan, kandidat yang gugur, kandidat belum dibuka, dan urutan perbaikan.
- Terbit (`write: true` atau pilihan user di Phase 1): tulis `frontenddev/reviews/<YYMMDDhhmm>-arch-<slug>.md` persis `templates/arch-template.md`, lalu `python3 ${CLAUDE_PLUGIN_ROOT}/skills/review/scripts/validate_audit.py --path <berkas>` sampai `PASS` (bentuk yang ditagih: `validate_audit.py --rules`, bukan dengan membaca kode skrip), `git add <berkas>`, commit `docs(review): audit arch-<slug>`, lalu prosedur `lead/references/nataflow-sync.md` (`--repo-docs review`).

## Guardrails

- **READ-ONLY**: satu-satunya berkas yang boleh ditulis adalah `frontenddev/reviews/<berkas>` pada laporan yang diterbitkan.
- **UKURAN BUKAN PELANGGARAN**: berkas 600 baris dengan satu alasan berubah bukan temuan SRP; berkas 80 baris dengan tiga alasan berubah adalah temuan.
- **DRY ATURAN, BUKAN BENTUK**: kode yang mirip tetapi berubah karena alasan berbeda tidak digabung.
- **ONE ADAPTER**: penamaan dan letak layer dari adapter `stack` profil; dilarang menghakimi repo Svelte dengan pola hook React.
- **RATIONALIZATION PREVENTION**:
  - "Skripnya sudah menandai, langsung saya laporkan" — kandidat tanpa kode yang dibuka adalah tebakan.
  - "Skrip tidak menemukan duplikasi, jadi dimensi 5 PASS" — skrip hanya melihat teks yang sama; aturan yang salinannya sudah berbeda dicari lewat sapuan.
  - "Batas modulnya bersih, jadi strukturnya sehat" — fitur yang rapi batasnya masih bisa mengerjakan hal yang sama dengan lima cara; itu dimensi 6.
  - "Kandidat sisanya saya anggap gugur" — gugur berarti dibuka lalu ditolak; yang tidak dibuka ditulis belum dibuka.
  - "Repo ini seharusnya memakai struktur standar" — profil mencatat keputusan tim; standar hanya mengisi yang belum diputuskan.
  - "Sekalian saya pindahkan berkasnya" — pemindahan mengubah impor di banyak tempat; itu kerja baru lewat `frontend:lead`.
  - "Tambah abstraksi supaya lebih SOLID" — lapisan tanpa kebutuhan nyata adalah temuan KISS, bukan perbaikan.

## Output [REQUIRED]

Tutup satu baris: `ARCH-REVIEW (<path> · <scale>) — <PASS | WARNING | BLOCKED> · <x> P1, <y> P2, <z> P3 · <chat | frontenddev/reviews/<berkas> @ <sha> · nataflow <segmen>>`. Temuan P1/P2 pada laporan yang diterbitkan disertai kalimat: `Perbaikan diajukan lewat frontend:lead dengan finding_source <path>.` Laporan chat menyebut bahwa ia perlu diterbitkan (`write: true`) sebelum dapat menjadi `finding_source`.

## Failure path

1. **Skrip pengukur `FAIL`** (tanpa berkas kode, path salah): hentikan; minta source root yang benar.
2. **Repo tidak feature-first** (nol fitur terdeteksi): dimensi 1 dan 6 ditulis `TIDAK DAPAT DIUKUR`, bukan `PASS`; nilai dimensi 2 dari `structure.md` profil.
3. **Monorepo**: ukur per aplikasi; laporan menyebut aplikasi yang tidak diukur.
4. **Kode bertentangan dengan profil** (profil basi): catat sebagai catatan laporan dan arahkan ke `frontend:profile` REFRESH; jangan memilih salah satunya diam-diam.

## STYLE

- Imperatif aktif; `file:baris` presisi; cuplikan minimal.
- Nama prinsip hanya label; isi temuan adalah bukti, biaya, dan langkah perbaikan terkecil.
