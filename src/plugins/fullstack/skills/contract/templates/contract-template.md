---
kind: fullstack-contract
slug: {{slug}}
created: {{created}}
status: DRAFT
ticket_source: {{ticket}}
be: {{be}}
fe: {{fe}}
review: -
review_rounds: 0
approved_seal: -
approved_seal_norm: -
approved_at: -
approvals: 0
reopened: 0
---

# {{title}}

## Ringkasan

<isi: 2–4 kalimat: kemampuan yang dibuka kontrak ini bagi pengguna, dan pembagian kerja BE/FE.>

## Kondisi Sekarang

<isi: fakta kode sekarang di kedua repo, tiap butir berbukti `<repo>/<path>:<baris>` dari balikan explorer.>

## Cakupan AC

{{ac}}

## Endpoint

<!-- Satu subjudul per endpoint: ### METODE /path. Sifat baru/berubah wajib bertabel field; tetap wajib berbukti handler BE. -->

### <isi: METODE /path>

- **Sifat**: <isi: baru | berubah | tetap>
- **Status**: <isi: 200 OK; 400 validasi; 404 tidak ditemukan>

| Field | Tipe | Wajib | Catatan |
|---|---|---|---|
| <isi: nama> | <isi: tipe> | <isi: wajib atau opsional> | <isi: arti, contoh, batas> |

## Galat

<isi: bentuk envelope galat dan kode/pesan yang ditangani FE.>

## Aturan

<isi: transisi status, permission, dan validasi lintas-field yang disepakati; tulis `tidak ada` bila memang tidak ada.>
