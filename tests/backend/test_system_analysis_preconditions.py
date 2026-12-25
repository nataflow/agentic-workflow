"""Prasyarat `system-analysis`: chain ber-PRD (L5.4, 48 D1/D9), taskdir kanonik (L5.2)."""
import pytest

from conftest import be_checks, be_profile, commit, write_files

TD = "backenddev/docs/2601011200-refund"
SA = "system-analysis/scripts/check_preconditions.py"


@pytest.fixture
def repo(make_repo):
    root = make_repo({f"{TD}/TASK.md": "---\nchain: PRD_BRIEF\n---\n# T\n", "src/a.go": "package a\n"})
    be_profile(root, "go")
    commit(root, "init")
    return root


def sa(repo, td=TD, *extra):
    return be_checks(repo, SA, "--root", str(repo), "--taskdir", td, "--risk-level", "MAJOR", *extra)


def test_chain_prd_brief_lolos(repo):
    c = sa(repo)[1]
    assert c["status"] == "PASS" and "PRD_BRIEF" in c["summary"]


@pytest.mark.parametrize("brd", [
    "---\ntitle: Refund\nrequester: ops\nstatus: DRAFT\n---\n# BRD\n",
    "---\ntitle: Refund\nrequester: ops\nstatus: APPROVED\n---\n# BRD\n",      # APPROVED tanpa materai
    "bukan frontmatter sama sekali\n",
])
def test_brd_lama_di_disk_tidak_dinilai(repo, brd):
    """48 D9: `BRD.md` peninggalan taskdir lama tidak menahan hop PRD, apa pun isinya."""
    write_files(repo, {f"{TD}/BRD.md": brd})
    assert sa(repo)[1]["status"] == "PASS"


def test_chain_lama_dibaca_prd_brief(repo):
    """48 D9: `chain: BRD_PRD_BRIEF` (akar maupun parameter) dibaca sebagai `PRD_BRIEF`."""
    write_files(repo, {f"{TD}/TASK.md": "---\nchain: BRD_PRD_BRIEF\n---\n# T\n"})
    assert sa(repo)[1]["status"] == "PASS"
    assert sa(repo, TD, "--chain", "PRD_BRIEF")[1]["status"] == "PASS"
    assert sa(repo, TD, "--chain", "BRD_PRD_BRIEF")[1]["status"] == "PASS"


def test_chain_brief_bukan_chain_ber_prd(repo):
    write_files(repo, {f"{TD}/TASK.md": "---\nchain: BRIEF\n---\n# T\n"})
    c = sa(repo)[1]
    assert c["status"] == "FAIL" and "bukan chain ber-PRD" in c["summary"]


@pytest.mark.parametrize("td", ["src", ".", "backenddev/docs/2601011200-belum-ada"])
def test_taskdir_bukan_kanonik_ditolak(repo, td):
    assert sa(repo, td)[3]["status"] == "FAIL"


def test_chain_asing_dilaporkan(repo):
    write_files(repo, {f"{TD}/TASK.md": "---\nchain: PRD-BRIEF\n---\n# T\n"})
    c = sa(repo)[1]
    assert c["status"] == "FAIL" and "PRD-BRIEF" in c["summary"]


def test_profil_tanpa_base_branch_ditolak(repo):
    import json
    idx = repo / ".claude/profile/backenddev/index.json"
    data = json.loads(idx.read_text())
    del data["base_branch"]
    idx.write_text(json.dumps(data))
    c = sa(repo)[2]
    assert c["status"] == "FAIL" and "base_branch" in c["summary"]
