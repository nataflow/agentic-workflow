"""42 D1–D4 — `backend:discuss`: diskusi read-only hanya-user, penelusur `discuss-explorer` berbalikan inline, dan
dua pintu keluar (tiket lewat penjaga ukuran `backend:ticket`, atau kesimpulan)."""
import importlib.util
import sys

import pytest

from conftest import BE_SKILLS, PLUGINS

BE = PLUGINS / "backend"
SKILL = BE_SKILLS / "discuss" / "SKILL.md"
AGENT = BE / "agents" / "discuss-explorer.md"
SUMBER = BE / "agents" / "code-explorer.md"
TICKET = BE_SKILLS / "ticket" / "SKILL.md"


def read(path):
    return path.read_text(encoding="utf-8")


def frontmatter(path):
    head, body = read(path).split("---\n", 2)[1:]
    fm = {}
    for line in head.splitlines():
        key, _, value = line.partition(":")
        fm[key.strip()] = value.strip().strip('"')
    return fm, body


def flat(text):
    return " ".join(text.split())


def gate_text():
    key = "_gate_text_be_42"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, BE / "hooks" / "gate_text.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        sys.modules[key] = mod
    return sys.modules[key].RULES


# --- D1: skill hanya-user, bebas gerbang ------------------------------------------------------------

@pytest.mark.regression("42 D1")
def test_d1_skill_hanya_dipanggil_user():
    fm, _ = frontmatter(SKILL)
    assert fm["name"] == "discuss"
    assert fm["disable-model-invocation"] == "true"
    assert "user-invocable" not in fm
    assert not fm["description"].startswith("Dipanggil") and len(fm["description"]) <= 1536
    assert "$ARGUMENTS" in read(SKILL)


@pytest.mark.regression("42 D1")
def test_d1_gerbang_melewatkan_discuss_dan_tetap_enam():
    lewati = gate_text().split("LEWATI hanya enam", 1)[1]
    assert "`/backend:discuss`" in flat(lewati) and "`backend:ticket` atau kesimpulan" in flat(lewati)
    assert lewati.count("\n- ") == 6
    scope = flat(read(BE_SKILLS / "tech-lead" / "references" / "gate-scope.md"))
    assert "`/backend:discuss` yang diketik user termasuk di sini" in scope
    assert "`/backend:discuss`" in read(BE_SKILLS / "tech-lead" / "SKILL.md")


@pytest.mark.regression("42 D1")
def test_d1_read_only_dan_profil():
    text = flat(read(SKILL))
    for tok in ("`.claude/profile/backenddev/index.json`", "`invariants.md`", "`git fetch`/`git pull`", "test runner", "linter",
                "Ragu apakah sebuah perintah mengubah state → anggap mengubah"):
        assert tok in text, tok
    assert "render_prompt.py" not in text and text.count(".explore/") == 1   # hanya alasan larangan code-explorer


# --- D2: penelusur read-only berbalikan inline ------------------------------------------------------

@pytest.mark.regression("42 D2")
def test_d2_agent_read_only_sonnet():
    fm, body = frontmatter(AGENT)
    assert fm["name"] == "discuss-explorer"
    assert [t.strip() for t in fm["tools"].split(",")] == ["Read", "Grep", "Glob"]
    assert fm["model"] == "sonnet" and fm["maxTurns"].isdigit()
    assert "backend:discuss" in fm["description"] and len(fm["description"]) <= 1536
    assert "${CLAUDE_PLUGIN_ROOT}" not in body and "Berkas laporan" not in body


@pytest.mark.regression("42 D2")
def test_d2_balikan_inline_tiga_seksi():
    _, body = frontmatter(AGENT)
    assert "## Discuss Explorer" in body and "Pemanggilan: <n> dari <20 | 40>" in body
    for section in ("### Ditemukan", "#### P1", "### Tidak ditemukan", "### Belum disisir"):
        assert section in body, section
    assert "`ringkas` 20 pemanggilan" in body and "`menyeluruh` 40" in body
    for larangan in ("`.env*`", "Dilarang menulis `path:baris` yang tidak kamu baca", "Read-only."):
        assert larangan in body, larangan


@pytest.mark.regression("42 D2")
def test_d2_jendela_baca_sama_dengan_sumber_backend():
    agent, sumber = read(AGENT), read(SUMBER)
    for angka in ("max(1, L - 15)", "L + 35", "30–50 baris", "100 baris", "120 baris", "3 jendela", "400 baris"):
        assert angka in agent and angka in sumber, angka


@pytest.mark.regression("42 D2")
def test_d2_skill_hanya_mendispatch_discuss_explorer_dengan_slot_agent():
    text = read(SKILL)
    assert "`backend:discuss-explorer`" in text and "Dilarang `backend:code-explorer`" in text
    _, body = frontmatter(AGENT)
    for slot in ("root", "batas", "kedalaman", "konteks", "pertanyaan"):
        assert f"- `{slot}`" in body and f"\n   {slot}:" in text, slot


# --- D3/D4: dua pintu keluar ------------------------------------------------------------------------

@pytest.mark.regression("42 D3")
def test_d3_penjaga_ukuran_selaras_dengan_ticket():
    skill, ticket = flat(read(SKILL)), flat(read(TICKET))
    assert "Fase 3 — Penjaga Ukuran" in ticket and "lebih dari 5 AC" in ticket
    for syarat in ("letak permukaan sudah terbukti", "hanya satu perubahan", "tanpa keputusan bisnis",
                   "bukan gejala bug yang penyebabnya belum diketahui", "paling banyak 5"):
        assert syarat in skill, syarat
    for rute in ("`/backend:tech-lead`", "`/analyst:intake`", "`/backend:debug`", "`/backend:profile`"):
        assert rute in skill, rute


@pytest.mark.regression("42 D3")
def test_d3_izin_dan_pengumuman_keluar():
    text = flat(read(SKILL))
    assert "Yang **tidak** dihitung izin: permintaan dalam teks bebas" in text
    assert "**sebelum** tool pertama yang mengubah state" in text
    assert "tanpa menulis berkas dan tanpa sinkron ke nataflow" in text
    for seksi in ("### Topik", "### Temuan", "### Keputusan", "### Pertanyaan Terbuka", "### Langkah Berikutnya"):
        assert seksi in text, seksi


@pytest.mark.regression("42 D4")
def test_d4_request_tiket_padat_dan_ticket_tidak_berubah():
    text = flat(read(SKILL))
    assert "Panggil `backend:ticket` lewat tool Skill dengan `request` padat" in text
    assert "Rekomendasi yang belum disetujui user tidak masuk `request`" in text
    assert "`request` — string — wajib" in read(TICKET)
