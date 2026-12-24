"""Langkah 44 Tahap 1 — `fullstack:contract`: kontrak BE+FE bersegel di root multi-repo (F2–F5)."""
import re

import pytest

from conftest import PLUGINS, load_module, run_script
from fullstack_helpers import run
from kontrak_helpers import CONTRACT, KL, analyst_ticket, approved, drafted, make_ws, new, sidik



@pytest.fixture
def ws(tmp_path):
    return make_ws(tmp_path)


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
