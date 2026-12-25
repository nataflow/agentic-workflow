# Rumah Tangga Taskdir

Dimuat `frontend:lead` Phase 2 hanya saat salah satu pemicunya muncul. Dua prosedur, keduanya atas keputusan user lewat `AskUserQuestion` dan keduanya dijalankan skrip — lead tidak pernah memindahkan, menghapus, atau menyunting taskdir dengan tangan.

`<chain.py>` dan `<taskdir_state.py>` adalah skrip yang sama dengan Precondition `frontend:lead`; `<archive_taskdir.py>` = `python3 <root plugin frontend>/skills/lead/scripts/archive_taskdir.py`, root yang sama dengan `taskdir_state.py`.

## 1. Segel isi mundur

**Pemicu**: `taskdir_state.py` memberi rute `chain.py seal --answer` (keadaan `PENUTUP`, detail *selesai tanpa segel*).

Rantai itu sudah selesai: `REPORT.md` ada dan review penutupnya `PASS`/`WARNING`. Ia tampil terbuka hanya karena commit di luar rantai (mis. `README.md`, atau kerja taskdir lain) mendarat sesudah review, sebelum segel tuntas ada (frontend < 0.27.0). Yang dinilai review tidak berubah, jadi review ulang tidak menambah apa pun.

1. Kumpulkan semua taskdir berute itu dan tanyakan **sekali** (sebut jumlah dan namanya):
   - *Segel semuanya* → untuk tiap taskdir: `<chain.py> seal --taskdir <taskdir> --answer "<jawaban user apa adanya>"`, lalu prosedur `nataflow-sync.md` (`--taskdir <taskdir>`).
   - *Review ulang* → `frontend:architect` Phase 4 atas taskdir yang dipilih user.
   - *Biarkan* → lanjut; taskdir itu muncul lagi di pemindaian berikutnya.
2. `CHAIN SEAL: [FAIL]` → sampaikan sebabnya apa adanya. Skrip menolak taskdir yang punya commit rantai `(<slug>)` pembawa kode sesudah `head` review: unit itu belum pernah dinilai, dan jalannya `frontend:architect` Phase 4, bukan segel.
3. Tutup satu baris: `SEGEL — <n> taskdir disegel tuntas · nataflow <segmen terakhir>`.

Keadaan `TUNTAS` bersegel (kejadian `tuntas` di `## Riwayat Rantai`, ditulis `chain.py seal` sesudah `REPORT.md` terbit) tidak tampil di pemindaian dan tidak terbuka lagi oleh commit apa pun. Taskdir bersegel menolak `draft`, `approve`, `amend`, dan `escalate`. Permintaan lanjutan atasnya dibuka sebagai taskdir baru; membuka segel hanya lewat `chain.py reopen --row <ROW> --reason <...>` (Phase 8) atas keputusan user.

## 2. Arsip taskdir

**Pemicu**: user meminta taskdir lama dibersihkan ("arsipkan taskdir lama", "bersihkan taskdir yang tidak dipakai"), pemindaian memuat lebih dari 5 taskdir `RUSAK`, atau Failure path 4 untuk direktori yang bukan artefak rantai.

1. Jalankan `<taskdir_state.py> --all` dan sajikan yang boleh diarsipkan: `TUNTAS`, `DITUTUP`, `RUSAK`, dan `AKAR`.
2. Tanyakan mana yang dipindah. Taskdir yang masih berjalan (`GATE`, `EKSEKUSI`, `TERHENTI`, …) dan ingin dibuang → `chain.py abandon --taskdir <taskdir> --reason <keputusan user>` lebih dulu, lalu prosedur `nataflow-sync.md`, supaya cerminnya tidak tertinggal berstatus berjalan. Sesudah diarsipkan, taskdir tidak lagi dapat disinkron.
3. `<archive_taskdir.py> --taskdir <nama> [<nama> ...] --answer "<jawaban user apa adanya>"`. Skrip menilai semuanya dulu, baru memindah: satu saja ditolak → tidak ada yang dipindah.
4. Tutup satu baris: `ARSIP — <n> taskdir → frontenddev/docs/.arsip/`.

Yang dilakukan skrip: memindahkan direktori utuh ke `frontenddev/docs/.arsip/<nama>` (tetap diabaikan git, tidak dipindai `taskdir_state.py`), dan mencatat satu baris per taskdir di `.arsip/arsip.log` (waktu, nama, keadaan, jawaban user). Tujuan yang sudah ada tidak pernah ditimpa. Slug taskdir terarsip tetap terpakai — commit rantainya masih di riwayat — jadi taskdir baru berslug sama tetap ditolak prasyarat `task` check 9. Memulihkan arsip = user memindahkan direktorinya kembali ke `frontenddev/docs/`.
