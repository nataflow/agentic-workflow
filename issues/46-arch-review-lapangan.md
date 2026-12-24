# Langkah 46 — `frontend:arch-review`: perbaikan sesudah uji lapangan pertama (L1–L5)

Sumber: review pemakaian di `hkm/nocan/dashboard` (2026-12-24, audit `9f1e3e0`). Kelima temuan audit itu sahih dan sudah
diperbaiki di sana, tetapi kedua P2 ditemukan inisiatif model, bukan oleh skrip atau langkah skill.
Basis kode: commit `2112771` (frontend 0.25.0). Baseline tidak diukur ulang (keputusan user); suite dijalankan di akhir.

## Temuan dan keputusan

- **L1 — duplikasi terpenting lolos.** Blok 10 baris baru dilaporkan bila sama di ≥3 berkas. Dua controller daftar yang
  identik 51 baris lolos karena salinan ketiga sudah berbeda, dan aturan satu baris (galat → pesan) tidak pernah terlihat.
  → Skrip menambah *pasangan berkas* (≥25 baris identik) dan *ekspresi keputusan* (ternary bersyarat yang sama sesudah nama
  variabel dinormalkan, ≥3 berkas). `SKILL.md` mewajibkan satu sapuan aturan di luar daftar skrip.
- **L2 — penjaga batas salah dilaporkan.** Hanya dependensi `package.json` yang dibaca, sehingga `no-restricted-imports`
  tidak terlihat, dan `eslint-plugin-import` tanpa aturan batas dihitung sebagai penjaga.
  → Aturan dibaca dari konfigurasi lint; `eslint-plugin-import(-x)` hanya dihitung lewat aturannya. Keluaran menjadi
  `tidak terdeteksi`, karena konfigurasi bersama dari paket lain tidak terbaca.
- **L3 — `*.mutation` dituduh menyimpang dari `*.query`.** Keduanya peran sah di satu folder `api/`; begitu juga
  `.controller.ts` dan `.controller.svelte.ts`. → Disetarakan sebelum mayoritas dihitung.
- **L4 — profil basi tidak terlihat.** → Skrip melaporkan fitur di disk yang tidak ada di daftar *Features Path*, dan bukti
  profil yang berkasnya sudah tidak ada. Peringatan, bukan `FAIL`: audit tetap berguna, tetapi user memilih dengan sadar.
- **L5 — menerbitkan butuh panggilan kedua, dan kandidat gugur hanya ada di chat.** → Pertanyaan terbit digabung dengan
  pertanyaan skala; template mendapat `## Kandidat yang Gugur`.

## Blast radius

| Area | Berkas | Alasan |
|---|---|---|
| Perilaku | `skills/arch-review/scripts/measure_structure.py` | L1–L4; pemakainya hanya `SKILL.md` arch-review dan test |
| Prosa | `arch-review/SKILL.md`, `references/structure-dimensions.md`, `templates/arch-template.md` | L1–L5 |
| Dokumen | `README.md` plugin, `flow/frontend.md`, `CLAUDE.md` | perilaku dan versi |
| Test | `tests/frontend/test_46_arch_review_lapangan.py` | regresi |

**Diperiksa dan tidak disentuh:**

- `validate_audit.py`: dipakai juga oleh `review` dan `architect`. `## Kandidat yang Gugur` tidak ber-heading temuan, jadi
  lolos apa adanya.
- `arch-review/scripts/check_preconditions.py`: daftar fitur dihitung `Modules` di pengukur; menyalinnya berarti dua rumah.
- `_common/precondition_lib.py` dan berkas yang wajib identik dengan `backend`.
- `lead`, `review`, hook, dan `sync_payload.py`: tidak membaca keluaran pengukur maupun isi seksi laporan.
- Kunci `--json` lama tetap ada; hanya ditambah (`duplicate_pairs`, `repeated_decisions`, `profile`).

## Tahap

1. L2 dan L3 (menghapus kandidat palsu). 2. L1. 3. L4. 4. L5 dan prosa. 5. Uji di repo lokal, dokumen, versi, suite dan lint.

## Hasil

**Status (2026-12-24):** dikerjakan; frontend 0.26.0 di branch `feat/46-arch-review-lapangan`. Suite: 3606 lulus, 5 dilewati;
lint 0 FAIL, 0 WARN. Belum: uji lapangan skill penuh dengan alur baru.

Pengukur dijalankan ulang di 14 repo frontend lokal tanpa crash (terlama 3,7 detik untuk 849 berkas):

- `nocan/dashboard` pada commit yang diaudit: P2-1 (9 + 3 tempat) dan P2-2 (pasangan 51 baris) kini muncul sebagai kandidat,
  keempat tuduhan `*.mutation` hilang, dan `price-group` dilaporkan belum tercatat. Pada `HEAD`: penjaga eslint terbaca, dan
  tiga bukti profil ke `auth-storage.service.ts` dilaporkan hilang.
- `wms-svelte`: aturan galat yang sama di 65 tempat dan aturan paginasi di 43 tempat.
- Temuan palsu yang diperbaiki saat uji: profil yang hanya menulis "33 fitur" dituduh basi, dan ternary berisi template
  literal dianggap sama karena isinya dikosongkan `mask`.

**Batas yang tersisa:** varian aturan yang berbeda bentuk dikelompokkan terpisah (di dashboard, varian ketiga hanya di satu
berkas sehingga tidak muncul); itulah tugas sapuan di `SKILL.md`. Konfigurasi lint dari paket bersama tidak terbaca.
