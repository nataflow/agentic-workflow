"""Langkah 48 — BRD dihapus, PRD dipersempit (D1–D9).

Skrip: chain dua nilai dengan alias baca untuk taskdir lama, hop `BRD` tidak lagi dibaca maupun ditulis.
Prosa: sumbu bisnis jadi gerbang henti, sumber kontrak tersepakati menahan PRD, PRD menyalin sumbernya.
"""
import json

import pytest

from conftest import BE_SKILLS, PLUGINS, TD, be_checks, load_module, run_script, write_files

BACKEND = PLUGINS / "backend"
PL = load_module(BE_SKILLS / "_common" / "precondition_lib.py", "be_precondition_lib_48")
COUNTERS = BE_SKILLS / "analyst/scripts/chain_counters.py"
LEDGER_LAMA = ("## Chain\n\n- [x] BRD   — backend:business-analysis → BRD.md @ APPROVED a1b2c3d4e5f6\n"
               "- [ ] PRD   — backend:system-analysis  → PRD.md\n- [ ] BRIEF — backend:plan             → brief-*.md\n")
PRD = "---\ntitle: Refund\nstatus: DRAFT\n---\n# PRD\n\n## Validation policy\n- x.\n"

pytestmark = pytest.mark.regression("48")


def _read(rel):
    return (BACKEND / rel).read_text(encoding="utf-8")


def _taskdir_lama(repo):
    """Taskdir sebelum 48: `chain: BRD_PRD_BRIEF`, ledger ber-hop `BRD` tercentang, `BRD.md` di disk."""
    task = repo / TD / "TASK.md"
    task.write_text(task.read_text().replace("chain: BRIEF", "chain: BRD_PRD_BRIEF") + "\n" + LEDGER_LAMA)
    write_files(repo, {f"{TD}/BRD.md": "---\ntitle: Refund\nstatus: APPROVED\n---\n# BRD\n"})
    return task


# -- D1: BRD tidak ada lagi -------------------------------------------------------------------------

def test_skill_dan_agent_brd_terhapus():
    assert not (BE_SKILLS / "business-analysis").exists()
    assert not (BACKEND / "agents" / "brd-reviewer.md").exists()
    assert sorted(p.name for p in BE_SKILLS.iterdir() if p.is_dir() and p.name != "_common") == [
        "analyst", "architect", "audit", "debug", "discuss", "document-api", "plan", "profile", "report",
        "system-analysis", "task", "tech-lead", "ticket"]


def test_chain_sah_tinggal_dua():
    assert PL.VALID_CHAINS == ("PRD_BRIEF", "BRIEF")
    assert PL.parse_chain("PRD_BRIEF") == ("PRD_BRIEF", "") and PL.parse_chain("BRIEF") == ("BRIEF", "")
    chain, err = PL.parse_chain("BRD_BRIEF")
    assert chain is None and "PRD_BRIEF | BRIEF" in err and "BRD_PRD_BRIEF" not in err


def test_approve_brd_ditolak(chain_repo):
    _taskdir_lama(chain_repo)
    proc = run_script(BE_SKILLS / "_common/doc_seal.py", "approve", "--taskdir", TD, "--doc", "BRD", "--answer", "-",
                      cwd=chain_repo, stdin="setuju")
    assert proc.returncode == 2 and "invalid choice" in proc.stderr
    assert "approved_seal" not in (chain_repo / TD / "BRD.md").read_text()


def test_brd_baru_tidak_dicerminkan_ke_nataflow(chain_repo):
    """BRD bermaterai pun tidak lagi dipilih; yang sudah tercermin sebelum 48 tetap diperbarui dari disk (E7)."""
    from conftest import NF_URL, commit
    write_files(chain_repo, {".claude/nataflow.json": json.dumps({"url": NF_URL, "repo": "tim/api"})})
    commit(chain_repo, "chore: aktifkan sinkron nataflow")
    brd = "---\nstatus: APPROVED\n---\n# BRD\n"
    write_files(chain_repo, {f"{TD}/BRD.md": brd.replace("status: APPROVED\n",
                                                         f"status: APPROVED\napproved_seal: {PL.doc_seal(brd)}\n")})

    def kunci(remote):
        proc = run_script(BE_SKILLS / "_common/sync_payload.py", "--taskdir", TD, "--remote", "-", "--json",
                          cwd=chain_repo, stdin=json.dumps(remote))
        assert proc.returncode == 0, proc.stdout + proc.stderr
        return {d["key"]: d["type"] for d in json.loads(proc.stdout)["documents"]}

    assert "BRD.md" not in kunci([])
    lama = [{"key": "BRD.md", "type": "brd", "mimetype": "text/markdown", "content_sha256": "0" * 64, "metadata": {}}]
    assert kunci(lama).get("BRD.md") == "brd"


# -- D9: taskdir lama tetap terbaca ---------------------------------------------------------------

def test_chain_lama_dilipat_tidak_pernah_ditulis():
    assert PL.parse_chain("BRD_PRD_BRIEF") == ("PRD_BRIEF", "")
    assert PL.parse_chain(" brd_prd_brief ") == ("PRD_BRIEF", "")
    assert "BRD_PRD_BRIEF" not in PL.VALID_CHAINS


def test_taskdir_lama_approve_prd_dan_ledger_brd_utuh(chain_repo):
    task = _taskdir_lama(chain_repo)
    write_files(chain_repo, {f"{TD}/PRD.md": PRD})
    proc = run_script(BE_SKILLS / "_common/doc_seal.py", "approve", "--taskdir", TD, "--doc", "PRD", "--answer", "-",
                      "--json", cwd=chain_repo, stdin="setuju")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    text = task.read_text()
    assert "- [x] BRD   — backend:business-analysis → BRD.md @ APPROVED a1b2c3d4e5f6" in text, "baris lama tidak disentuh"
    assert "- [x] PRD" in text and "chain: BRD_PRD_BRIEF" in text, "frontmatter lama tidak ditulis ulang"
    c3 = be_checks(chain_repo, "plan/scripts/check_preconditions.py", "--taskdir", TD, "--entry-mode", "PRD")[3]
    assert c3["status"] == "PASS", c3


def test_akar_baru_ber_chain_lama_ditolak(chain_repo):
    _taskdir_lama(chain_repo)
    for fresh, want in ((["--fresh"], True), ([], False)):
        proc = run_script(BE_SKILLS / "_common/validate_doc.py", "--kind", "task", "--taskdir", TD, "--json", *fresh,
                          cwd=chain_repo)
        t8a = next(c for c in json.loads(proc.stdout)["checks"] if c["id"] == "T8a")
        assert ("sudah dicabut" in json.dumps(t8a, ensure_ascii=False)) is want, (fresh, t8a)


def test_counters_hop_brd_lama_ditoleransi(chain_repo):
    task = _taskdir_lama(chain_repo)
    task.write_text(task.read_text() + "\n## Counters\n\n| Kunci | Nilai | Plafon |\n|---|---|---|\n"
                    "| oq_return:BRD | 3 | 2 |\n| review_round:BRD | 2 | 2 |\n")
    check = run_script(COUNTERS, "--taskdir", str(chain_repo / TD), "--check")
    assert check.returncode == 0, check.stdout                          # bukan suntingan tangan, bukan plafon tertembus
    bump = run_script(COUNTERS, "--taskdir", str(chain_repo / TD), "--bump", "review_round:PRD")
    assert bump.returncode == 0, bump.stdout
    assert "| oq_return:BRD | 3 | 2 |" in task.read_text(), "baris lama ikut tertulis ulang apa adanya"
    assert run_script(COUNTERS, "--taskdir", str(chain_repo / TD), "--bump", "reject:BRD").returncode == 1
    assert run_script(COUNTERS, "--taskdir", str(chain_repo / TD), "--reset-hop", "BRD").returncode == 2


# -- D2–D8: prosa ---------------------------------------------------------------------------------

def test_sumbu_bisnis_gerbang_henti():
    rules = _read("skills/analyst/references/chain-rules.md")
    assert "### 1.1 Sumbu bisnis — gerbang henti, bukan hop (48 D2)" in rules
    assert "| aktif | `PRD_BRIEF` | `PRD_CONVERSION` |\n| nol | `BRIEF` | `DIRECT_BRIEF` |" in rules
    analyst = _read("skills/analyst/SKILL.md")
    assert "11. **Aturan bisnis belum disepakati (48 D2)**" in analyst
    assert "### PLANNING CHAIN REPORT — BUTUH_TIKET_ANALYST" in analyst
    assert "- Keputusan user: <aturan>" in _read("skills/task/SKILL.md")
    assert "\n- Keputusan user: <" in _read("skills/task/templates/task-template.md")
    assert "Bervonis `BUTUH_TIKET_ANALYST`" in _read("skills/tech-lead/references/gate-lifecycle.md")
    assert "Butir 11 → user ke `analyst:intake`." in _read("skills/tech-lead/SKILL.md")


def test_sumbu_kontrak_dipersempit():
    rules = _read("skills/analyst/references/chain-rules.md")
    assert "**dan tidak tertulis konkret di sumber kontrak tersepakati**" in rules
    assert "apa pun jenis baris pertama `## Dampak Kontrak`-nya" in rules
    assert "Delta `MAJOR` tanpa sumber tersepakati tetap menerbitkan PRD" in rules
    assert "(48 D4)" in _read("skills/ticket/SKILL.md")
    entry = _read("skills/plan/references/entry-rules.md")
    assert "→ pemicu 1–4 **tidak aktif** untuk endpoint, DTO, field, transisi status" in entry and "(48 D5)" in entry


def test_prd_menyalin_sumber_tersepakati():
    marker = "**Sumber tersepakati disalin, tidak dirundingkan ulang (48 D7).**"
    assert marker in _read("skills/system-analysis/SKILL.md")
    assert marker in _read("skills/system-analysis/templates/prd-template.md")
    assert "8. **Kesamaan dengan Sumber Tersepakati (48 D7)**" in _read("agents/prd-reviewer.md")
    assert "fokus #8" in _read("skills/system-analysis/dispatcher/reviewer.md")
    for rel in ("skills/system-analysis/SKILL.md", "skills/system-analysis/templates/prd-template.md",
                "agents/prd-reviewer.md", "skills/analyst/SKILL.md"):
        assert "source_brd" not in _read(rel) and "BR-DISANGGAH" not in _read(rel), rel


def test_gerbang_penutup_sebelas_predikat():
    analyst = _read("skills/analyst/SKILL.md")
    fase6 = analyst.split("### Fase 6", 1)[1].split("\n## ", 1)[0]
    huruf = [l.split("|")[1].strip() for l in fase6.splitlines() if l.strip().startswith("| ") and "---" not in l]
    huruf = [h for h in huruf if len(h) <= 2 and h[:1].isupper()]
    assert len(huruf) == 11 and not {"C", "H", "H2", "J"} & set(huruf), huruf
    assert "READY_FOR_IMPLEMENTATION (11/11)" in analyst and "15/15" not in analyst
    assert "(11/11 predikat)" in _read("skills/tech-lead/references/gate-scope.md")


def test_prosa_backend_tidak_lagi_menyebut_skill_brd():
    """Sebutan `BRD` yang tersisa hanya catatan baca taskdir lama, di berkas yang terdaftar di sini."""
    boleh = {"README.md", "agents/brief-reviewer.md", "agents/prd-reviewer.md", "skills/analyst/SKILL.md",
             "skills/analyst/references/chain-rules.md", "skills/system-analysis/SKILL.md",
             "skills/task/templates/task-template.md", "skills/tech-lead/references/gate-lifecycle.md"}
    for path in sorted(BACKEND.rglob("*.md")):
        rel = path.relative_to(BACKEND).as_posix()
        if rel.startswith("MIGRATION_"):
            continue
        text = path.read_text(encoding="utf-8")
        assert "business-analysis" not in text and "brd-reviewer" not in text, rel
        assert "BRD" not in text or rel in boleh, rel
