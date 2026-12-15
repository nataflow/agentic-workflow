# Stack adapter — `nextjs`

Next.js App Router (Next 14–16, React Server Components). Ditulis mengikuti `_CONTRACT.md`; tujuh seksi, urutan tetap.

## Detection

Manifest: `package.json` di root atau satu tingkat workspace (`apps/*`, `packages/*`).

- **Penanda wajib**: `next` di `dependencies` atau `devDependencies`. `next` menang atas penanda lain di manifest yang sama (`react`, `vite`, `react-native`).
- **App Router**: direktori `app/` atau `src/app/` berisi `layout.tsx`. Repo yang hanya punya `pages/` (Pages Router) tetap terdeteksi `nextjs`, tetapi resep adapter ini tidak berlaku untuknya; `frontend:profile` mencatatnya di `drift.md` dan laporan Phase 0.
- **Pembuktian**: `grep -E '"next"\s*:' package.json && ls -d app src/app 2>/dev/null && ls next.config.*`.
- **Entry point**: `app/layout.tsx` (root layout) dan `app/page.tsx`; `middleware.ts` (Next ≤15) atau `proxy.ts` (Next 16) di root/`src/`.
- **Versi runtime**: `engines.node`, `.nvmrc`; Next dari `dependencies.next`, React dari `dependencies.react`.
- **Package manager aktif**: lockfile — `pnpm-lock.yaml`, `yarn.lock`, `package-lock.json`, `bun.lockb`.

Dependensi penanda per kelompok:

| Kelompok | Paket |
|---|---|
| Router | bawaan (`app/**`, `next/navigation`), `next-intl` untuk segmen locale |
| Query / cache | `@tanstack/react-query`, `swr`, `fetch` Server Component + `revalidatePath`/`revalidateTag` |
| State global | `zustand`, `jotai`, `@reduxjs/toolkit`, Context di provider `'use client'` |
| Styling | `tailwindcss`, CSS Modules, `next/font` |
| UI primitives | `@radix-ui/*`, `shadcn` (`components/ui/`), `@mui/material` |
| Form & validasi | `react-hook-form`, `zod`, Server Actions + `useActionState` |
| Auth | `next-auth`/`@auth/nextjs`, `@clerk/nextjs`, cookie lewat `cookies()` |
| Test runner | `vitest`, `jest`, `@testing-library/react`, `@playwright/test`, `msw` |
| Config | `next.config.{ts,mjs,js}`, `tsconfig.json` (`paths`, plugin `next`), `next-env.d.ts`, `eslint.config.*` |

Batas framework: Server Component (bawaan) vs Client Component (`'use client'`), Server Action (`'use server'`), env `NEXT_PUBLIC_*` (terekspos ke browser) vs env server.

## Commands

| Perintah | Nilai |
|---|---|
| typecheck | `<pm> run typecheck` bila ada, atau `npx tsc --noEmit` |
| lint | `<pm> run lint`, atau `npx eslint .` (`next lint` dihapus di Next 16) |
| test | `<pm> test` (`vitest run` / `jest`); `tidak berlaku` bila repo tanpa test runner |
| test-single | `npx vitest run <berkas> -t "<nama>"` / `npx jest <pola>` |
| build | `<pm> run build` (`next build`) |
| typecheck-per-brief | `ya` — `tsc --noEmit` di app Next terukur 2–3 dtk; galat import unit hulu terlihat sebelum unit hilir mendarat |

`<pm>` diambil dari lockfile. Skrip di `package.json` menang atas perintah generik di atas.

**Cakupan yang TIDAK diperiksa**:

- `typecheck`: tidak memeriksa batas `'use client'`/`server-only`, serialisasi props Server → Client, maupun tipe rute bila `next-env.d.ts`/`.next/types` belum dibangkitkan (`next typegen` di Next 15.5+).
- `lint`: aturan `@next/next/*` hanya aktif bila `eslint-config-next` terpasang; tidak memeriksa tipe.
- `test`: Vitest/Jest tidak merender Server Component async dan tidak menjalankan Server Action; test hijau bukan bukti halaman server benar.
- `build`: Next 15 menjalankan typecheck dan lint; Next 16 menjalankan typecheck tanpa lint. `next/font/google` dan fetch data statis butuh jaringan saat build.

## Layer taxonomy

| Layer | Penamaan | Letak lazim | Ekspor utama |
|---|---|---|---|
| DTO | `<entitas>.dto.ts` | `src/features/<feat>/dto/` | `interface *RequestDTO`, `*ResponseDTO` |
| Service | `<entitas>.service.ts` | `src/features/<feat>/services/` | objek `<entitas>Service`; versi server-only di `<entitas>.server.ts` (`import 'server-only'`) |
| API layer | `use<Entitas>Query.ts`, `use<Aksi>Mutation.ts` **atau** `<aksi>.action.ts` (`'use server'`) | `src/features/<feat>/hooks/api/`, `src/features/<feat>/actions/` | hook TanStack Query + `<ENTITAS>_KEYS`, atau Server Action + `revalidatePath`/`revalidateTag` |
| View-Model | `use<Entitas>ViewModel.ts` atau `to<Entitas>UI()` murni (dipakai Server Component) | `src/features/<feat>/view-model/` | hook/fungsi + `interface *UI` |
| Controller | `use<Layar>Page.ts` (`'use client'`) | `src/features/<feat>/hooks/` | hook `use*Page` |
| Presentation | rute tipis `app/**/page.tsx`; `<Layar>Page.tsx`, `<Bagian>.tsx` | `src/app/**`, `src/features/<feat>/components/` | Server Component, atau Client Component ber-`'use client'` |
| Test | `*.test.ts(x)` | bersebelahan atau `__tests__/` | — |

Potongan per layer:

```typescript
// Presentation — app/orders/[id]/page.tsx (Server Component tipis)
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;                       // Next 15+: params adalah Promise
  return <OrderDetailPage id={id} />;
}

// Controller — features/orders/hooks/useOrderDetailPage.ts
'use client';
export const useOrderDetailPage = (id: string) => {
  const { data, isLoading, isError, refetch } = useOrderQuery(id);
  const order = useOrderViewModel(data);
  const router = useRouter();                        // dari 'next/navigation'
  const handleBack = useCallback(() => router.push('/orders'), [router]);
  return { order, isLoading, isError, refetch, handleBack };
};

// API layer — features/orders/actions/cancel-order.action.ts
'use server';
export async function cancelOrder(id: string): Promise<{ ok: boolean; message?: string }> {
  const res = await orderServerService.cancel(id);
  if (!res.ok) return { ok: false, message: res.message };
  revalidatePath('/orders');
  return { ok: true };
}
```

Jebakan stack saat menulis kode di layer ini:

1. **Hook React, `window`, dan handler `onClick` hanya di berkas ber-`'use client'`.** Server Component yang memakainya gagal build; `'use client'` di root layout menjadikan seluruh pohon client.
2. **Props Server → Client wajib serializable.** Fungsi, instance kelas, dan `Date` tidak melintas batas; kirim data `*UI` biasa.
3. **Modul berkredensial wajib `import 'server-only'`.** Tanpa itu import dari Client Component diam-diam membundel kode server; hanya `NEXT_PUBLIC_*` yang boleh dibaca di client.
4. **`params`, `searchParams`, `cookies()`, `headers()` adalah Promise di Next 15+.** Akses sinkron memberi peringatan lalu galat.
5. **`redirect()`/`notFound()` melempar error kendali.** Membungkusnya di `try/catch` menelan navigasi; panggil di luar blok `try`.
6. **Server Action wajib memvalidasi input dan izin sendiri.** Action adalah endpoint POST publik; tipe TypeScript tidak berlaku di runtime.
7. **Mutasi wajib diikuti invalidasi**: TanStack → `invalidateQueries`; Server Action → `revalidatePath`/`revalidateTag`. Tanpa itu cache RSC menyajikan data basi.
8. **Side-effect UI (`router.push`, toast) dilarang di Server Action dan hook API.** Action mengembalikan hasil; Controller yang menavigasi.

Hygiene penutup unit (`agents/code-implementor.md` Fase 1): nol `any`, tipe balikan hook dan action eksplisit, nol `console.log`, import lewat alias `tsconfig`, `'use client'` hanya di daun yang butuh interaksi, nol import server-only di Client Component, komponen mengonsumsi `*UI` alih-alih DTO. `package.json`, lockfile, `next.config.*`, `tsconfig*.json`, dan `next-env.d.ts` tidak boleh dimutasi oleh brief implementasi.

## Navigation recipes

| Target | Resep lokalisasi |
|---|---|
| Route / Presentation | `Glob` `{src/,}app/**/{page,layout,loading,error,not-found}.tsx` |
| Controller | `Grep -n "export (const\|function) use\w+(Page\|Controller)\b"` |
| View-Model | `Grep -n "export (const\|function) (use\w+ViewModel\|to\w+UI)\b"` |
| API layer | `Grep -n "useQuery\(\|useMutation\(\|queryOptions\(\|^['\"]use server['\"]"` |
| Cache & mutasi | `Grep -n "revalidatePath\|revalidateTag\|invalidateQueries\|next: \{ revalidate"` |
| Service transport | `Grep -n "axios\.create\|apiClient\.\|fetch\(\`\${"` |
| DTO | `Grep -n "export (interface\|type) \w+(DTO\|Response\|Request)\b"` |
| Kebocoran DTO ke presentasi | `Grep -n "from ['\"].*dto" src/app/ src/features/**/components/` |
| Batas client | `Grep -ln "^['\"]use client['\"]"`; cek pemakai `useState\|useEffect` tanpa direktif |
| Kebocoran server ke client | `Grep -n "process\.env\.[A-Z]" ` di berkas ber-`'use client'`, kecuali `NEXT_PUBLIC_` |
| State global | `Grep -n "create<\|atom\(\|createContext<"` |
| Form & skema | `Grep -n "useForm<\|useActionState\(\|= z\.object\(\{"` |
| Middleware / proxy | `Glob` `{src/,}{middleware,proxy}.{ts,js}` |

Offset baca di sekitar baris temuan `L`: `max(1, L-15)` sampai `L+35`.

## Review checklist

#### `layer-boundaries`

- **Client Component mengimpor `*.server.ts` atau modul tanpa `server-only` yang membaca env rahasia.** P1. Kredensial masuk bundle browser. Grep: berkas ber-`'use client'` yang mengimpor `.server`.
- **`fetch`/`axios` langsung di `page.tsx` tanpa Service.** P2. Transport tersebar, header dan error mapping tidak seragam.

#### `data-flow`

- **Props Server → Client membawa DTO mentah atau fungsi.** P2. DTO bocor ke presentasi; fungsi gagal serialisasi saat runtime.

#### `api-layer`

- **Server Action tanpa validasi skema dan cek sesi.** P1. Endpoint publik menerima payload apa pun. Grep: `Grep -n "'use server'"`, cek ada `parse(`/`safeParse(` dan cek auth.
- **Mutasi Server Action tanpa `revalidatePath`/`revalidateTag`.** P2. Halaman server tetap menampilkan data lama.
- **`redirect(`/`notFound(` di dalam `try {`.** P2. Navigasi tertelan `catch`.

#### `state-scope`

- **`'use client'` di `layout.tsx` atau `page.tsx` tingkat atas tanpa alasan.** P2. Seluruh subpohon kehilangan render server dan membengkakkan bundle.
- **`QueryClient` dibuat di level modul berkas provider.** P1. Cache bocor antar-request di server. Grep: `Grep -n "^const \w+ = new QueryClient"`.

#### `ui-states`

- **Segmen rute dengan fetch server tanpa `loading.tsx`/`<Suspense>` dan `error.tsx`.** P2. Navigasi membeku tanpa umpan balik; galat jatuh ke boundary root.

#### `platform`

- **Akses sinkron `params.id`/`cookies().get` di Next 15+.** P2. Grep: `Grep -n "params\.\w\+\|cookies()\.\|headers()\."`.
- **`window`/`localStorage` di badan Client Component di luar `useEffect`.** P1. `ReferenceError` saat prerender server.
- **Nilai bergantung waktu/lokal (`new Date()`, `Math.random()`) di render awal.** P2. Hydration mismatch.

#### `performance`

- **`<img>` alih-alih `next/image` untuk gambar konten.** P3. Tanpa ukuran → layout shift; lint `@next/next/no-img-element`.
- **`fetch` server tanpa opsi cache yang dinyatakan pada data yang sering berubah.** P2. Next 14 meng-cache bawaan, Next 15+ tidak — perilaku berganti saat upgrade.

## UI & navigation surface

- **Routing**: file-system di `app/**` — `page.tsx` per rute, segmen dinamis `[id]`, catch-all `[...slug]`, grup `(app)` tanpa efek URL, parallel `@slot` dan intercepting `(.)` untuk modal. Rute ditulis ke `FLOW.md` persis seperti path direktorinya.
- **Deep-link**: URL adalah deep-link; state yang bertahan refresh di query string (`?q=`, `?page=`), dibaca `searchParams` di server atau `useSearchParams()` di client (wajib di bawah `<Suspense>`).
- **Sinkronisasi state URL**: `router.replace(\`?${params}\`, { scroll: false })` untuk search/sort, `router.push` untuk filter/page; `Link` untuk navigasi deklaratif.
- **Kembali & batal**: tombol back browser; App Router tidak punya blocker navigasi resmi — dirty guard memakai `beforeunload` plus konfirmasi di handler navigasi Controller. Modal intercepting route ditutup dengan `router.back()`.
- **SSR first paint**: markup server tampil sebelum hidrasi; tombol aksi baru interaktif sesudah client aktif. `loading.tsx` menjadi skeleton segmen.
- **Platform**: breakpoint mobile <640px, tablet 768–1023px, desktop ≥1024px; fokus keyboard terlihat; metadata halaman lewat `export const metadata`/`generateMetadata`.
- **Design token**: `tailwind.config.*` atau `@theme` di `globals.css` (Tailwind v4); font lewat `next/font`.
- **Aksesibilitas**: `aria-label` pada tombol ikon, `aria-live="polite"` untuk hasil Server Action, `alt` wajib di `next/image`.

## Failure signatures

| Kategori error | Penyebab umum | Strategi resolusi yang sah |
|---|---|---|
| **`You're importing a component that needs useState`** | Hook React di Server Component | Pindahkan bagian interaktif ke komponen daun ber-`'use client'` |
| **`Functions cannot be passed directly to Client Components`** | Props fungsi/kelas melintas batas server → client | Kirim data `*UI`; pindahkan handler ke Controller client atau Server Action |
| **`'server-only' cannot be imported from a Client Component`** | Rantai import client menyentuh modul server | Putus import; ambil data di Server Component lalu kirim lewat props |
| **Hydration mismatch** | Nilai waktu/acak/`window` di render awal | Hitung di `useEffect` atau di server lalu kirim sebagai props |
| **`params` should be awaited** | Akses sinkron API dinamis di Next 15+ | `await params` / `await cookies()`; ketik `params: Promise<...>` |
| **`useSearchParams() should be wrapped in a suspense boundary`** | Prerender statis halaman dengan `useSearchParams` | Bungkus komponen pemakai dengan `<Suspense>` |
| **TS2307 Cannot find module `@/...`** | Alias `paths` di `tsconfig.json` tidak cocok letak berkas | Perbaiki import ke alias yang ada; jangan ubah `tsconfig` dari brief |
| **`An error occurred in next/font` saat build** | `next/font/google` mengunduh font, jaringan tertutup | Catat sebagai keterbatasan lingkungan di laporan; jangan ganti font dari brief |
| **Dynamic server usage** | `cookies()`/`headers()` di rute yang diprerender statis | Nyatakan rute dinamis (`export const dynamic`) sesuai CONTRACT, bukan menghapus pemanggilan |
| **Vitest gagal render Server Component async** | Komponen `async` dirender Testing Library | Uji View-Model/Service murni; perilaku halaman server diuji di e2e |
