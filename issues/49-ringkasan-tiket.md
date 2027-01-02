# Langkah 49 — ringkasan tiket cepat menjadi `summary` task nataflow (R1–R5)

Sumber: diskusi user (2027-01-02). Tujuannya LLM cukup membaca judul dan ringkasan untuk tahu gambaran sebuah task, dan
membuka detail hanya bila perlu.

## Fakta awal

- `ticket.py sync` kedua plugin mengirim kartu utuh sebagai `description`. Dari 575 tiket di disk, kebanyakan 2–6 KB.
- `list_task` mengembalikan id, code, judul, status, workspace, dan parent. `description` hanya keluar dari `get_task`.
- Skill `planning` (pribadi) dan `quickdev:plan` memakai `description` task sebagai spesifikasi utama.
- nataflow-api menambah kolom `tasks.summary` (migrasi 000029): opsional di `create_task`; di `update_task` absen atau
  `null` mempertahankan dan `""` mengosongkan; selalu keluar dari `get_task`.

## Keputusan

- **R1 — ringkasan berdiri sendiri, `description` tetap kartu penuh.** Memendekkan `description` ditolak: `planning` dan
  `quickdev` akan menyusun rencana dari ringkasan tanpa AC dan bukti, tanpa galat apa pun.
- **R2 — `## Ringkasan` seksi pertama kartu**, sehingga ikut disetujui dan disegel. `check` menagih terisi, ≤ 300 karakter
  (dihitung sesudah spasi dan ganti baris dirapatkan), bukan daftar, dan tanpa `path:baris`. Larangan mengulang judul
  hanya prosa: skrip tidak bisa menilainya dengan andal.
- **R3 — dikirim sebagai parameter `summary`** di `create_task` dan `update_task`. Kartu tanpa seksi itu menghilangkan
  parameternya, bukan mengirim `""`, supaya ringkasan yang diisi manual di server tidak terhapus. Perubahan berada di
  `ticket.py`; `nataflow_sync.py` tidak disentuh karena byte-identical di enam tempat.
- **R4 — tiket lama tidak diisi massal.** Yang READY tetap sah (segel tidak berubah) dan tetap tersinkron; ringkasan
  baru diminta ketika tiketnya dibuka ulang.
- **R5 — cakupan `backend:ticket` dan `frontend:ticket`.** Tiket delegasi fullstack ikut karena dibuat lewat kedua skill
  ini. `analyst`, `fullstack:ticket`, `fullstack:contract`, dan task taskdir belum mengirim `summary`.

## Blast radius

- Kedua plugin: `skills/ticket/{SKILL.md,scripts/ticket.py,templates/ticket-template.md}`; `backend/README.md`.
- `flow/backend.md`, `flow/frontend.md`.
- Test: `test_40_tiket_cepat.py`, `test_43_tiket_cepat.py`, `test_lapangan_b5_b6_b11.py`, `kontrak_helpers.py`, dan server
  palsu `nataflow_fake.py` (semantik `summary` mengikuti nataflow-api).
- Versi: backend 0.32.0, frontend 0.28.0.

## Urutan rilis dan sisa

- nataflow-api ber-`summary` harus aktif lebih dulu. Server lama membuang parameter yang tidak dikenalnya tanpa galat,
  sehingga sinkron terlihat sukses dan ringkasannya hilang. Pemulihannya: `ticket.py sync --push` ulang.
- **Sisa di nataflow-api**: `list_task` belum menampilkan `summary` (`taskView`). Sebelum itu ada, memindai banyak task
  tetap butuh `get_task` per task dan manfaat hemat konteksnya belum terasa.
- Belum: uji lapangan mutu ringkasan pada tiket nyata.
