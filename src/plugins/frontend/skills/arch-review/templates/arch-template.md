# ARCH Template — audit struktur `arch-review`

Rumah kanonik bentuk `frontenddev/reviews/<YYMMDDhhmm>-arch-<slug>.md`. Kerangka temuannya sama dengan `review/templates/audit-template.md`, sehingga divonis `validate_audit.py` yang sama dan sah sebagai `finding_source`. Aturan ID, `> Status:`, dan `verdict` ada di bagian 2 template itu.

---

## 1. Template Kanonik

````markdown
---
artifact: AUDIT_REVIEW
target: arch
scope: <source root>
scale: <small | medium | large>
stack: <stack-id>
verdict: <PASS | WARNING | BLOCKED>
p1: <n>
p2: <n>
p3: <n>
reviewed_at: <YYYY-MM-DD>
---

# Architecture Review — <slug>

## Summary
- Stack: <stack-id>
- Objek: <source root> · skala <scale>
- Total Findings: <n> (<x> P1, <y> P2, <z> P3)
- Overall Status: <PASS | WARNING | BLOCKED>
- Cakupan: <n> berkas · <n> impor · <n> tak terselesaikan · <n> kandidat belum dibuka
- Sapuan aturan: <aturan yang dicari di luar kandidat skrip>
- Profil basi: <isi baris `PROFIL BASI` skrip | tidak ada>

## Temuan

### [P2-1] <judul>

> Status: PLANNED

- **Location**: `<file:baris>`
- **Violation**: <dimensi + penjelasan>
- **Evidence**: <cuplikan atau pasangan impor>
- **Cost**: <perubahan yang menjadi mahal atau berisiko>
- **Recommendation**: <langkah perbaikan terkecil>

## Urutan Perbaikan
1. <ID temuan> — <alasan didahulukan>

## Kandidat yang Gugur
- <kandidat atau kelompoknya> — <alasan gugur>

## Kandidat Belum Dibuka
- <kandidat atau kelompoknya> — <alasan belum dibuka>

## 6 Dimensi
| # | Dimensi | Status |
|---|---|---|
| 1 | Batas Modul | PASS \| P1 \| P2 \| P3 \| TIDAK DAPAT DIUKUR |
| 2 | Struktur & Skala | PASS |
| 3 | Penamaan | PASS |
| 4 | Tanggung Jawab | PASS |
| 5 | Kesederhanaan | PASS |
| 6 | Konsistensi Antar Fitur | PASS |
````

---

## 2. Aturan

1. `Location` adalah satu jangkar yang dibuka reviewer. Temuan lintas berkas memakai berkas yang akan berubah; pasangannya ditulis di `Evidence`.
2. `Cost` wajib. Temuan tanpa biaya yang dapat disebut dibuang.
3. Status dimensi = severity terberat temuannya. Nol temuan: hapus `## Urutan Perbaikan`.
4. `## Kandidat yang Gugur` memuat setiap kandidat skrip yang dibuka tetapi tidak menjadi temuan, supaya audit berikutnya tidak menilainya dari nol. Nol kandidat gugur: tulis `- tidak ada`. Heading di seksi ini tidak memakai bentuk `### [P…]`, yang dibaca validator sebagai temuan.
5. `## Kandidat Belum Dibuka` memuat kandidat skrip yang kodenya **tidak** dibuka (di atas batas 20 berkas, atau dimensinya tidak diminta), beserta alasannya. Kandidat di sini belum dinilai: bukan gugur dan bukan temuan, dan audit berikutnya membukanya lebih dulu. Jumlahnya sama dengan `kandidat belum dibuka` pada baris `Cakupan`. Nol: tulis `- tidak ada`.
6. Dimensi yang tidak diminta (`dimensions`) ditulis `TIDAK DINILAI`, bukan `PASS`.
