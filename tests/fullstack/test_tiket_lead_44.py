"""Langkah 44 Tahap 3–4 — rantai simulasi kontrak → delegasi → taskdir repo, `fullstack:ticket`, penutupan integrasi."""
import json

import pytest

from conftest import PLUGINS, TD, be_checks, run_script
from fullstack_helpers import FS_COMMON, run
from kontrak_helpers import CONTRACT, DELEGATE, FILLED, REPO, approved, child, fill, make_ws, sidik

TIKET = FS_COMMON / "tiket.py"


@pytest.fixture
def ws(tmp_path):
    return make_ws(tmp_path)


TICKET_FILLED = {
    "- <isi: satu fakta kode sekarang per butir, berbukti `<repo>/<path>:<baris>` relatif root multi-repo>":
        "- Handler daftar order `wms/api/internal/order/handler.go:3`\n- Service FE `wms/frontend/src/lib/api/orders.ts:1`",
    "- <isi: keadaan target per butir, menyebut sisi BE atau FE dan permukaan yang berubah; bukan langkah implementasi>":
        "- BE: daftar order menerima filter status\n- FE: layar order punya pilihan filter",
    "- **AC-1**: <isi: hasil yang bisa diverifikasi dari luar, mis. layar, response, data tersimpan>":
        "- **AC-1**: Pengguna memfilter order per status\n- **AC-2**: Filter tersimpan di URL",
}


def fs_ticket(ws, approve=True):
    proc, out = run(TIKET, ws, "new", "--slug", "filter-order", "--title", "Filter order per status",
                    "--request", "tambah filter status di daftar order", "--be", "wms/api", "--fe", "wms/frontend")
    assert proc.returncode == 0, out
    td = out["ticketdir"]
    path = ws / td / "TICKET.md"
    text = path.read_text(encoding="utf-8")
    for old, new_ in TICKET_FILLED.items():
        assert old in text, old
        text = text.replace(old, new_)
    path.write_text(text, encoding="utf-8")
    if approve:
        proc, out = run(TIKET, ws, "approve", "--ticketdir", td)
        assert proc.returncode == 0, out
    return td


# ── fullstack:ticket ─────────────────────────────────────────────────────────

def test_tiket_fullstack_lolos_dan_jadi_sumber_kontrak(ws):
    td = fs_ticket(ws)
    assert run(TIKET, ws, "state")[1]["tickets"][0]["state"] == "READY"
    proc, out = run(CONTRACT, ws, "new", "--slug", "filter-order", "--title", "Filter order",
                    "--ticket", f"{td}/TICKET.md")
    assert proc.returncode == 0, out
    text = (ws / out["kontrak"] / "CONTRACT.md").read_text(encoding="utf-8")
    assert "be: wms/api\n" in text and "fe: wms/frontend\n" in text
    assert run(TIKET, ws, "state")[1]["tickets"][0]["kontrak"] == [out["kontrak"]]


@pytest.mark.parametrize("old, new_, needle", [
    ("- Service FE `wms/frontend/src/lib/api/orders.ts:1`", "- Service FE belum dicek", "tanpa bukti di repo FE"),
    ("- **AC-2**: Filter tersimpan di URL", "- **AC-3**: Filter tersimpan di URL", "1..n"),
    ("- **AC-2**: Filter tersimpan di URL", "- **AC-2**: x\n" + "\n".join(f"- **AC-{n}**: y" for n in range(3, 10)),
     "batas 8"),
])
def test_tiket_fullstack_cacat_ditolak(ws, old, new_, needle):
    td = fs_ticket(ws, approve=False)
    path = ws / td / "TICKET.md"
    path.write_text(path.read_text(encoding="utf-8").replace(old, new_), encoding="utf-8")
    proc, out = run(TIKET, ws, "check", "--ticketdir", td)
    assert proc.returncode == 1 and needle in " ".join(out["problems"]), out


def test_tiket_reopen_memperingatkan_kontrak_pemakai(ws):
    td = fs_ticket(ws)
    run(CONTRACT, ws, "new", "--slug", "filter-order", "--title", "x", "--ticket", f"{td}/TICKET.md")
    proc, out = run(TIKET, ws, "reopen", "--ticketdir", td)
    assert proc.returncode == 0 and "kontrak" in out["warnings"][0]
    assert run(TIKET, ws, "cancel", "--ticketdir", td)[0].returncode == 0
    assert run(TIKET, ws, "state")[1]["tickets"] == []


def test_kontrak_dari_tiket_analyst_wajib_menyebut_repo(ws):
    from kontrak_helpers import analyst_ticket
    proc, out = run(CONTRACT, ws, "new", "--slug", "x", "--title", "x", "--ticket", analyst_ticket(ws))
    assert proc.returncode == 1 and "`--be` dan `--fe` wajib" in out["problems"][0]


# ── rantai simulasi (Tahap 3) ────────────────────────────────────────────────

@pytest.mark.regression("44 F8")
def test_tiket_delegasi_diterima_gerbang_task_backend(ws):
    rel = approved(ws)
    td = child(ws, "BE", rel, "1")
    repo = ws / REPO["BE"]
    c7 = be_checks(repo, "task/scripts/check_preconditions.py", "--root", str(repo), "--taskdir", TD,
                   "--lane", "DIRECT_BRIEF", "--chain", "BRIEF", "--ticket-source", f"{td}/TICKET.md")[7]
    assert c7["status"] == "PASS", c7
    copy = repo / td / "CONTRACT.md"
    copy.write_text(copy.read_text(encoding="utf-8") + "\nsuntingan\n", encoding="utf-8")
    c7 = be_checks(repo, "task/scripts/check_preconditions.py", "--root", str(repo), "--taskdir", TD,
                   "--lane", "DIRECT_BRIEF", "--chain", "BRIEF", "--ticket-source", f"{td}/TICKET.md")[7]
    assert c7["status"] == "FAIL" and "salinan kontrak" in json.dumps(c7)


def bind(ws, side, td, report):
    prefix = "backenddev" if side == "BE" else "frontenddev"
    d = ws / REPO[side] / prefix / "docs" / "2612241000-filter"
    d.mkdir(parents=True, exist_ok=True)
    (d / "TASK.md").write_text(f"---\nstatus: ACTIVE\nticket_source: {td}/TICKET.md\n---\n# x\n", encoding="utf-8")
    if report:
        (d / "REPORT.md").write_text("# r\n", encoding="utf-8")


@pytest.mark.regression("44 F12")
def test_close_menuntut_semua_taskdir_ber_report_lalu_task_induk_done(ws):
    from nataflow_fake import FakeMCP, Nataflow, enable_sync
    rel = approved(ws)
    tds = {"BE": child(ws, "BE", rel, "1"), "FE": child(ws, "FE", rel, "1,2")}
    proc, out = run(DELEGATE, ws, "close", "--kontrak", rel)
    assert proc.returncode == 1 and "belum dikerjakan" in " ".join(out["problems"])
    bind(ws, "BE", tds["BE"], report=True)
    bind(ws, "FE", tds["FE"], report=False)
    proc, out = run(DELEGATE, ws, "close", "--kontrak", rel)
    assert proc.returncode == 1 and "belum ber-REPORT.md" in " ".join(out["problems"])
    bind(ws, "FE", tds["FE"], report=True)
    assert run(DELEGATE, ws, "status")[1]["kontrak"][0]["selesai"] is True
    proc, out = run(DELEGATE, ws, "close", "--kontrak", rel)
    assert proc.returncode == 0, out
    assert run(DELEGATE, ws, "status")[1]["kontrak"][0]["integrasi"] is True
    assert run(CONTRACT, ws, "state")[1]["kontrak"][0]["state"] == "APPROVED", "close di luar segel"
    assert run(DELEGATE, ws, "close", "--kontrak", rel)[0].returncode == 1
    # Lapangan 2612-25: kontrak tertutup tidak lagi diarahkan ke gerbang repo, dan `state` menandainya.
    assert run(CONTRACT, ws, "state")[1]["kontrak"][0]["note"] == "integrasi SELESAI"
    teks = run_script(DELEGATE, "check", "--kontrak", rel, cwd=ws).stdout
    assert "INTEGRASI SELESAI: kontrak ditutup" in teks and "Lanjut:" not in teks
    with FakeMCP() as f:
        nf = Nataflow(f, workspaces=["aaaaaaaa-0000-4000-8000-000000000001"])
        enable_sync(ws, f.url)
        proc, out = run(CONTRACT, ws, "sync", "--kontrak", rel, "--push")
        assert out["segment"] == "nataflow dibuat, done #1", out
        assert nf.tasks[0]["status"] == "done"
