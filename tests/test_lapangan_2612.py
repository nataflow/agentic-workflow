"""Review lapangan 2612 — tiga instruksi yang membuang giliran di sesi nyata, dan langkah profil di skill `planning`.

R1: `--record-round` ditulis tanpa argumen vonis (28 dari 165 panggilan gagal `usage:`).
R2: kuota main loop mewajibkan tool `Glob`/`Grep` yang tidak disediakan sebagian versi Claude Code dan melarang Bash.
R3: subagent mencoba pembaca markdown MCP dari CLAUDE.md user, padahal tidak ada di `tools:`-nya.
"""
import re

import pytest

from conftest import BE_SKILLS, FE_PROFILE_MD, BE_PROFILE_MD, PLUGINS, TD, be_run, brief

ROOT = PLUGINS.parents[1]
FE_SKILLS = PLUGINS / "frontend" / "skills"
PLANNING = ROOT / "skills" / "planning" / "SKILL.md"

KUOTA = [
    BE_SKILLS / "tech-lead/SKILL.md",
    BE_SKILLS / "tech-lead/references/explore-fact.md",
    BE_SKILLS / "tech-lead/references/gate-scope.md",
    BE_SKILLS / "discuss/SKILL.md",
    BE_SKILLS / "plan/references/slicing-and-scan.md",
    BE_SKILLS / "system-analysis/references/analysis-protocol.md",
    FE_SKILLS / "lead/SKILL.md",
    FE_SKILLS / "contract/SKILL.md",
    FE_SKILLS / "plan/SKILL.md",
    FE_SKILLS / "ui-design/SKILL.md",
    FE_SKILLS / "ux-design/SKILL.md",
]
AGENTS = [PLUGINS / "backend/agents" / f"{n}.md" for n in
          ("brief-reviewer", "code-explorer", "code-implementor", "code-reviewer", "prd-reviewer")]
AGENTS += sorted((PLUGINS / "frontend/agents").glob("*.md"))


def _id(path):
    return "/".join(path.relative_to(PLUGINS).parts)


# ---- R1

@pytest.mark.regression("2612 R1")
def test_prosa_record_round_selalu_membawa_vonis():
    hits = [(p, m) for p in (BE_SKILLS / "plan").rglob("*.md")
            for m in re.finditer(r"--record-round(.{0,3})", p.read_text(encoding="utf-8"))]
    assert hits
    assert not [(_id(p), m[0]) for p, m in hits if not m[1].startswith(' "<')]


@pytest.mark.regression("2612 R1")
def test_keluaran_open_round_menyebut_argumen_vonis(chain_repo):
    brief(chain_repo, "01", "lock", "READY")
    out = be_run(chain_repo, "plan/scripts/validate_briefs.py", "--taskdir", TD, "--open-round")
    assert out.returncode == 0, out.stdout + out.stderr
    assert '--record-round "<Approved | Issues Found>"' in out.stdout


# ---- R2

@pytest.mark.regression("2612 R2")
@pytest.mark.parametrize("path", KUOTA, ids=_id)
def test_kuota_main_loop_punya_pengganti_glob_grep(path):
    text = path.read_text(encoding="utf-8")
    assert "git ls-files" in text and "git grep -n" in text
    assert "`Glob`+`Grep`" not in text
    assert not re.search(r"(?:nol|0) `Bash` penelusuran", text)


# ---- R3

@pytest.mark.regression("2612 R3")
@pytest.mark.parametrize("path", AGENTS, ids=_id)
def test_agent_membaca_md_dengan_read(path):
    text = path.read_text(encoding="utf-8")
    tools = re.search(r"^tools: (.+)$", text, re.M)[1]
    assert "Read" in tools and "mcp__" not in tools
    assert text.count("baca `.md` langsung dengan `Read`") == 1


# ---- skill planning

def test_planning_membaca_profil_dan_berkasnya_nyata():
    text = PLANNING.read_text(encoding="utf-8")
    explore = text.split("## 2. Explore", 1)[1].split("## 3. ", 1)[0]
    assert ".claude/profile/backenddev/" in explore and ".claude/profile/frontenddev/" in explore
    assert "Jika profil tidak ada, lanjutkan tanpa profil" in explore
    disebut = set(re.findall(r"`([a-z-]+)\.md`", explore))
    assert {"invariants", "commands"} <= disebut <= set(BE_PROFILE_MD) | set(FE_PROFILE_MD)
    assert "`commands.md`" in text.split("## 5. Validate", 1)[1].split("## 6. ", 1)[0]


def test_planning_menjalankan_perintah_lama_di_background():
    text = PLANNING.read_text(encoding="utf-8")
    validate = text.split("## 5. Validate", 1)[1].split("## 6. ", 1)[0]
    assert "`(background)`" in validate
    eksekusi = text.split("## 8. Setelah Disetujui", 1)[1].split("## Prinsip Utama", 1)[0]
    langkah, lama = eksekusi.split("### Perintah yang Lama", 1)
    assert "hanya sesudah semua background task verifikasi selesai" in langkah
    assert "`run_in_background: true`" in lama and "tunggu notifikasi" in lama
    assert "Jangan memipe keluarannya ke `tail`/`head`" in lama


def test_planning_mewajibkan_suite_penuh_dan_melaporkan_cakupan():
    text = PLANNING.read_text(encoding="utf-8")
    validate = text.split("## 5. Validate", 1)[1].split("## 6. ", 1)[0]
    assert "di **seluruh** folder test" in validate
    assert "beri alasan untuk hasil pencarian yang tidak disesuaikan" in validate
    assert "**Suite penuh wajib** ditulis di bagian F bila kode produksi berubah" in validate
    langkah = text.split("## 8. Setelah Disetujui", 1)[1].split("### Perintah yang Lama", 1)[0]
    verifikasi, sisa = langkah.split("4. **Ringkas**", 1)
    assert "Suite penuh dijalankan sesudah edit terakhir" in verifikasi
    assert "terbukti gagal di commit asal" in verifikasi
    ringkas, tanya = sisa.split("5. **Tanya sekali**", 1)
    assert "verifikasi yang **tidak** dijalankan beserta alasannya" in ringkas
    assert 'jangan hanya menulis "lulus test"' in tanya
