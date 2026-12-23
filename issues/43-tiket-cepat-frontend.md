# Langkah 43 — `frontend:ticket`: tiket teknis cepat berbukti kode untuk repo frontend (T1–T6)

Sumber: permintaan user (2026-12-23): skill ticket di plugin frontend dengan konsep seperti `backend:ticket`
(Langkah 40, yang menunda `frontend:ticket`). Basis kode: commit `a44b3a8` (frontend 0.22.0).

**Status (2026-12-23):** dikerjakan; frontend 0.23.0. Test baru: `tests/frontend/test_43_tiket_cepat.py`. Belum: uji
lapangan.

## Tujuan

Permintaan frontend kecil yang sudah jelas menjadi tiket teknis spesifik: kondisi sekarang berbukti `path:baris`,
perubahan, `AC-{n}`, dan kebutuhan API, dengan 0–1 pertanyaan dan satu persetujuan, siap diserahkan ke `frontend:lead`
sebagai `ticket_source` di sesi lain.

## Keputusan

- **T1 — skill terpisah `frontend:ticket`**, di luar gate `lead`, tanpa subagent, jatah 3 kali baca berkas kode. Teks
  SessionStart mengecualikan `/frontend:ticket` dan "buatkan tiket …" (pengecualian menjadi enam).
- **T2 — lokal, tidak di-commit** di `frontenddev/tickets/<YYMMDDhhmm>-<slug>/TICKET.md`, dengan penanda `.gitignore` `*`.
- **T3 — tercermin ke nataflow** beridentitas `{"source":"frontenddev","ticket_key":"<ticketdir>"}`.
  `sync_payload.ticket_key` mengembalikan identitas (bukan lagi string), sehingga workdir menempel ke task tiket.
- **T4 — serah terima memakai segel tiket yang sudah ada.** `ticket_source_verdict` menerima path
  `frontenddev/tickets/…`: wajib `status: READY` dan segel cocok, tanpa `elicitation`. Path analyst tidak berubah.
- **T5 — skrip diadaptasi, bukan modul bersama.** `precondition_lib.py` kedua plugin berbeda, dan backend tidak perlu
  dirilis ulang. Fungsi yang netral terhadap plugin dijaga identik oleh test. Placeholder yang ditolak hanya
  `<isi: …>`: pola backend `{{` salah menolak `style={{ … }}` dan interpolasi i18n `{{name}}`.
- **T6 — `## Kebutuhan API`** menggantikan `## Dampak Kontrak` (keputusan user): `tidak ada` | `tersedia` |
  `menunggu backend`. Ini fakta, bukan lane. Untuk `menunggu backend`, `lead` menanyakan kesiapan API sebelum akar
  dikunci dan tidak menolak tiketnya (keputusan user).

## Batas yang diterima

- Tiket kecil yang menambah field DTO tetap masuk `FAST_FORWARD` dan melewati `CONTRACT`; aturan lane tidak diubah.
- `ticket_key` tanpa nama repo (pola Langkah 40): dua repo dengan tiket bermenit dan ber-slug sama berhenti `FAIL`
  "task ber-ticket_key sama" sebelum tool tulis apa pun.
- Di luar cakupan: rute dari `analyst:intake` dan tiket lintas repo.

## Blast radius

Baru: `skills/ticket/` (`SKILL.md`, `scripts/ticket.py`, `scripts/check_preconditions.py`,
`templates/ticket-template.md`). Diubah di plugin frontend: `skills/_common/precondition_lib.py`,
`skills/_common/sync_payload.py`, `hooks/gate_text.py`, `lead/SKILL.md`, `lead/references/permintaan-baru.md` Phase 7,
`lead/references/nataflow-sync.md`, `task/SKILL.md`, `task/templates/task-template.md`, `agents/code-reviewer.md`,
`README.md`. Di luar plugin: `flow/frontend.md`, `flow/quickdev.md`, `CLAUDE.md`, `tests/test_smoke.py`,
`tests/hooks/test_gate_text.py`.
