# Layer Patterns & Architecture Rules Reference

Panduan arsitektur layer frontend 5-tier (Presentation, Controller, View-Model, API layer, Service/DTO), tanggung jawab dan ekspor tiap layer, spesifikasi platform, katalog anti-pattern, standar skala dan batas modul (bagian 4), serta penamaan (bagian 5) untuk skill `frontend:contract` dan `frontend:arch-review`. Penamaan berkas, letak direktori, dan potongan kode idiomatik per stack **tidak** ditulis di sini — rumahnya `## Layer taxonomy` pada adapter `skills/profile/stacks/<stack-id>.md` (relatif root plugin).

---

## 1. Core Layer Responsibilities

```
[ Presentation ]
      │ (hanya memanggil Controller)
[ Controller ] (React: use*Page / use*Screen · Svelte: create*Controller di .svelte.ts)
      │ (menggabungkan view-model, mutasi, navigasi, form)
      ├───► [ View-Model ] (transformasi DTO -> UI Props murni; React: use*ViewModel · Svelte: to*UI())
      └───► [ API layer ] (React: useQuery/useMutation · Svelte: createQuery/createMutation atau load)
                 │ (transport HTTP murni lewat client bersama)
            [ HTTP Service & DTO ]
```

| Layer | Ekspor utama | Boleh mengimpor | Dilarang mengimpor |
|---|---|---|---|
| **DTO** | `interface *RequestDTO`, `*ResponseDTO`, `ApiErrorResponseDTO` | — | apa pun dari layer lain |
| **Service** | objek `<entitas>Service` dengan fungsi async bertipe DTO | DTO, client HTTP bersama | query library, store, komponen |
| **API layer** | query/mutation + `<ENTITAS>_KEYS` factory | Service, DTO | router, toast, store UI |
| **View-Model** | `interface *UI` + fungsi/unit transformasi murni | DTO, util format | Service, query, router |
| **Controller** | satu unit orkestrasi per layar: state, handler, side-effect | API layer, View-Model, router, form, store | DTO ke luar (hanya lewat `*UI`) |
| **Presentation** | komponen | Controller, komponen bersama, tipe `*UI` | DTO, Service, query library |

### Kontrak per layer (netral stack)

- **DTO** memuat nama field persis seperti backend (snake_case bila backend snake_case); tidak ada transformasi.
- **Service** menerima parameter primitif/DTO dan mengembalikan `Promise<DTO>`; tidak menyimpan state; memakai client bersama repo (`layer-adoption.md` profil).
- **API layer** memegang query key factory, `staleTime`/`gcTime`, dan invalidasi di `onSettled`; **nol** side-effect UI. Di SvelteKit dengan `load` bawaan, layer ini adalah `+page.ts`/`+page.server.ts` dan invalidasinya `invalidate('app:<key>')`. Di Next.js dengan Server Action, layer ini adalah `<aksi>.action.ts` (`'use server'`) dan invalidasinya `revalidatePath`/`revalidateTag`.
- **View-Model** adalah fungsi murni dari DTO ke `*UI` — teruji tanpa render, tanpa akses jaringan. Format uang, tanggal, badge, dan label hidup di sini.
- **Controller** mengikat query + View-Model + state lokal (modal, filter, form) dan mengeksekusi navigasi/toast **di handler**, bukan di API layer.
- **Presentation** menerima `*UI` dan handler; tidak memicu fetch mandiri; merender 6 cabang state dari flag Controller.

Contoh kode per layer untuk stack repo dibaca dari `## Layer taxonomy` adapter (React: hook; Svelte: rune/store) — dilarang menyalin idiom stack lain ke `CONTRACT.md`.

---

## 2. Platform Specifics

Dibaca dari `## Layer taxonomy` dan `## UI & navigation surface` adapter; ringkasan batas yang wajib disebut di `# Architecture` bila relevan:

### Web SPA (`react-vite`, `svelte-vite`):
- **Env boundary**: hanya `import.meta.env.VITE_*` yang ada di bundle.
- **URL Query Sync**: state filter/page disinkronkan ke search params dengan `replace` untuk search/sort.
- **Error boundary**: error boundary di tingkat rute; `+error`/`ErrorBoundary` sesuai router.

### SvelteKit (`sveltekit`):
- **Server vs Client Boundary**: `+page.server.ts` / `$lib/server/**` memuat data awal dan rahasia; `.svelte` dan `+page.ts` universal. Kontrak wajib menyebut di sisi mana Service dipanggil.
- **`load` sebagai API layer**: bila repo memakai `load` alih-alih TanStack, `# Architecture` menyebut key `invalidate('app:<key>')` per entitas.
- **Global Error Boundary**: `+error.svelte` pada segmen rute yang memuat `load` berpotensi gagal.

### Next.js App Router (`nextjs`):
- **Server vs Client Component**: `page.tsx`/`layout.tsx` adalah Server Component bawaan; Controller dan Presentation interaktif ber-`'use client'`. Kontrak wajib menyebut di sisi mana Service dipanggil dan modul mana `server-only`.
- **Server Action sebagai API layer**: bila mutasi lewat Server Action, `# Architecture` menyebut path/tag `revalidatePath`/`revalidateTag` per entitas serta validasi skema dan cek sesi di dalam action.
- **Props lintas batas**: data dari Server ke Client Component berbentuk `*UI` serializable; env client hanya `NEXT_PUBLIC_*`.
- **Error & loading boundary**: `error.tsx` dan `loading.tsx` pada segmen rute yang mengambil data di server.

### React Native & Mobile (`react-native`):
- **App Lifecycle & Focus**: refetch saat layar aktif kembali lewat `useFocusEffect`.
- **Hardware Back Handling**: intersep hardware back Android di Controller bila terdapat modal terbuka.
- **Offline Query Cache**: persistence query dengan MMKV storage untuk retensi data offline.

---

## 3. Architectural Anti-Patterns & Hard Violations

| Pelanggaran (Anti-Pattern) | Risiko & Biaya Perubahan | Solusi Arsitektural yang Benar |
|---|---|---|
| **DTO Leaking to Presentation** | Perubahan skema backend merusak puluhan komponen | Petakan melalui View-Model dengan interface `*UI` |
| **Side Effects in API layer** | API layer tidak dapat dipakai ulang di dialog/layar lain | Pindahkan navigasi/toast ke handler Controller |
| **God Store** | Store global mengelola state form milik 1 halaman | Batasi store global untuk auth/sesi; state lokal tetap di Controller |
| **Raw String Query Keys** | Tabrakan cache dan kegagalan invalidasi data | Gunakan query key factory array terpusat |
| **Component Self-Fetching** | Anak komponen memicu cascade network waterfall | Angkat query ke Controller layar |
| **Cross-Stack Idiom** | Berkas bernama pola stack lain tidak dikenali router/compiler repo | Ikuti `## Layer taxonomy` adapter `stack` profil |

---

## 4. Skala & Batas Modul

Skala repo menentukan **batas antar modul**; kompleksitas layar menentukan **jumlah lapisan di dalam fitur**. Keduanya diputuskan terpisah. Bagian ini mengisi yang belum diputuskan repo: `structure.md`, `layer-adoption.md`, dan `invariants.md` profil selalu menang.

Arah impor di semua skala: `rute → (pages) → features → shared`. `shared/` tidak mengimpor lapisan di atasnya dan tidak memuat pengetahuan domain.

| Skala | Petunjuk | Batas modul | Lapisan per fitur |
|---|---|---|---|
| `small` | 1–3 fitur, satu atau dua developer | folder fitur; subfolder per lapisan atau berkas datar bersuffix peran sama-sama sah | 4 (tanpa Controller), 5 untuk layar kompleks |
| `medium` | ±4–15 fitur, ada layar yang menggabungkan fitur | + lapisan penggabung `pages/`, fitur tidak saling impor, batas dijaga lint | 4 atau 5 menurut layar |
| `large` | lebih dari satu aplikasi atau tim berbagi kode | + paket per domain (`packages/domain-<nama>`) dengan API publik `index.ts`; aplikasi memuat rute dan `pages/` | sama dengan `medium` |

**Impor antar fitur.** Kode baru tidak mengimpor kode `runtime` fitur lain. Yang boleh: tipe, query key untuk invalidasi, dan fondasi sesi/izin. Layar yang menggabungkan beberapa fitur dirangkai di lapisan penggabung; util dan pembuat URL yang dipakai lintas fitur tinggal di `shared/`. Repo yang sudah saling impor tidak dirombak sebagai efek samping satu fitur: ikuti polanya, catat di *Decisions Not Taken*, dan ajukan perapiannya sebagai kerja terpisah.

**Keseragaman antar fitur.** Lapisan yang berperan sama di fitur berbeda (controller daftar, query, view-model) berperilaku sama: fitur baru meniru fitur acuan yang dicatat `structure.md`, termasuk penanganan galat, keadaan kosong, dan halaman di luar rentang. Menyimpang dari acuan adalah keputusan beralasan domain yang dicatat di *Decisions Not Taken*, bukan kebetulan penulisan.

**Letak lapisan penggabung.** `src/pages/` (SPA Vite), `src/lib/pages/` (SvelteKit), `src/screens/` (React Native). Di Next.js **dilarang** `src/pages/` atau `pages/`: nama itu dibaca sebagai Pages Router; pakai `src/views/`. Folder ini berbeda dari `features/<feat>/pages/`, yang berisi layar milik satu fitur.

**Kapan Controller dibutuhkan** — salah satu cukup: state yang saling memengaruhi (filter, pagination, modal), lebih dari satu query atau mutasi, atau logika yang perlu diuji tanpa render. Tanpa itu, komponen halaman (bukan komponen anak dan bukan berkas rute) boleh memanggil API layer dan View-Model langsung. View-Model dan API layer tidak pernah dihilangkan. Repo yang profilnya mewajibkan Controller di semua layar tetap mengikutinya.

---

## 5. Penamaan

Nama yang ditulis di kode berbahasa Inggris: berkas, folder, variabel, fungsi, parameter, tipe, komponen, konstanta, dan query key. Segmen URL juga berbahasa Inggris, kecuali rute yang sudah ada atau `FLOW.md` yang disetujui menyatakan lain.

**Tidak berlaku** untuk teks UI, `aria-label`, pesan galat, judul test, komentar, dan slug commit; field DTO, yang harus sama persis dengan backend (`nama_pelanggan` tetap di DTO, View-Model memetakannya ke `customerName`); serta istilah lokal tanpa padanan pas (`npwp`, `nik`, `kelurahan`).

- **Satu konsep, satu nama.** Pakai kata yang sudah dipakai repo untuk konsep itu; `order` dan `pesanan` di repo yang sama membuat pencarian kode tidak lengkap.
- **Repo yang sudah berbahasa Indonesia**: profil yang menetapkannya menang. Tanpa ketetapan profil, simbol baru berbahasa Inggris dan simbol lama tidak diganti nama sebagai efek samping.
- Suffix peran dan gaya huruf berkas mengikuti `## Layer taxonomy` adapter.
