# Template Prompt Reviewer — `contract-reviewer` untuk `fullstack:contract`

Pakai template ini saat `fullstack:contract` mendispatch `fullstack:contract-reviewer`.

**Tujuan:** vonis `PASS`/`BLOCKED` atas satu sidik isi `CONTRACT.md`, supaya `contract.py approve` hanya menyegel isi
yang benar-benar dinilai.

**Dispatch setelah:** `contract.py check --kontrak <dir>` `PASS`. Sidik diambil dari keluaran check yang sama, tanpa
suntingan di antaranya.

````markdown
Nilai kontrak BE+FE fullstack.

- Root: `{root}`
- Kontrak: `{kontrak}`
- BE: `{be}`
- FE: `{fe}`
- Tiket sumber: `{ticket_source}`
- Sidik: `{sidik}`
- Ronde: {round}
- Vonis sebelumnya: {previous_verdict}
- Balikan: blok `## Contract Review` sesuai definisi agent-mu, tanpa teks lain.
````

### Slot Hidrasi

| Slot | Sumber Pengisian | Keterangan |
| --- | --- | --- |
| `{root}` | Path absolut root multi-repo | **[REQUIRED]** |
| `{kontrak}` | Kunci `kontrak` keluaran `contract.py check --json` | **[REQUIRED]** Relatif root |
| `{be}`, `{fe}` | Frontmatter `be`/`fe` kontrak | **[REQUIRED]** |
| `{ticket_source}` | Frontmatter `ticket_source` kontrak | **[REQUIRED]** |
| `{sidik}` | Kunci `sidik` keluaran `contract.py check --json` | **[REQUIRED]** 16 heksadesimal, disalin persis |
| `{round}` | `1`, atau `2` sesudah perbaikan atas vonis `BLOCKED` | **[REQUIRED]** |
| `{previous_verdict}` | Blok `## Contract Review` ronde 1 apa adanya | **[OPTIONAL]** `-` pada ronde 1 |

### Penanganan Balikan

| Balikan | Penanganan |
| --- | --- |
| `- Verdict: PASS` dengan `- Sidik:` sama | `contract.py review --kontrak <dir> --verdict PASS --sidik <sidik>`, lalu ajukan approval |
| `- Verdict: BLOCKED` | `contract.py review … --verdict BLOCKED`, perbaiki tiap BLOCKER, `check` ulang, dispatch ronde 2 dengan sidik baru |
| Sidik berbeda, blok hilang, atau error | Dispatch ulang sekali dengan prompt yang sama; gagal lagi → Failure path skill |
