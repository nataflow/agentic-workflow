"""43 T1–T6 — `frontend:ticket`: tiket cepat lokal tanpa commit, segel serah terima, dan cermin nataflow.

Tiket dibuat lewat `skills/ticket/scripts/ticket.py` sungguhan (`new` → isi kartu → `approve`), jadi segel yang dibaca
`ticket_source_verdict` dan identitas task yang diturunkan `sync_payload.ticket_key` tidak bisa bergeser diam-diam dari
penulisnya.
"""
import ast
import json
import re

import pytest

from conftest import (BE_SKILLS, FE_SKILLS, FE_TD, commit, fe_lib, fe_run, git, prettier_like, run_script,
                      write_files)
from nataflow_fake import FakeMCP, Nataflow, enable_sync

TICKET_PY = FE_SKILLS / "ticket" / "scripts" / "ticket.py"
SP = FE_SKILLS / "_common" / "sync_payload.py"
NEW_TD = "frontenddev/docs/2612231000-orders-label"      # taskdir kosong untuk prasyarat `task`
WEB = "aaaaaaaa-0000-4000-8000-000000000001"
MOBILE = "aaaaaaaa-0000-4000-8000-000000000002"
COMPONENT = "src/features/orders/OrderDetail.tsx"

RINGKASAN = "Detail order menampilkan label status. Rute dan data yang diambil tetap."
FILLED = {
    "<isi: 1–3 kalimat, maksimum 300 karakter: yang berubah, yang tetap, dan dampaknya; bukan pengulangan judul>":
        RINGKASAN,
    "- <isi: satu fakta kode sekarang per butir, berbukti `path:baris` relatif root repo>":
        f"- Detail order dirender `OrderDetail` di `{COMPONENT}:1`, belum menampilkan status",
    "- <isi: perubahan yang diminta, menyebut simbol dan berkas sasaran; bukan langkah implementasi>":
        "- `OrderDetail` menampilkan label status order",
    "- **AC-1**: <isi: hasil yang bisa diverifikasi dari luar, mis. teks atau state di layar, rute, request terkirim>":
        "- **AC-1**: `/orders/:id` menampilkan label status\n- **AC-2**: order tanpa status menampilkan `-`",
    "<isi: tidak ada | tersedia | menunggu backend> — <isi: endpoint dan field yang dipakai atau ditunggu; dari mana "
    "ketersediaannya diketahui>":
        "tersedia — `GET /orders/{id}` mengirim `status`; dipastikan user",
}


def tk(repo, *args, stdin=""):
    proc = run_script(TICKET_PY, *args, "--json", cwd=repo, stdin=stdin)
    assert "Traceback" not in proc.stderr, proc.stderr
    return proc.returncode, json.loads(proc.stdout)


def new(repo, slug="label-status", title="Tampilkan label status di detail order", request="kasih label status order"):
    code, out = tk(repo, "new", "--slug", slug, "--title", title, "--request", request)
    assert code == 0, out
    return out["ticketdir"]


def fill(repo, td, **replace):
    path = repo / td / "TICKET.md"
    text = path.read_text(encoding="utf-8")
    for old, new_ in {**FILLED, **replace}.items():
        assert old in text, old
        text = text.replace(old, new_)
    path.write_text(text, encoding="utf-8")
    return path


def ready(repo, slug="label-status"):
    td = new(repo, slug)
    fill(repo, td)
    code, out = tk(repo, "approve", "--ticketdir", td)
    assert code == 0, out
    return td


def swap(path, old, new_):
    text = path.read_text(encoding="utf-8")
    assert old in text, old
    path.write_text(text.replace(old, new_, 1), encoding="utf-8")


def pre(repo):
    r = fe_run(repo, "ticket/scripts/check_preconditions.py", "--json")
    return {c["id"]: c for c in json.loads(r.stdout)["checks"]}


def check8(repo, ticket):
    (repo / NEW_TD).mkdir(parents=True, exist_ok=True)
    r = fe_run(repo, "task/scripts/check_preconditions.py", "--taskdir", NEW_TD, "--lane", "HOTFIX_MINOR",
               "--sections", "-", "--ticket-source", ticket, "--json")
    return {c["id"]: c for c in json.loads(r.stdout)["checks"]}[8]


def bind(repo, td):
    """`ticket_source` taskdir `FE_TD` menunjuk tiket `td` (dokumen taskdir hanya di disk, Langkah 24)."""
    swap(repo / FE_TD / "TASK.md", "status: ACTIVE\n", f"status: ACTIVE\nticket_source: {td}/TICKET.md\n")


# ── new: lokal, tidak di-commit (T2) ─────────────────────────────────────────

@pytest.mark.regression("43 T2")
def test_new_menulis_penanda_dan_tree_tetap_bersih(fe_chain_repo):
    td = new(fe_chain_repo)
    assert re.fullmatch(r"frontenddev/tickets/\d{10}-label-status", td)
    assert (fe_chain_repo / "frontenddev/tickets/.gitignore").read_text(encoding="utf-8").endswith("*\n")
    assert git(fe_chain_repo, "status", "--porcelain") == "", "tiket tidak pernah mengotori working tree"
    text = (fe_chain_repo / td / "TICKET.md").read_text(encoding="utf-8")
    assert "kind: frontend-ticket\nstatus: DRAFT\nslug: label-status\n" in text
    assert "> kasih label status order" in text and "{{" not in text


def test_new_menolak_slug_tidak_sah_dan_kembar_terbuka(fe_chain_repo):
    assert tk(fe_chain_repo, "new", "--slug", "Label_Status", "--title", "x", "--request", "y")[0] == 1
    td = new(fe_chain_repo)
    code, out = tk(fe_chain_repo, "new", "--slug", "label-status", "--title", "x", "--request", "y")
    assert code == 1 and "masih terbuka" in out["problems"][0] and td in out["problems"][0]


def test_slug_dibatalkan_boleh_dipakai_lagi_dan_request_stdin(fe_chain_repo):
    write_files(fe_chain_repo, {"frontenddev/tickets/2601010000-label-status/TICKET.md":
                                "---\nkind: frontend-ticket\nstatus: CANCELLED\n---\n# lama\n"})
    code, out = tk(fe_chain_repo, "new", "--slug", "label-status", "--title", "J", "--request", "-", stdin="satu\ndua\n")
    assert code == 0
    assert "> satu\n> dua\n" in (fe_chain_repo / out["ticket"]).read_text(encoding="utf-8")


# ── check ────────────────────────────────────────────────────────────────────

def test_kartu_terisi_lolos(fe_chain_repo):
    td = new(fe_chain_repo)
    assert tk(fe_chain_repo, "check", "--ticketdir", td)[0] == 1, "templat mentah tidak lolos"
    fill(fe_chain_repo, td)
    assert tk(fe_chain_repo, "check", "--ticketdir", f"./{td}/TICKET.md") == (0, {"status": "PASS", "ticketdir": td})


@pytest.mark.parametrize("old, new_, needle", [
    (f"`{COMPONENT}:1`", COMPONENT, "tanpa bukti `path:baris`"),
    (f"`{COMPONENT}:1`", "`localhost:5173`", "tanpa bukti `path:baris`"),
    (f"`{COMPONENT}:1`", "`src/hilang.tsx:1`", "berkas tidak ada di repo"),
    (f"`{COMPONENT}:1`", f"`{COMPONENT}:9`", "melewati panjang berkas"),
    (f"`{COMPONENT}:1`", "`../luar.tsx:1`", "wajib relatif root repo"),
    ("- **AC-2**:", "- **AC-3**:", "penomoran AC wajib 1..n"),
    ("- **AC-2**: order", "- AC-2: order", "tidak kanonik"),
    ("tersedia —", "aditif —", "`## Kebutuhan API` wajib diawali jenis"),
    ("- `OrderDetail` menampilkan label status order", "- <isi: nanti>", "placeholder templat"),
    ("## Kebutuhan API", "## Dampak Kontrak", "seksi H2 wajib persis"),
    ("- `OrderDetail` menampilkan", "- **AC-9**: nyasar\n- `OrderDetail` menampilkan", "di luar `## Acceptance"),
    ("kind: frontend-ticket", "kind: backend-ticket", "`kind` wajib `frontend-ticket`"),
    ("status: DRAFT\n", "status: DRAFT\nstatus: READY\n", "muncul lebih dari sekali"),
])
def test_kartu_cacat_ditolak(fe_chain_repo, old, new_, needle):
    td = new(fe_chain_repo)
    swap(fill(fe_chain_repo, td), old, new_)
    code, out = tk(fe_chain_repo, "check", "--ticketdir", td)
    assert code == 1 and any(needle in p for p in out["problems"]), out


def test_lebih_dari_lima_ac_ke_lead(fe_chain_repo):
    td = new(fe_chain_repo)
    swap(fill(fe_chain_repo, td), "- **AC-2**: order tanpa status menampilkan `-`",
         "\n".join(f"- **AC-{n}**: hasil {n}" for n in range(2, 7)))
    code, out = tk(fe_chain_repo, "check", "--ticketdir", td)
    assert code == 1 and any("melewati batas 5" in p and "frontend:lead" in p for p in out["problems"])


@pytest.mark.regression("43 T6")
@pytest.mark.parametrize("jenis", ["tidak ada", "Tersedia", "**menunggu backend**"])
def test_jenis_kebutuhan_api(fe_chain_repo, jenis):
    td = new(fe_chain_repo)
    swap(fill(fe_chain_repo, td), "tersedia —", f"{jenis} —")
    assert tk(fe_chain_repo, "check", "--ticketdir", td)[0] == 0


@pytest.mark.regression("43 T5")
def test_kurung_kurawal_ganda_bukan_placeholder(fe_chain_repo):
    """JSX `style={{ … }}` dan interpolasi i18n sah di kartu, dan slot templat di teks user tidak ikut diganti."""
    td = new(fe_chain_repo, title="Pakai {{request}} di `t('halo {{title}}')`", request="ganti style={{ color }} dan {{slug}}")
    path = fill(fe_chain_repo, td)
    swap(path, "- `OrderDetail` menampilkan label", "- `<Badge style={{ color: 'red' }} />` menampilkan label")
    assert tk(fe_chain_repo, "check", "--ticketdir", td)[0] == 0
    text = path.read_text(encoding="utf-8")
    assert "# Pakai {{request}} di `t('halo {{title}}')`\n" in text and "> ganti style={{ color }} dan {{slug}}\n" in text


def test_bukti_rute_bersimbol_dan_nama_ambigu(fe_chain_repo):
    route = "src/routes/(app)/orders/[id]/+page.svelte"
    write_files(fe_chain_repo, {route: "<h1>Order</h1>\n", "src/routes/+page.svelte": "<h1>Beranda</h1>\n"})
    commit(fe_chain_repo, "feat: rute")
    td = new(fe_chain_repo)
    path = fill(fe_chain_repo, td)
    swap(path, f"`{COMPONENT}:1`", f"`{route}:1`")
    assert tk(fe_chain_repo, "check", "--ticketdir", td)[0] == 0
    swap(path, f"`{route}:1`", "`+page.svelte:1`")
    code, out = tk(fe_chain_repo, "check", "--ticketdir", td)
    assert code == 1 and "nama berkas ambigu" in out["problems"][0]


# ── approve / reopen / cancel / state ────────────────────────────────────────

@pytest.mark.regression("43 T4")
def test_approve_menuntut_check_lalu_menyegel(fe_chain_repo):
    td = new(fe_chain_repo)
    code, out = tk(fe_chain_repo, "approve", "--ticketdir", td)
    assert code == 1 and out["problems"][0] == "`check` belum PASS"
    path = fill(fe_chain_repo, td)
    code, out = tk(fe_chain_repo, "approve", "--ticketdir", td)
    text = path.read_text(encoding="utf-8")
    assert code == 0 and out["approved_seal"] == fe_lib().ticket_seal(text)
    assert f"approved_seal_norm: {fe_lib().ticket_seal_norm(text)}\n" in text and "approvals: 1\n" in text
    assert tk(fe_chain_repo, "approve", "--ticketdir", td)[0] == 1, "READY tidak disetujui dua kali"
    assert git(fe_chain_repo, "status", "--porcelain") == ""


def test_reopen_dan_cancel(fe_chain_repo):
    td = ready(fe_chain_repo)
    bind(fe_chain_repo, td)
    code, out = tk(fe_chain_repo, "reopen", "--ticketdir", td)
    text = (fe_chain_repo / td / "TICKET.md").read_text(encoding="utf-8")
    assert code == 0 and "status: DRAFT\n" in text and "approved_seal: -\n" in text and "reopened: 1\n" in text
    assert FE_TD in out["warnings"][0] and "check 8" in out["warnings"][0]
    code, out = tk(fe_chain_repo, "cancel", "--ticketdir", td)
    assert code == 0 and out["sync"] is True, "pernah READY → cermin perlu dibatalkan"
    assert tk(fe_chain_repo, "cancel", "--ticketdir", td)[0] == 1
    other = new(fe_chain_repo, "lain")
    assert tk(fe_chain_repo, "cancel", "--ticketdir", other)[1]["sync"] is False


def test_state_keadaan_dan_pemakai(fe_chain_repo):
    td = ready(fe_chain_repo)
    bind(fe_chain_repo, td)
    draft = new(fe_chain_repo, "draf")
    base = "frontenddev/tickets"
    write_files(fe_chain_repo, {f"{base}/2601010000-batal/TICKET.md":
                                "---\nkind: frontend-ticket\nstatus: CANCELLED\n---\n# batal\n",
                                f"{base}/2601010002-tanpa-pagar/TICKET.md": "# tanpa frontmatter\n"})
    (fe_chain_repo / f"{base}/2601010001-rusak").mkdir()
    (fe_chain_repo / f"{base}/2601010001-rusak/TICKET.md").write_bytes(b"\xff\xfe bukan utf-8\n")
    rows = {r["ticketdir"]: r for r in tk(fe_chain_repo, "state")[1]["tickets"]}
    assert rows[td]["state"] == "READY" and rows[td]["used_by"] == [FE_TD]
    assert rows[draft]["state"] == "DRAFT" and f"{base}/2601010000-batal" not in rows
    assert rows[f"{base}/2601010001-rusak"]["state"] == rows[f"{base}/2601010002-tanpa-pagar"]["state"] == "RUSAK"
    path = fe_chain_repo / td / "TICKET.md"
    path.write_text(path.read_text(encoding="utf-8") + "\nsuntingan\n", encoding="utf-8")
    rows = {r["ticketdir"]: r for r in tk(fe_chain_repo, "state", "--all")[1]["tickets"]}
    assert rows[td]["state"] == "DRIFT" and rows[f"{base}/2601010000-batal"]["state"] == "DIBATALKAN"


# ── serah terima ke `task` check 8 (T4) ──────────────────────────────────────

@pytest.mark.regression("43 T4")
def test_tiket_ready_diterima_dan_drift_ditolak(fe_chain_repo):
    td = ready(fe_chain_repo)
    c = check8(fe_chain_repo, f"{td}/TICKET.md")
    assert c["status"] == "PASS" and "READY bersegel" in c["summary"], c
    path = fe_chain_repo / td / "TICKET.md"
    original = path.read_text(encoding="utf-8")
    path.write_text(prettier_like(original), encoding="utf-8")
    assert check8(fe_chain_repo, f"{td}/TICKET.md")["status"] == "PASS", "hanya format yang berubah (38 N1)"
    path.write_text(original.replace("label status\n", "label warna\n"), encoding="utf-8")
    c = check8(fe_chain_repo, f"{td}/TICKET.md")
    assert c["status"] == "FAIL" and "DRIFT" in c["summary"] and "frontend:ticket" in c["action"], c


@pytest.mark.parametrize("mutate, needle", [
    (lambda t: t.replace("status: READY", "status: DRAFT"), "wajib `READY`"),
    (lambda t: re.sub(r"approved_seal: \w+", "approved_seal: -", t), "tanpa `approved_seal`"),
    (lambda t: t.split("---\n", 2)[2], "frontmatter tak terbaca"),
])
def test_tiket_belum_sah_ditolak_check_8(fe_chain_repo, mutate, needle):
    td = ready(fe_chain_repo)
    path = fe_chain_repo / td / "TICKET.md"
    path.write_text(mutate(path.read_text(encoding="utf-8")), encoding="utf-8")
    c = check8(fe_chain_repo, f"{td}/TICKET.md")
    assert c["status"] == "FAIL" and needle in c["summary"], c


@pytest.mark.parametrize("path, needle", [
    ("frontenddev/tickets/2601010000-hilang/TICKET.md", "tidak ada di disk"),
    ("backenddev/tickets/2601010000-lain/TICKET.md", "bukan path TICKET.md analyst"),
])
def test_path_tiket_tak_sah(fe_chain_repo, path, needle):
    c = check8(fe_chain_repo, path)
    assert c["status"] == "FAIL" and needle in c["summary"] and "frontend:ticket" in c["action"], c


def test_ac_tiket_dipikul_tac(fe_chain_repo):
    rel = f"{ready(fe_chain_repo)}/TICKET.md"
    assert fe_lib().ticket_carry_problems(fe_chain_repo, rel, "- SC-1 (TAC-1, TAC-2)", "") == []
    assert fe_lib().ticket_carry_problems(fe_chain_repo, rel, "- SC-1 (TAC-1)", "") == [
        "TAC tanpa SC pemikul maupun `## Out of Scope`: TAC-2"]


# ── prasyarat skill ──────────────────────────────────────────────────────────

def test_prasyarat(fe_chain_repo, make_repo):
    assert [c["status"] for c in pre(fe_chain_repo).values()] == ["PASS"] * 5
    checks = pre(make_repo({"x.ts": "export {}\n"}, name="tanpa-profil"))
    assert checks[1]["status"] == "PASS" and checks[2]["status"] == "FAIL"
    assert pre(make_repo({}, name="bukan-git", git_init=False))[1]["status"] == "FAIL"


def test_prasyarat_gagal_bila_tiket_ter_track(fe_chain_repo):
    td = new(fe_chain_repo)
    git(fe_chain_repo, "add", "-f", f"{td}/TICKET.md")
    commit(fe_chain_repo, "chore: tiket ter-commit tak sengaja")
    c = pre(fe_chain_repo)[5]
    assert c["status"] == "FAIL" and "git rm -r --cached" in c["action"]


# ── cermin nataflow (T3) ─────────────────────────────────────────────────────

@pytest.fixture
def fake():
    with FakeMCP() as f:
        yield f, Nataflow(f, workspaces=[WEB])


def push(repo, td, *extra):
    return tk(repo, "sync", "--ticketdir", td, "--push", *extra)


def test_sync_tanpa_config_dilewati(fe_chain_repo):
    code, out = push(fe_chain_repo, ready(fe_chain_repo))
    assert (code, out["status"], out["segment"]) == (0, "SKIP", "nataflow dilewati")


@pytest.mark.regression("43 T3")
def test_sync_membuat_memperbarui_lalu_membatalkan_task(fe_chain_repo, fake):
    f, nf = fake
    enable_sync(fe_chain_repo, f.url, extra={"repo": "tim/web"})
    td = new(fe_chain_repo)
    code, out = push(fe_chain_repo, td)
    assert code == 1 and "hanya tiket READY" in out["segment"] and f.writes() == []
    path = fill(fe_chain_repo, td)
    tk(fe_chain_repo, "approve", "--ticketdir", td)
    code, out = push(fe_chain_repo, td)
    assert code == 0 and out["segment"] == "nataflow dibuat #1", out
    meta = nf.tasks[0]["metadata"]
    assert (meta["source"], meta["ticket_key"], meta["repo"]) == ("frontenddev", td, "tim/web")
    assert meta["kebutuhan_api"] == "tersedia" and meta["kind"] == "frontend-ticket"
    assert "## Kondisi Sekarang" in nf.tasks[0]["description"] and "Kondisi Sekarang" not in json.dumps(out)
    tk(fe_chain_repo, "reopen", "--ticketdir", td)
    swap(path, "menampilkan `-`", "menampilkan `kosong`")
    assert tk(fe_chain_repo, "approve", "--ticketdir", td)[0] == 0
    assert push(fe_chain_repo, td)[1]["segment"] == "nataflow diperbarui #1"
    assert len(nf.tasks) == 1 and "`kosong`" in nf.tasks[0]["description"]
    tk(fe_chain_repo, "cancel", "--ticketdir", td)
    assert push(fe_chain_repo, td)[1]["segment"] == "nataflow dibatalkan #1" and nf.tasks[0]["status"] == "cancelled"


def test_sync_kembar_dan_pilihan_workspace_tanpa_tulisan(fe_chain_repo, fake):
    f, nf = fake
    enable_sync(fe_chain_repo, f.url, extra={"workspaces": {"web": WEB, "mobile": MOBILE}})
    td = ready(fe_chain_repo)
    assert push(fe_chain_repo, td)[1]["status"] == "PILIH_WORKSPACE" and f.writes() == []
    nf.workspaces.append(MOBILE)
    assert push(fe_chain_repo, td, "--workspace", "mobile")[1]["segment"] == "nataflow dibuat #1"
    nf.add_task({"source": "frontenddev", "ticket_key": td})
    f.calls.clear()
    code, out = push(fe_chain_repo, td, "--workspace", "mobile")
    assert code == 1 and "2 task ber-ticket_key sama" in out["segment"] and f.writes() == []


@pytest.mark.regression("43 T3")
def test_taskdir_bertiket_menempel_ke_task_tiket(fe_chain_repo, fake):
    f, nf = fake
    enable_sync(fe_chain_repo, f.url, extra={"repo": "tim/web"})
    td = ready(fe_chain_repo)
    push(fe_chain_repo, td)
    bind(fe_chain_repo, td)
    out = json.loads(run_script(SP, "--taskdir", FE_TD, "--json", cwd=fe_chain_repo).stdout)
    ident = {"source": "frontenddev", "ticket_key": td}
    assert out["task"]["lookup"]["metadata"] == json.dumps(ident, separators=(",", ":")), out
    assert json.loads(out["workdir"]["metadata"])["ticket_key"] == td
    r = run_script(SP, "--taskdir", FE_TD, "--push", "--json", cwd=fe_chain_repo)
    assert json.loads(r.stdout)["status"] == "PASS", r.stdout
    assert len(nf.tasks) == 1 and nf.workdirs[0]["task_id"] == nf.tasks[0]["id"]


# ── paritas dengan backend (T5) ──────────────────────────────────────────────

def functions(path):
    src = path.read_text(encoding="utf-8")
    return {n.name: ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)}


@pytest.mark.regression("43 T5")
def test_fungsi_netral_identik_dengan_backend():
    """Hanya fungsi yang memuat path, nama seksi, atau pustaka plugin yang boleh berbeda."""
    fe, be = functions(TICKET_PY), functions(BE_SKILLS / "ticket" / "scripts" / "ticket.py")
    beda = {"int_field", "ticketdir_problem", "ticketdirs", "users_of", "cmd_state", "ensure_ignored", "cmd_new",
            "card_problems", "cmd_reopen", "sync_build", "main"}
    assert set(fe) - set(be) == {"split_frontmatter", "api_need_of"} and set(be) - set(fe) == {"impact_of"}
    assert {n for n in set(fe) & set(be) if fe[n] != be[n]} == beda
    fe, be = (functions(s / "_common" / "precondition_lib.py") for s in (FE_SKILLS, BE_SKILLS))
    for name in ("tracked_files", "resolve_evidence_path"):
        assert fe[name] == be[name], name


# ── prosa ────────────────────────────────────────────────────────────────────

@pytest.mark.regression("43 T6")
def test_lead_menanyakan_kesiapan_api():
    text = (FE_SKILLS / "lead/references/permintaan-baru.md").read_text(encoding="utf-8")
    phase7 = text.split("## Phase 7", 1)[1]
    assert "**Tiket `menunggu backend`**" in phase7 and "Tiketnya tidak ditolak" in phase7
    assert phase7.index("menunggu backend") < phase7.index("**Penguncian akar**")
    assert "frontenddev/tickets/<YYMMDDhhmm>-<slug>/TICKET.md" in (FE_SKILLS / "lead/SKILL.md").read_text(encoding="utf-8")


# ── ringkasan → `summary` task nataflow (Langkah 49) ─────────────────────────

@pytest.mark.regression("49 R2")
@pytest.mark.parametrize("isi, needle", [
    ("", "`## Ringkasan` kosong"),
    ("x" * 301, "`## Ringkasan` 301 karakter — maksimum 300"),
    ("- satu\n- dua", "bukan daftar butir"),
    ("Berubah di `src/features/orders/OrderDetail.tsx:1`.", "memuat `path:baris`"),
    ("Berubah di src/features/orders/OrderDetail.tsx:1.", "memuat `path:baris`"),
])
def test_ringkasan_cacat_ditolak(fe_chain_repo, isi, needle):
    td = new(fe_chain_repo)
    path = fill(fe_chain_repo, td)
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace(RINGKASAN, isi, 1), encoding="utf-8")
    code, out = tk(fe_chain_repo, "check", "--ticketdir", td)
    assert code == 1 and any(needle in p for p in out["problems"]), out


@pytest.mark.regression("49 R2")
def test_ringkasan_tepat_batas_dan_terlipat_lolos(fe_chain_repo):
    """Batas dihitung atas teks yang dirapatkan: lipatan baris formatter tidak menambah hitungan."""
    td = new(fe_chain_repo)
    path = fill(fe_chain_repo, td)
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace(RINGKASAN, "a" * 149 + "\n  " + "b" * 150, 1), encoding="utf-8")
    code, out = tk(fe_chain_repo, "check", "--ticketdir", td)
    assert code == 0, out


@pytest.mark.regression("49 R3")
def test_sync_mengirim_ringkasan_saat_membuat_dan_memperbarui(fe_chain_repo, fake):
    f, nf = fake
    enable_sync(fe_chain_repo, f.url)
    td = ready(fe_chain_repo)
    assert push(fe_chain_repo, td)[0] == 0
    assert nf.tasks[0]["summary"] == RINGKASAN
    assert nf.tasks[0]["description"].startswith("# ") and "## Ringkasan" in nf.tasks[0]["description"]
    tk(fe_chain_repo, "reopen", "--ticketdir", td)
    path = fe_chain_repo / td / "TICKET.md"
    path.write_text(path.read_text(encoding="utf-8").replace(RINGKASAN, "Ringkasan\nbaru."), encoding="utf-8")
    assert tk(fe_chain_repo, "approve", "--ticketdir", td)[0] == 0
    assert push(fe_chain_repo, td)[1]["segment"] == "nataflow diperbarui #1"
    assert nf.tasks[0]["summary"] == "Ringkasan baru.", "ganti baris dirapatkan"


@pytest.mark.regression("49 R3")
def test_tiket_ready_lama_tanpa_ringkasan_tidak_mengosongkan_summary(fe_chain_repo, fake):
    """Kartu READY sebelum Langkah 49 tetap sah dan tersinkron; `summary` yang diisi manual di server bertahan."""
    f, nf = fake
    enable_sync(fe_chain_repo, f.url)
    td = ready(fe_chain_repo)
    path = fe_chain_repo / td / "TICKET.md"
    text = path.read_text(encoding="utf-8").replace(f"## Ringkasan\n\n{RINGKASAN}\n\n", "")
    assert "## Ringkasan" not in text
    for field, seal in (("approved_seal", fe_lib().ticket_seal), ("approved_seal_norm", fe_lib().ticket_seal_norm)):
        text = re.sub(rf"^{field}: .*$", f"{field}: {seal(text)}", text, flags=re.M)
    path.write_text(text, encoding="utf-8")
    code, out = tk(fe_chain_repo, "sync", "--ticketdir", td)
    assert code == 0 and "summary" not in out["create"] and "summary" not in out["update"], out
    assert push(fe_chain_repo, td)[0] == 0
    nf.tasks[0]["summary"] = "diisi manual"
    assert push(fe_chain_repo, td)[1]["segment"] == "nataflow diperbarui #1"
    assert nf.tasks[0]["summary"] == "diisi manual"
