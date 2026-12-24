"""Teks gerbang SessionStart `frontend`. Hanya teks — semua keputusan ada di `detect.py`."""

PROFILE_DIR = ".claude/profile/frontenddev/"

RULES = """Gate `frontend:lead` jalan lebih dulu untuk tiap permintaan kerja baru — panggil lewat tool Skill
sebelum menjalankan skill frontend lain, sebelum menelusuri repo, dan sebelum menulis kode. Berlaku
juga untuk susulan di tengah sesi, sekecil apa pun ("sekalian ganti X"), dan untuk menjalankan artefak
frontend yang sudah ada (brief, `TASK.md`, `CONTRACT.md`) apa pun statusnya.

Lewati hanya untuk enam hal: permintaan membuat tiket teknis untuk dikerjakan nanti ("buatkan tiket …",
"tiketkan …", `/frontend:ticket`, atau susulan di tengah skill itu), yang langsung ke `frontend:ticket`,
sedangkan mengerjakan tiketnya tetap lewat gate ini; jawaban user yang memasok informasi ke kerja yang rutenya sudah
diputuskan gate di giliran sebelumnya; pertanyaan pengetahuan umum yang tidak menyentuh repo; operasi
VCS (commit, push, PR, rebase, diff) atas kerja yang sudah selesai; slash command atau skill yang
diketik user sendiri dan bukan milik plugin `frontend` — alur plugin lain (`/analyst:*`, `/product:*`,
`/quickdev:*`, `/nataflow:*`) maupun skill user tanpa prefiks plugin (`/planning`, `/discus-mode`,
`/ui-improvement`, …) — beserta susulannya di tengah skill itu, termasuk eksekusi sesudah user menyetujui
rencananya (elisitasi tiket atau charter, `plan/<task>.md`, halaman artifact, rencana `/planning`); dan opt-out
eksplisit user di sesi ini — "abaikan hook", "abaikan hook dari plugin backend/frontend", "jangan lewat
plugin", atau yang semakna — yang berlaku untuk sisa sesi. Kerja itu milik skill tersebut, dan opt-out
tetap berlaku, sampai user sendiri meminta pindah ke gate ini; jangan memanggil skill `frontend:*`
sebagai pengganti langkahnya.

Pengingat ini disuntik sekali per sesi dan tidak diulang tiap giliran. Ia berlaku sama untuk
permintaan pertama dan permintaan ke-40; jaraknya dari prompt yang sedang kamu baca bukan tanda
bahwa ia sudah kedaluwarsa."""


def _profile_note(v) -> str:
    p = v.profile
    lead = "Permintaan kerja tetap lewat `frontend:lead`; lead merutekan lane PROFILE"
    if p.state == "OK" and p.location == "own":
        return (f"Profil `{PROFILE_DIR}` lengkap (stack `{p.stack}`). Isinya sengaja tidak disalin ke sini: "
                "skill yang membutuhkannya membaca berkasnya sendiri, supaya yang terbaca selalu versi terakhir.")
    if p.location == "legacy" and p.state in ("OK", "INCOMPLETE"):
        return (f"Profil frontend masih di lokasi lama `.claude/profile/`. {lead} "
                f"ke `frontend:profile` mode MIGRATE (pindah ke `{PROFILE_DIR}`) sebelum rute lain; "
                "dilarang REFRESH atau GENERATE di atasnya.")
    if p.state in ("ABSENT", "OTHER_OWNER"):
        note = (f"Profil `{PROFILE_DIR}` BELUM DIBUAT. {lead} (`frontend:profile` mode GENERATE) "
                "lebih dulu, lalu melanjutkan rute tertunda. Pengecualian: pertanyaan letak simbol/struktur "
                "(lane `EXPLORE_FACT`) dijawab lead lewat dispatch `code-explorer` tanpa profil (terdegradasi).")
        if p.state == "OTHER_OWNER":
            note += (f" `.claude/profile/` berisi profil milik `{p.owner}` (stack `{p.stack}`) — biarkan; "
                     "jangan dibaca sebagai profil frontend, jangan ditimpa; `force: true` tidak berlaku atasnya.")
        return note
    if p.state == "INVALID_JSON" and p.location == "legacy":
        return (f"Profil `{PROFILE_DIR}` BELUM DIBUAT; `.claude/profile/index.json` lama bukan JSON valid dan "
                f"tidak disentuh. {lead} (`frontend:profile` mode GENERATE) lebih dulu, lalu melanjutkan "
                "rute tertunda.")
    if p.state == "INVALID_JSON":
        return (f"`{PROFILE_DIR}index.json` bukan JSON valid; semua skrip prasyarat frontend akan FAIL. "
                f"{lead} mode REFRESH sebelum rute lain.")
    if p.state in ("NO_STACK", "UNKNOWN_STACK"):
        return (f"`{PROFILE_DIR}index.json` TIDAK SAH: field `stack` = `{p.stack or 'kosong'}`, di luar "
                f"react-vite, react-native, sveltekit, svelte-vite, nextjs. {lead} mode REFRESH sebelum rute lain.")
    if p.state == "BAD_PLUGIN":
        return (f"`{PROFILE_DIR}index.json` TIDAK SAH: field `plugin` = `{p.owner}`, bukan `frontend`. "
                f"{lead} mode REFRESH sebelum rute lain.")
    return (f"Profil `{PROFILE_DIR}` TIDAK LENGKAP, berkas hilang: {', '.join(p.missing)}. Berkas yang datanya "
            "nihil tetap wajib ada berisi `tidak terdeteksi`. "
            f"{lead} mode REFRESH sebelum rute lain.")


def _workspace(v) -> str:
    """Root multi-repo (21 F1): bukan gerbang, hanya penunjuk ke repo frontend dan `/fullstack:explore` (23 L5)."""
    repos = ", ".join(f"`{r.dir}/` ({r.stack}, sumber: {'profil' if r.source == 'profile' else r.source})"
                      for r in v.workspace)
    return (f"<frontend-lead-gate>\nFolder ini root multi-repo (bukan repo git) berisi {v.workspace_size} repo. "
            "Gerbang frontend tidak berlaku di sini: skrip prasyarat skill frontend butuh repo git.\n\n"
            f"Kerja frontend dijalankan dari dalam repo frontend: {repos}. Memahami atau menelusuri kode repo anak "
            "dari root (peta aplikasi, alur di dalam satu repo, atau jahitan lintas repo) lewat `/fullstack:explore` "
            "(bila plugin fullstack terpasang), bukan subagent `Explore` atau `general-purpose` bawaan. Kerja yang "
            "menyentuh backend dan frontend sekaligus dimulai dari `/fullstack:lead`: kontrak BE+FE disepakati di root, "
            "lalu satu tiket per repo dikerjakan lewat gerbang repo masing-masing (Langkah 44).\n"
            "</frontend-lead-gate>")


def render(v) -> str:
    if getattr(v, "workspace_size", 0):   # Verdict lama tanpa field ini (21 F1)
        return _workspace(v)
    head = f"Repo frontend, stack terdeteksi: {v.stack or 'tidak terbaca'} (sumber: {v.source}). Plugin `frontend` aktif."
    extra = [f"{h.path} → {h.stack}" for h in v.hits[1:4]]
    if extra:
        head += " Kandidat lain: " + "; ".join(extra) + " — pilih `target_app` di lead."
    return "\n\n".join(["<frontend-lead-gate>\n" + head, _profile_note(v), RULES + "\n</frontend-lead-gate>"])
