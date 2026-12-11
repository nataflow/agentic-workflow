# Langkah 42 — `backend:discuss`: diskusi teknis read-only berpijak profil, penelusur balikan, keluar ke tiket atau kesimpulan (D1–D4)

Sumber: diskusi user (2026-12-11) dalam `/discus-mode`: skill diskusi generik tidak bisa memakai aset plugin backend.
Selama `/discus-mode` gerbang backend diam (pengecualian 5), `backend:code-explorer` tidak boleh didispatch karena
menulis `.explore/*.md`, dan profil repo tidak ikut menjadi pijakan. Pemicu yang disebut user: konteks main loop boros
saat diskusi membaca banyak kode, dan diskusi lepas dari invariant/konvensi repo. Basis kode: commit `6ce7770`
(backend 0.28.0).

**Status (2026-12-11):** dikerjakan; backend 0.29.0. Test baru: `tests/backend/test_42_discuss.py`. Belum: uji
lapangan dan adaptasi `frontend:discuss`.

## Tujuan

Diskusi teknis di repo backend yang tetap read-only, tetapi berpijak pada profil `.claude/profile/backenddev/` dan
bisa menyerahkan penelusuran berat ke subagent tanpa meninggalkan berkas, lalu berakhir di salah satu dari dua pintu:
tiket `backend:ticket` atau kesimpulan di jawaban.

## Keputusan

- **D1 — skill plugin `backend:discuss`, hanya dipanggil user** (`disable-model-invocation: true`). Prinsip diskusi
  disalin dari `/discus-mode` karena plugin tidak boleh bergantung pada skill user. Karena model tidak pernah
  memilihnya sendiri, tidak ada perebutan rute dengan jalur cepat `EXPLORE_FACT` `tech-lead`: fakta murni tetap
  milik gerbang, menimbang pilihan milik `discuss` bila user mengetiknya. Gerbang SessionStart mengecualikan
  `/backend:discuss` beserta susulannya di pengecualian 5 (jumlah pengecualian tetap enam).
- **D2 — penelusur baru `backend:discuss-explorer`** (Read, Grep, Glob; sonnet), diturunkan dari
  `analyst:code-explorer`: prompt inline, balikan inline, tanpa `.explore/` dan tanpa `render_prompt.py`. Read-only
  ditegakkan oleh daftar tools, bukan prosa. Angka jendela baca dipaku ke `backend:code-explorer` (pola 27 K14).
  `backend:code-explorer` tidak dipakai karena laporannya ditulis ke disk, dan di repo yang belum pernah melewati
  gerbang penanda `backenddev/docs/.gitignore` belum ada sehingga laporannya membuat tree kotor.
- **D3 — dua pintu keluar** (keputusan user): `backend:ticket` atau kesimpulan di jawaban. `discuss` menjalankan lima
  kriteria Penjaga Ukuran `backend:ticket` (Fase 3) sebelum menawarkan tiket, supaya tiket yang disetujui user tidak
  ditolak di sana. Tidak lolos → kesimpulan, dan rute lanjutan (`/backend:tech-lead`, `/analyst:intake`,
  `/backend:debug`) hanya disebut, tidak dipanggil. Kesimpulan tidak ditulis ke berkas maupun nataflow.
- **D4 — serah terima tiket lewat `request` padat** (opsi a): satu kalimat perubahan, keputusan diskusi, dan rujukan
  `path:baris`. `backend:ticket` tidak diubah; ia tetap membaca ulang kode di gilirannya sendiri (Iron Law tiket),
  sehingga rujukan diskusi menjadi petunjuk verifikasi, bukan fakta yang disalin.

## Trade-off yang diterima

- Prinsip diskusi hidup di dua tempat (`/discus-mode` dan `backend:discuss`) tanpa test kesamaan; bentuk keduanya
  memang berbeda (sadar plugin vs. agnostik).
- `request` tiket yang panjang tersimpan apa adanya di kartu. Slot `konteks` di `backend:ticket` (opsi b) baru
  dibuka bila uji lapangan menunjukkan ini mengganggu.
- `discuss-explorer` tidak mengikuti protokol prompt berkas 32 T1; test 32 T1 mengecualikannya secara eksplisit.

## Blast radius

Baru: `skills/discuss/SKILL.md`, `agents/discuss-explorer.md`, `tests/backend/test_42_discuss.py`. Diubah:
`hooks/gate_text.py`, `tech-lead/SKILL.md`, `tech-lead/references/gate-scope.md`, `README.md`, `flow/backend.md`,
`CLAUDE.md`, `tests/hooks/test_gate_text.py`, `tests/backend/test_render_prompt_32.py`, `plugin.json`.
