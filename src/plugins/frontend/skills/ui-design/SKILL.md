---
name: ui-design
description: Dipanggil frontend:lead ketika sections TASK.md memuat ui, sesudah hop FLOW tercentang bila flow ikut dijadwalkan - merancang layout visual, prioritas P1-P3, dan enam cabang state ke UI.md yang disetujui user di Gate Design, sebelum kontrak teknis atau kode komponen ditulis
user-invocable: false
---

## THE IRON LAW

- `UI.md` lahir `DRAFT` dan dicatat `chain.py draft --row UI` sebelum diajukan — tanpa commit: dokumen taskdir diabaikan git dan dicerminkan ke nataflow; `APPROVED` hanya ditulis `chain.py approve --row UI` sesudah jawaban eksplisit user di `AskUserQuestion`. Dilarang menulis `APPROVED` dengan tangan.
- Draft diajukan ke user hanya sesudah `validate_doc.py --kind ui` `PASS`.
- Tiap layar merancang enam cabang state ber-ID `ST-{n}`; state fetching dikoordinasikan Controller layar, bukan komponen anak.
- Token visual dari `visual.md` profil dan batas platform dari adapter stack; dilarang membuat atau mengubah berkas di `src/`.

## Precondition [REQUIRED]

1. Jalankan `python3 ${CLAUDE_PLUGIN_ROOT}/skills/ui-design/scripts/check_preconditions.py --taskdir <taskdir>`.
2. `PASS` (9/9): lanjut. `FAIL`: hentikan dan remediasi — akar tidak sah atau `sections` tanpa `ui` → kembali ke `frontend:lead`; hop `FLOW` belum tercentang atau berubah sesudah disetujui → `ux-design` atau `chain.py reopen --row FLOW` lewat lead; `UI.md` sudah `APPROVED` → gate ini tuntas, revisi hanya lewat `chain.py reopen --row UI`; profil/adapter → `frontend:profile`; tree kotor → laporkan ke user (dokumen taskdir tidak pernah tampak kotor). `WARN` `UI.md` tertunda (`DRAFT`) → ikuti tindakannya: konten belum tercatat → `chain.py draft --row UI` (Phase 5 butir 3) lebih dulu; lalu tanyakan ke user: putuskan draft itu, revisi, atau tulis ulang.
3. Skrip: `chain.py` = `${CLAUDE_PLUGIN_ROOT}/skills/_common/chain.py`; `validate_doc.py` = `${CLAUDE_PLUGIN_ROOT}/skills/_common/validate_doc.py`.

## Parameter [REQUIRED]

- `taskdir` — string — `[REQUIRED]` — taskdir aktif.
- `feature_name` — string — `[REQUIRED]` — layar/fitur yang dirancang.
- `information_density` — string — default `"comfortable"` — `comfortable` | `compact`; pilihan akhir keputusan user di Phase 3.

## Workflow

### Phase 0 — Hulu & Profil Desain

- Buka `FLOW.md` bila `sections` memuat `flow` (tercentang dan utuh, dijamin skrip) dan `TASK.md`: layar dan cabang yang dirancang memikul `SC-{n}`; `## Out of Scope` adalah plafon.
- Baca `index.json` (`stack`), `stack.md`, dan `visual.md` profil, lalu `## UI & navigation surface` adapter: breakpoint web atau safe area/touch target/keyboard mobile, letak design token, atribut aksesibilitas.
- Telusuri komponen bersama di lokasi `structure.md` profil (Button, Card, Modal, Input, Skeleton). **Kuota sapuan gate**: 2 pencarian (`Glob`/`Grep`; bila tidak ada di sesi: `git ls-files`/`git grep -n`) dan 2 read ber-offset; komponen tersebar lintas paket, relasi (konsumen komponen, pemilik token), atau kuota habis → hidrasi `dispatcher/explorer.md` dan dispatch `code-explorer` (`subagent_type`: `frontend:code-explorer`).

### Phase 1 — Orientasi Design System

Utamakan komponen yang sudah ada (`references/ui-patterns.md`). Web (`react-vite`, `sveltekit`, `svelte-vite`, `nextjs`): responsif, fokus keyboard terlihat. Mobile (`react-native`): safe area pada container root, area sentuh ≥44×44 dp, keyboard avoidance.

### Phase 2 — Klarifikasi Visual

Kerapatan informasi atau estetika yang ambigu → maksimal 3 pertanyaan sekuensial lewat `AskUserQuestion`, masing-masing dengan mockup ASCII konkret sebagai pratinjau opsi.

### Phase 3 — Opsi Tata Letak

Tawarkan 2–3 opsi — Standard Card/List · Compact/Dense Table · Visual-Driven/Hero Metric — beserta trade-off, rekomendasikan satu, dan minta keputusan user lewat `AskUserQuestion`.

### Phase 4 — Prioritas Informasi & Enam Cabang

- **P1** judul, nilai utama, status utama, CTA primer · **P2** tanggal, kategori, referensi, badge sekunder · **P3** helper text, filter minor, tautan ketentuan.
- **Enam cabang wajib per layar**: normal/ready, loading (skeleton berdimensi, anti-CLS), kosong (ikon + CTA kontekstual), error (pesan manusiawi + *Coba Lagi* yang memanggil handler Controller), initial/idle, stale/mutating (indikator mikro, cegah double-submit). Nomori `ST-{n}` berurutan lintas layar, **enam per layar** (`ST-1..6` layar 1, `ST-7..12` layar 2); cabang yang tidak relevan tetap ditulis beserta alasannya.
- Loading, error, dan refetch dikoordinasikan Controller layar; komponen anak menerima props murni.

### Phase 5 — Tulis Draft

1. Tulis `<taskdir>/UI.md` persis bagian 1 `templates/ui-template.md`: `status: DRAFT`, `based_on` dari `git rev-parse --short HEAD`.
2. `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/validate_doc.py --kind ui --taskdir <taskdir>` sampai `PASS`, lalu self-test semantik bagian 2 butir 5–8 template.
3. Catat draft: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/chain.py draft --taskdir <taskdir> --row UI`. Skrip menjalankan ulang `validate_doc.py` dan mencatat kejadian `draft` bersidik konten di `## Riwayat Rantai`; revisi berikutnya dicatat dengan perintah yang sama, dan draft kedua dan seterusnya dihitung revisi. Dilarang men-stage atau meng-commit `UI.md`.

### Phase 6 — Approval User

1. Sajikan **ringkasan gerbang**, bukan isi dokumen: baris `UI.md DRAFT @ <sidik12 keluaran chain.py draft> · <taskdir>/UI.md · <n> layar · <n> ST`, lalu 3–4 kalimat — opsi tata letak terpilih, isi P1 layar utama, cabang state yang menyimpang dari default (mis. kosong atau error khusus), dan asumsi default yang dipakai. Mockup, hierarki P1–P3, enam cabang per layar, dan pemetaan data tetap di berkas; dilarang menyalinnya ke chat. User meminta rincian → sajikan seksi atau layar yang diminta saja, lalu ajukan ulang pertanyaan butir 2.
2. `AskUserQuestion`: *Setujui desain* · *Revisi (sebut poinnya)* · *Hentikan*.
3. **Setuju** → `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/chain.py approve --taskdir <taskdir> --row UI --answer "<jawaban user apa adanya>"`. Approve PASS → jalankan prosedur `lead/references/nataflow-sync.md` (`--taskdir <taskdir>`); segmennya masuk baris penutup, dan `nataflow GAGAL` tidak membatalkan approval. Ada opsi tata letak yang ditolak atau asumsi yang dipilih user → catat: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/_common/journey.py add --taskdir <taskdir> --hop UI --teks "<≤2 kalimat, ≤280 karakter: keputusan dan alasannya>"` (`lead/references/lane-routing-matrix.md` bagian 4a).
4. **Revisi** → `chain.py revisions --taskdir <taskdir> --row UI` (plafon 2; `draft` ulang dan amandemen akar tidak me-reset hitungan). Di bawah plafon → perbarui, `chain.py draft --row UI` (revisi ketiga ditolak skrip), ajukan ulang. Plafon habis → hentikan, sajikan poin penolakan berurutan, serahkan ke `frontend:lead` Phase 8 (plafon habis: taskdir baru atau hentikan).

## Guardrails

- **REKAM `based_on`**: frontmatter memuat `based_on: <sha 7 digit> (<tanggal>)` saat berkas ditulis.
- **SIX STATES MANDATORY**: validator menolak layar (blok enam `ST-{n}`) yang tidak memuat keenam cabang tepat sekali; cabang yang tidak dirancang lolos ke produksi tanpa penanganan.
- **STATE SCOPE SENTRAL**: dilarang merancang query atau mutasi terisolasi di komponen anak.
- **TOKEN DARI PROFIL**: warna, spacing, radius, tipografi dari `visual.md`; literal tanpa token dicatat sebagai keputusan eksplisit.
- **PLATFORM FROM ADAPTER**: aturan mobile untuk repo web, atau sebaliknya, adalah cacat.
- **NO CODE IN DESIGN**: dilarang membuat, mengubah, atau menghapus berkas di `src/`.
- **PENELUSURAN LEWAT DISPATCH**: sapuan di atas kuota milik `code-explorer`.
- **RATIONALIZATION PREVENTION**:
  - "Empty dan error state nanti saja saat implementasi" — tanpa `ST-{n}`, `contract` tidak punya kriteria untuk dipikul dan brief tidak mengerjakannya.
  - "User sudah bilang oke di chat, saya set APPROVED" — approval hanya lewat `chain.py approve`.
  - "Skeleton cukup spinner" — spinner menggeser layout saat konten tiba.
  - "Warna ini lebih bagus dari token repo" — preferensi pribadi bukan konvensi repo.
  - "Satu grep lagi untuk memastikan komponennya" — kuota mekanis.

## Output [REQUIRED]

Desain disetujui — tutup satu baris: `UI — APPROVED @ <sha konten> · <n> layar · <n> ST · akar SC <daftar> · nataflow <segmen> — lanjut ke frontend:contract di main loop.` Selain itu sajikan blok berikut dan hapus baris bernilai `—`:

```markdown
### UI — <MENUNGGU KEPUTUSAN | TERTAHAN>
- **Draft**: UI.md @ <sidik12 | belum tercatat> · validator <PASS | FAIL>
- **Plafon revisi**: <n>/2
- **Rute**: <menunggu jawaban user | frontend:lead Phase 8>
```

## Failure path

1. **User menolak seluruh opsi**: minta preferensi spesifik, ulangi Phase 3.
2. **Token visual absen dari profil**: tanyakan ke user nilai yang dipakai dan catat sebagai keputusan eksplisit; sarankan `frontend:profile` REFRESH.
3. **`chain.py draft` gagal** (validator `FAIL`, konten sama dengan draft tercatat, plafon revisi): perbaiki penyebab dan ulangi sebelum approval diajukan; dilarang mengajukan draft yang belum tercatat.
4. **Kebutuhan data layar tidak ada di FLOW**: tanyakan ke user; tambahannya kemungkinan menuntut `chain.py reopen --row FLOW` lewat lead.
5. **Adapter tidak ditemukan**: hentikan; batasan platform tidak boleh ditebak.

## STYLE

- Imperatif aktif; mockup ASCII rapi; hierarki P1–P3 eksplisit.
- Istilah desain dan aksesibilitas baku; nilai token disebut dengan nama tokennya.
