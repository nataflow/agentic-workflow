"""Langkah 44 Tahap 1 — `fullstack:contract`: kontrak BE+FE bersegel di root multi-repo (F2–F5)."""
import re
import sys
from pathlib import Path

import pytest

from conftest import PLUGINS, load_module, run_script
from fullstack_helpers import FS_COMMON, repo, run

CONTRACT = FS_COMMON / "contract.py"
KL = load_module(FS_COMMON / "kontrak_lib.py", "kontrak_lib_44")

BE_FILES = {"internal/order/handler.go": "package order\n\nfunc List() {}\n\nfunc Get() {}\n",
            "internal/http/router.go": "package http\n\n// r.Get(\"/api/v1/orders\")\n"}
FE_FILES = {"src/lib/api/orders.ts": "export async function fetchOrders() {\n  return [];\n}\n"}


def analyst_ticket(root: Path, slug: str = "filter-order", acs=("Pengguna memfilter order per status",
                                                                  "Filter tersimpan di URL")) -> str:
    rel = f"analyst/tickets/2612240900-{slug}/TICKET.md"
    lines = "\n".join(f"- **AC-{i}**: {t}" for i, t in enumerate(acs, 1))
    text = ("---\ntype: FEATURE\nstatus: READY\nelicitation: CLOSED\napproved_seal: SEAL\n---\n\n"
            f"# Filter order\n\n## Acceptance Criteria\n\n{lines}\n\n## Catatan Elisitasi\n\n- x\n")
    text = text.replace("SEAL", KL.ticket_seal(text))
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8")
    return rel


@pytest.fixture
def ws(tmp_path):
    root = tmp_path / "root"
    repo(root, "wms/api", be="go", files=BE_FILES)
    repo(root, "wms/frontend", fe="sveltekit", source_root="src", files=FE_FILES)
    return root


def new(ws, ticket, **kw):
    args = ["new", "--slug", kw.get("slug", "filter-order"), "--title", "Filter order per status", "--ticket", ticket,
            "--be", kw.get("be", "wms/api"), "--fe", kw.get("fe", "wms/frontend")]
    return run(CONTRACT, ws, *args)


FILLED = {
    "## Ringkasan\n\n<isi: 2–4 kalimat: kemampuan yang dibuka kontrak ini bagi pengguna, dan pembagian kerja BE/FE.>":
        "## Ringkasan\n\nBE menambah filter status di daftar order; FE menampilkan pilihan filter.",
    "<isi: fakta kode sekarang di kedua repo, tiap butir berbukti `<repo>/<path>:<baris>` dari balikan explorer.>":
        "- Handler daftar order: `wms/api/internal/order/handler.go:3`\n"
        "- Service FE: `wms/frontend/src/lib/api/orders.ts:1-3`",
    "### <isi: METODE /path>": "### GET /api/v1/orders",
    "- **Sifat**: <isi: baru | berubah | tetap>": "- **Sifat**: berubah",
    "- **Status**: <isi: 200 OK; 400 validasi; 404 tidak ditemukan>": "- **Status**: 200 OK; 400 status tak dikenal",
    "| <isi: nama> | <isi: tipe> | <isi: wajib atau opsional> | <isi: arti, contoh, batas> |":
        "| status | string (query) | opsional | `open`, `done` |",
    "<isi: bentuk envelope galat dan kode/pesan yang ditangani FE.>":
        "Envelope `{success,data,error,message}`; 400 → FE menampilkan pesan.",
    "<isi: transisi status, permission, dan validasi lintas-field yang disepakati; tulis `tidak ada` bila memang tidak ada.>":
        "tidak ada",
    "[<isi: BE | FE | BE+FE>]: Pengguna": "[BE+FE]: Pengguna",
    "[<isi: BE | FE | BE+FE>]: Filter": "[FE]: Filter",
}


def fill(ws, rel, extra=None):
    path = ws / rel / "CONTRACT.md"
    text = path.read_text(encoding="utf-8")
    for old, new_ in {**FILLED, **(extra or {})}.items():
        assert old in text, old
        text = text.replace(old, new_)
    path.write_text(text, encoding="utf-8")
    return path


def drafted(ws):
    ticket = analyst_ticket(ws)
    proc, out = new(ws, ticket)
    assert proc.returncode == 0, proc.stdout
    fill(ws, out["kontrak"])
    return out["kontrak"]


# ── segel & tiket analyst di root ────────────────────────────────────────────

@pytest.mark.regression("44 F4")
def test_segel_sama_dengan_precondition_lib_backend_dan_frontend():
    texts = ["---\ntype: TECH\nstatus: READY\n---\n\n# A\n\n- *x*  y\n| a|b |\n|--|:-:|\n", "tanpa frontmatter\n"]
    for side in ("backend", "frontend"):
        lib = load_module(PLUGINS / side / "skills" / "_common" / "precondition_lib.py", f"pl_{side}_44")
        for t in texts:
            assert KL.ticket_seal(t) == lib.ticket_seal(t)
            assert KL.ticket_seal_norm(t) == lib.ticket_seal_norm(t)


@pytest.mark.regression("44 F3")
def test_tiket_analyst_bisa_ditulis_di_root_non_git(ws):
    proc = run_script(PLUGINS / "analyst" / "skills" / "_common" / "ticket.py", "new", "--slug", "uji-root",
                      "--type", "FEATURE", "--requester", "ops", "--request", "tambah filter status", cwd=ws)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "git=tidak" in proc.stdout
    assert list((ws / "analyst" / "tickets").glob("*-uji-root/TICKET.md"))


# ── new ───────────────────────────────────────────────────────────────────────

def test_new_mengisi_cakupan_dari_ac_tiket(ws):
    proc, out = new(ws, analyst_ticket(ws))
    assert proc.returncode == 0 and out["acs"] == [1, 2]
    text = (ws / out["kontrak"] / "CONTRACT.md").read_text(encoding="utf-8")
    assert "- **AC-1** [<isi: BE | FE | BE+FE>]: Pengguna memfilter order per status" in text
    assert "ticket_source: analyst/tickets/2612240900-filter-order/TICKET.md" in text
    assert re.search(r"^be: wms/api$", text, re.M) and re.search(r"^fe: wms/frontend$", text, re.M)


@pytest.mark.parametrize("mutate, needle", [
    (lambda t: t.replace("status: READY", "status: DRAFT"), "wajib `READY`"),
    (lambda t: t.replace("elicitation: CLOSED", "elicitation: OPEN"), "elicitation: CLOSED"),
    (lambda t: t.replace("Filter tersimpan", "Filter disunting"), "DRIFT"),
])
def test_new_menolak_tiket_sumber_belum_sah(ws, mutate, needle):
    ticket = analyst_ticket(ws)
    path = ws / ticket
    path.write_text(mutate(path.read_text(encoding="utf-8")), encoding="utf-8")
    proc, out = new(ws, ticket)
    assert proc.returncode == 1 and needle in " ".join(out["problems"])


def test_new_menolak_repo_tanpa_profil_peran(ws):
    proc, out = new(ws, analyst_ticket(ws), be="wms/frontend", fe="wms/tidak-ada")
    text = " ".join(out["problems"])
    assert proc.returncode == 1 and "tanpa profil BE" in text and "tidak ada di root" in text


def test_new_menolak_slug_kembar_dan_cwd_di_dalam_repo(ws):
    ticket = analyst_ticket(ws)
    assert new(ws, ticket)[0].returncode == 0
    proc, out = new(ws, ticket)
    assert proc.returncode == 1 and "masih terbuka" in out["problems"][0]
    proc, out = run(CONTRACT, ws / "wms" / "api", "check", "--kontrak", "x")
    assert proc.returncode == 1 and "root multi-repo" in out["problems"][0]


# ── check ─────────────────────────────────────────────────────────────────────

def test_kontrak_terisi_lolos_dan_mencetak_sidik(ws):
    rel = drafted(ws)
    proc, out = run(CONTRACT, ws, "check", "--kontrak", rel)
    assert proc.returncode == 0, out
    assert out["sidik"] == KL.ticket_seal((ws / rel / "CONTRACT.md").read_text(encoding="utf-8"))


def test_draft_mentah_ditolak(ws):
    proc, out = new(ws, analyst_ticket(ws))
    proc, out = run(CONTRACT, ws, "check", "--kontrak", out["kontrak"])
    text = " ".join(out["problems"])
    assert proc.returncode == 1 and "placeholder" in text and "AC tiket sumber tanpa baris cakupan" in text


@pytest.mark.parametrize("old, new_, needle", [
    ("[BE+FE]: Pengguna memfilter order per status\n- **AC-2** [FE]",
     "[BE]: Pengguna memfilter order per status\n- **AC-2** [BE]", "bertag `FE`/`BE+FE`"),
    ("- **AC-2** [FE]: Filter tersimpan di URL\n", "", "AC-2"),
    ("[FE]: Filter tersimpan di URL", "[FE]: Filter tersimpan di URL\n- **AC-3** [FE]: hantu", "AC-3"),
    ("`wms/api/internal/order/handler.go:3`", "`wms/api/internal/order/handler.go:99`", "melewati panjang"),
    ("`wms/api/internal/order/handler.go:3`", "`lain/x.go:3`", "di luar repo kontrak"),
    ("- **Sifat**: berubah", "- **Sifat**: entah", "tanpa `- **Sifat**"),
    ("- **Status**: 200 OK; 400 status tak dikenal", "- **Status**: sukses", "kode HTTP"),
    ("| status | string (query) | opsional | `open`, `done` |", "| status | string | ? | x |", "tabel field"),
    ("### GET /api/v1/orders", "### Daftar order", "wajib `### <"),
])
def test_kontrak_cacat_ditolak(ws, old, new_, needle):
    rel = drafted(ws)
    path = ws / rel / "CONTRACT.md"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new_), encoding="utf-8")
    proc, out = run(CONTRACT, ws, "check", "--kontrak", rel)
    assert proc.returncode == 1 and needle in " ".join(out["problems"]), out


def test_endpoint_tetap_wajib_berbukti_handler_be(ws):
    rel = drafted(ws)
    path = ws / rel / "CONTRACT.md"
    text = path.read_text(encoding="utf-8").replace("- **Sifat**: berubah", "- **Sifat**: tetap")
    path.write_text(text, encoding="utf-8")
    proc, out = run(CONTRACT, ws, "check", "--kontrak", rel)
    assert proc.returncode == 1 and "(tetap) tanpa bukti" in " ".join(out["problems"])
    path.write_text(text.replace("- **Sifat**: tetap", "- **Sifat**: tetap\n- Handler: "
                                 "`wms/api/internal/order/handler.go:3`"), encoding="utf-8")
    assert run(CONTRACT, ws, "check", "--kontrak", rel)[0].returncode == 0


# ── review / approve / reopen / cancel ───────────────────────────────────────

def sidik(ws, rel):
    return run(CONTRACT, ws, "check", "--kontrak", rel)[1]["sidik"]


@pytest.mark.regression("44 F4")
def test_approve_menuntut_review_pass_atas_sidik_sekarang(ws):
    rel = drafted(ws)
    proc, out = run(CONTRACT, ws, "approve", "--kontrak", rel)
    assert proc.returncode == 1 and "contract-reviewer" in out["problems"][0]
    s = sidik(ws, rel)
    assert run(CONTRACT, ws, "review", "--kontrak", rel, "--verdict", "BLOCKED", "--sidik", s)[0].returncode == 0
    assert run(CONTRACT, ws, "approve", "--kontrak", rel)[0].returncode == 1
    assert run(CONTRACT, ws, "review", "--kontrak", rel, "--verdict", "PASS", "--sidik", s)[0].returncode == 0
    path = ws / rel / "CONTRACT.md"
    path.write_text(path.read_text(encoding="utf-8").replace("tidak ada\n", "admin saja\n"), encoding="utf-8")
    proc, out = run(CONTRACT, ws, "approve", "--kontrak", rel)
    assert proc.returncode == 1 and "belum dicatat" in out["problems"][0]
    proc, out = run(CONTRACT, ws, "review", "--kontrak", rel, "--verdict", "PASS", "--sidik", s)
    assert proc.returncode == 1 and "berubah sesudah dikirim" in out["problems"][0]
    s = sidik(ws, rel)
    run(CONTRACT, ws, "review", "--kontrak", rel, "--verdict", "PASS", "--sidik", s)
    proc, out = run(CONTRACT, ws, "approve", "--kontrak", rel)
    assert proc.returncode == 0 and out["approved_seal"] == s


def approved(ws):
    rel = drafted(ws)
    run(CONTRACT, ws, "review", "--kontrak", rel, "--verdict", "PASS", "--sidik", sidik(ws, rel))
    assert run(CONTRACT, ws, "approve", "--kontrak", rel)[0].returncode == 0
    return rel


def test_state_drift_reopen_cancel(ws):
    rel = approved(ws)
    assert run(CONTRACT, ws, "state")[1]["kontrak"][0]["state"] == "APPROVED"
    path = ws / rel / "CONTRACT.md"
    path.write_text(path.read_text(encoding="utf-8").replace("tidak ada\n", "admin saja\n"), encoding="utf-8")
    assert run(CONTRACT, ws, "state")[1]["kontrak"][0]["state"] == "DRIFT"
    proc, out = run(CONTRACT, ws, "reopen", "--kontrak", rel)
    assert proc.returncode == 0 and out["warnings"]
    text = path.read_text(encoding="utf-8")
    assert "status: DRAFT" in text and "review: -" in text and "reopened: 1" in text
    assert run(CONTRACT, ws, "cancel", "--kontrak", rel)[0].returncode == 0
    assert run(CONTRACT, ws, "state")[1]["kontrak"] == []
    assert run(CONTRACT, ws, "state", "--all")[1]["kontrak"][0]["state"] == "DIBATALKAN"


def test_format_ulang_tidak_drift(ws):
    rel = approved(ws)
    path = ws / rel / "CONTRACT.md"
    path.write_text(path.read_text(encoding="utf-8").replace("|---|---|---|---|", "| --- | --- | --- | --- |"),
                    encoding="utf-8")
    assert run(CONTRACT, ws, "state")[1]["kontrak"][0]["state"] == "APPROVED"
