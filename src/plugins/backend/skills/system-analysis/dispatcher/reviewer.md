# Template Prompt Reviewer Dokumen PRD

Gunakan template ini saat mendispatch subagent reviewer dokumen PRD (`prd-reviewer`).

**Cara dispatch (32 T1).** Blok template di bawah tidak dibaca main loop. Isi slot `### Slot Hidrasi` lewat `render_prompt.py --template <berkas ini> --slot nama=nilai … --out <laci>/prompt/<nama>.md` (perintah lengkap — `python3`, path absolut skrip dan template — tertulis di SKILL.md pendispatch; daftar slot cukup `render_prompt.py --template <berkas ini> --list-slots`, B10) (`<laci>` = `{taskdir}/.explore`, atau `backenddev/docs/.explore` untuk dispatch gerbang), lalu kirim kalimat rujukan berkas yang dicetak skrip sebagai prompt subagent — bukan isi blok. Slot wajib kosong → skrip menolak (`FAIL`) sebelum prompt ditulis; slot opsional kosong → barisnya dihapus skrip. Berkas ini dibaca per seksi: `### Slot Hidrasi` sebelum render, aturan pendispatch, dan `### Penanganan Balikan` saat balikan datang.

**Tujuan:** Memverifikasi dokumen PRD lengkap, konsisten, deterministik, menutup 4 pilar kontrak dan 16 dimensi impact map, serta siap untuk dekomposisi brief (`plan`).

**Dispatch setelah:** Dokumen PRD selesai ditulis ke `backenddev/docs/<taskdir>/PRD.md`.

```markdown
Review dokumen PRD berikut: `{taskdir}/PRD.md`

Konteks tugas:
- Taskdir: `{taskdir}`
- Target: `{taskdir}/PRD.md`
- Chain: `{chain}` — dokumen hulu di luar chain ini memang tidak ada dan ketiadaannya sah
- Sumber tersepakati: frontmatter `ticket_source:` `{taskdir}/TASK.md` — kartu tiket dan, bila ada di ticketdir yang sama, `CONTRACT.md` (baca bila terisi; fokus #8)
- TASK acuan: `{taskdir}/TASK.md` (baca jika tersedia)
- Ronde: `{ronde}` dari maks 2
- Previous report: `{previous_report}` (baca jika ronde > 1)

Ronde > 1 — `{previous_report}` adalah daftar temuan yang wajib dipastikan tertutup, **bukan** batas lingkup pemeriksaan. Baca ulang `{taskdir}/PRD.md` dari disk (isinya sudah berubah sejak ronde lalu), lalu jalankan kembali **seluruh** butir `## Fokus Pemeriksaan` atas versi baru itu. Kalimat yang lahir dari perbaikan belum pernah dinilai siapa pun: baris tabel `Error` baru bisa belum bertagih AC, entri `## Open questions` baru bisa melampaui plafon tiga entri, baris kontrak yang diperbaiki bisa bergeser dari sumber tersepakatinya, pendarat `## Task breakdown` baru bisa membocorkan path `src/` atau menyentuh `## Out of scope`, dan AC yang dihapus bisa membolongi penyandingan `SC-{n}`/`TAC-{n}`. Temuan baru atas butir yang ronde sebelumnya loloskan adalah `Issues Found` yang sah — yang berubah dokumennya, bukan penilaiannya.
```

### Slot Hidrasi

| Slot | Sumber Pengisian | Batasan |
| --- | --- | --- |
| `{taskdir}` | Parameter `taskdir` skill pemanggil | Path taskdir aktif |
| `{chain}` | Parameter `chain` skill pemanggil, yang diteruskan `backend:analyst` dari `TASK.md` | **Wajib terisi.** Kosong → batalkan dispatch dan minta nilainya ke `backend:analyst`. Dilarang menyimpulkannya dari artefak yang ada di disk: kesimpulan itu membuat rantai putus terbaca sebagai chain pendek yang sah |
| `{ronde}` | Nomor ronde self-review skill pemanggil | `1` pada dispatch pertama, `2` pada dispatch ulang. Ronde 3 dilarang berangkat |
| `{previous_report}` | Laporan reviewer ronde sebelumnya | Diisi hanya pada ronde > 1; ronde 2 tanpa slot ini dilarang berangkat |

**Reviewer mengembalikan:** Laporan `## PRD Review` dengan status `Approved` atau `Issues Found`. Balikan itu ditulis pemanggil **apa adanya** ke `{taskdir}/.explore/review/prd.md` (menimpa ronde sebelumnya) dan dirujuk laporan penutupnya lewat path itu, bukan dicetak di chat; memparafrase atau menyaringnya menghapus predikat masuk gerbang hilir. `{previous_report}` ronde 2 diisi dari berkas itu sebelum balikan ronde 2 menimpanya.
