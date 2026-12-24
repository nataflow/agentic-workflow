"""Langkah 44 Tahap 2 — `fullstack:delegate`: satu tiket per repo bersalinan kontrak bersegel (F6, F7, F11)."""
import ast
import json

import pytest

from conftest import PLUGINS, load_module, run_script
from fullstack_helpers import run
from kontrak_helpers import (CONTRACT, DELEGATE, REPO, TICKET, approved, child, make_ws, sidik, tk)

BE_PL = load_module(PLUGINS / "backend" / "skills" / "_common" / "precondition_lib.py", "be_pl_delegasi44")
FE_PL = load_module(PLUGINS / "frontend" / "skills" / "_common" / "precondition_lib.py", "fe_pl_delegasi44")


@pytest.fixture
def ws(tmp_path):
    return make_ws(tmp_path)


def check(ws, rel):
    return run(DELEGATE, ws, "check", "--kontrak", rel)


# ── alur penuh ────────────────────────────────────────────────────────────────

@pytest.mark.regression("44 F7")
def test_delegasi_penuh_lolos_check(ws):
    rel = approved(ws)
    proc, out = check(ws, rel)
    assert proc.returncode == 1
    assert out["belum"] == {"BE": [1], "FE": [1, 2]}
    assert out["perintah"]["BE"]["skill"] == "backend:ticket"
    assert f"--induk-ac 1" in out["perintah"]["BE"]["argumen"] and "CONTRACT.md" in out["perintah"]["BE"]["argumen"]
    child(ws, "BE", rel, "1")
    child(ws, "FE", rel, "1,2")
    proc, out = check(ws, rel)
    assert proc.returncode == 0, out
    assert {r["sisi"]: r["state"] for r in out["tiket"]} == {"BE": "READY", "FE": "READY"}
    proc = run_script(DELEGATE, "check", "--kontrak", rel, cwd=ws)
    assert "`backend:tech-lead`" in proc.stdout and "`frontend:lead`" in proc.stdout


def test_tiket_turunan_membawa_salinan_dan_frontmatter(ws):
    rel = approved(ws)
    td = child(ws, "BE", rel, "1")
    d = ws / REPO["BE"] / td
    assert (d / "CONTRACT.md").read_text(encoding="utf-8") == (ws / rel / "CONTRACT.md").read_text(encoding="utf-8")
    text = (d / "TICKET.md").read_text(encoding="utf-8")
    assert f"contract_key: {rel}\n" in text and "induk_ac: 1\n" in text
    assert f"contract_seal: {sidik_of(ws, rel)}\n" in text


def sidik_of(ws, rel):
    return run(CONTRACT, ws, "state")[1]["kontrak"][0]["approved_seal"]


# ── penolakan mode delegasi ──────────────────────────────────────────────────

def test_new_delegasi_menolak_kontrak_belum_sah(ws):
    rel = approved(ws)
    path = str(ws / rel / "CONTRACT.md")
    code, out = tk(ws, "BE", "new", "--slug", "x", "--title", "x", "--request", "x", "--kontrak", path)
    assert code == 1 and "berpasangan" in out["problems"][0]
    code, out = tk(ws, "BE", "new", "--slug", "x", "--title", "x", "--request", "x", "--kontrak", path,
                   "--induk-ac", "2")
    assert code == 1 and "tidak bertag BE" in out["problems"][0]
    run(CONTRACT, ws, "reopen", "--kontrak", rel)
    code, out = tk(ws, "FE", "new", "--slug", "x", "--title", "x", "--request", "x", "--kontrak", path,
                   "--induk-ac", "1")
    assert code == 1 and "wajib `APPROVED`" in out["problems"][0]


@pytest.mark.regression("44 F6")
def test_salinan_disunting_membuat_tiket_drift_dan_ditolak_ticket_source(ws):
    rel = approved(ws)
    td = child(ws, "BE", rel, "1")
    repo = ws / REPO["BE"]
    assert BE_PL.ticket_source_verdict(repo, f"{td}/TICKET.md")[0] == "PASS"
    copy = repo / td / "CONTRACT.md"
    copy.write_text(copy.read_text(encoding="utf-8").replace("tidak ada\n", "admin saja\n"), encoding="utf-8")
    status, note, _ = BE_PL.ticket_source_verdict(repo, f"{td}/TICKET.md")
    assert status == "FAIL" and "salinan kontrak" in note
    assert tk(ws, "BE", "state")[1]["tickets"][0]["state"] == "DRIFT"
    assert tk(ws, "BE", "check", "--ticketdir", td)[0] == 1
    proc, out = check(ws, rel)
    assert proc.returncode == 1 and out["tiket"][0]["state"] == "DRIFT"


def test_frontend_ticket_source_menagih_salinan(ws):
    rel = approved(ws)
    td = child(ws, "FE", rel, "1,2")
    repo = ws / REPO["FE"]
    assert FE_PL.ticket_source_verdict(repo, f"{td}/TICKET.md")[0] == "PASS"
    (repo / td / "CONTRACT.md").unlink()
    assert FE_PL.ticket_source_verdict(repo, f"{td}/TICKET.md")[0] == "FAIL"


def test_kontrak_disetujui_ulang_membuat_turunan_basi(ws):
    rel = approved(ws)
    child(ws, "BE", rel, "1")
    child(ws, "FE", rel, "1,2")
    run(CONTRACT, ws, "reopen", "--kontrak", rel)
    path = ws / rel / "CONTRACT.md"
    path.write_text(path.read_text(encoding="utf-8").replace("tidak ada\n", "admin saja\n"), encoding="utf-8")
    run(CONTRACT, ws, "review", "--kontrak", rel, "--verdict", "PASS", "--sidik", sidik(ws, rel))
    assert run(CONTRACT, ws, "approve", "--kontrak", rel)[0].returncode == 0
    proc, out = check(ws, rel)
    assert proc.returncode == 1
    assert {r["state"] for r in out["tiket"]} == {"BASI"}
    assert out["belum"] == {"BE": [1], "FE": [1, 2]}


def test_batas_ac_delegasi_sepuluh(ws):
    rel = approved(ws)
    td = child(ws, "FE", rel, "1,2", approve=False)
    path = ws / REPO["FE"] / td / "TICKET.md"
    many = "\n".join(f"- **AC-{n}**: hal {n}" for n in range(3, 9))
    path.write_text(path.read_text(encoding="utf-8").replace("- **AC-2**: filter tersimpan di URL",
                                                              "- **AC-2**: filter tersimpan di URL\n" + many),
                    encoding="utf-8")
    assert tk(ws, "FE", "check", "--ticketdir", td)[0] == 0
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("- **AC-8**: hal 8", "- **AC-8**: hal 8\n" + "\n".join(
        f"- **AC-{n}**: hal {n}" for n in range(9, 12))), encoding="utf-8")
    code, out = tk(ws, "FE", "check", "--ticketdir", td)
    assert code == 1 and "batas 10" in " ".join(out["problems"])


def test_induk_ac_disunting_ke_sisi_lain_ditolak(ws):
    rel = approved(ws)
    td = child(ws, "BE", rel, "1", approve=False)
    path = ws / REPO["BE"] / td / "TICKET.md"
    path.write_text(path.read_text(encoding="utf-8").replace("induk_ac: 1\n", "induk_ac: 1,2\n"), encoding="utf-8")
    code, out = tk(ws, "BE", "check", "--ticketdir", td)
    assert code == 1 and "tidak bertag BE" in " ".join(out["problems"])


# ── status & cermin ──────────────────────────────────────────────────────────

def test_status_selesai_bila_semua_taskdir_ber_report(ws):
    rel = approved(ws)
    tds = {side: child(ws, side, rel, induk) for side, induk in (("BE", "1"), ("FE", "1,2"))}
    out = run(DELEGATE, ws, "status")[1]["kontrak"][0]
    assert out["selesai"] is False
    for side, td in tds.items():
        prefix = "backenddev" if side == "BE" else "frontenddev"
        d = ws / REPO[side] / prefix / "docs" / "2612241000-filter"
        d.mkdir(parents=True)
        (d / "TASK.md").write_text(f"---\nstatus: ACTIVE\nticket_source: {td}/TICKET.md\n---\n# x\n", encoding="utf-8")
        (d / "REPORT.md").write_text("# r\n", encoding="utf-8")
    out = run(DELEGATE, ws, "status")[1]["kontrak"][0]
    assert out["selesai"] is True
    assert all(r["taskdir"][0]["selesai"] for r in out["tiket"])


@pytest.mark.regression("44 F11")
def test_cermin_tiket_turunan_merujuk_kontrak(ws):
    from nataflow_fake import enable_sync
    rel = approved(ws)
    td = child(ws, "BE", rel, "1")
    enable_sync(ws / REPO["BE"], "http://127.0.0.1:9/mcp", 
                extra={"workspaces": {"web": "aaaaaaaa-0000-4000-8000-00000000000a"}})
    code, out = tk(ws, "BE", "sync", "--ticketdir", td)
    assert code == 0, out
    meta = json.loads(out["create"]["metadata"])
    assert meta["contract_key"] == rel and meta["induk_ac"] == "1"


# ── keidentikan backend/frontend ─────────────────────────────────────────────

def functions(path):
    src = path.read_text(encoding="utf-8")
    return {n.name: ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)}


@pytest.mark.regression("44 F6")
def test_blok_delegasi_identik_backend_frontend():
    be, fe = functions(TICKET["BE"]), functions(TICKET["FE"])
    for name in ("contract_acs", "side_acs", "parse_induk", "load_contract", "delegasi_problems", "contract_args",
                 "classify"):
        assert be[name] == fe[name], name
    be, fe = (functions(PLUGINS / s / "skills" / "_common" / "precondition_lib.py") for s in ("backend", "frontend"))
    assert be["contract_copy_problem"] == fe["contract_copy_problem"]


# ── cermin induk kontrak (F11) ───────────────────────────────────────────────

WEB = "aaaaaaaa-0000-4000-8000-000000000001"


@pytest.fixture
def fake():
    from nataflow_fake import FakeMCP, Nataflow
    with FakeMCP() as f:
        yield f, Nataflow(f, workspaces=[WEB])


@pytest.mark.regression("44 F11")
def test_sync_kontrak_membuat_task_induk_lalu_membatalkannya(ws, fake):
    from nataflow_fake import enable_sync
    f, nf = fake
    rel = approved(ws)
    assert run(CONTRACT, ws, "sync", "--kontrak", rel)[1]["status"] == "SKIP"
    enable_sync(ws, f.url, extra={"repo": "wms"})
    proc, out = run(CONTRACT, ws, "sync", "--kontrak", rel, "--push")
    assert proc.returncode == 0 and out["segment"] == "nataflow dibuat #1", out
    meta = nf.tasks[0]["metadata"]
    assert meta["source"] == "fullstack" and meta["contract_key"] == rel and meta["be"] == "wms/api"
    assert "## Endpoint" in nf.tasks[0]["description"] and "## Endpoint" not in json.dumps(out)
    assert run(CONTRACT, ws, "sync", "--kontrak", rel, "--push")[1]["segment"] == "nataflow diperbarui #1"
    run(CONTRACT, ws, "cancel", "--kontrak", rel)
    proc, out = run(CONTRACT, ws, "sync", "--kontrak", rel, "--push")
    assert out["segment"] == "nataflow dibatalkan #1" and nf.tasks[0]["status"] == "cancelled"


def test_sync_kontrak_draft_ditolak_tanpa_tulisan(ws, fake):
    from nataflow_fake import enable_sync
    f, _ = fake
    enable_sync(ws, f.url)
    from kontrak_helpers import drafted
    rel = drafted(ws)
    proc, out = run(CONTRACT, ws, "sync", "--kontrak", rel, "--push")
    assert proc.returncode == 1 and "hanya kontrak APPROVED" in out["segment"] and f.writes() == []
