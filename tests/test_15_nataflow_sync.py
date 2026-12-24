"""15 — pustaka sinkron nataflow bersama `skills/_common/nataflow_sync.py` (B1, F1, Q1, A2).

Salinan identik di keempat plugin, config `.claude/nataflow.json`, identitas repo, isi blob `HEAD`, dan diff
dokumen terhadap manifest remote `list_document include_content=false`.
"""
import hashlib
import json

import pytest

from conftest import PLUGINS, REPO, commit, git, load_module, write_files

COPIES = {p: PLUGINS / p / "skills/_common/nataflow_sync.py" for p in ("analyst", "backend", "frontend", "quickdev",
                                                                     "fullstack")}
COPIES["nataflow"] = PLUGINS / "nataflow/skills/create-artifact/scripts/nataflow_sync.py"
WS = "11111111-2222-3333-4444-555555555555"
URL = "https://nataflow.test/mcp"


@pytest.fixture(scope="module")
def ns():
    return load_module(COPIES["backend"], "nataflow_sync_15")


@pytest.mark.regression("15 B1")
def test_salinan_identik_di_kelima_lokasi():
    blobs = {p: path.read_bytes() for p, path in COPIES.items()}
    assert len(set(blobs.values())) == 1, "salinan nataflow_sync.py berbeda antarplugin"


def test_pustaka_bukan_cli():
    """Pustaka tanpa entri CLI: tidak masuk inventaris smoke dan tidak dipanggil skill langsung."""
    assert "__main__" not in COPIES["backend"].read_text(encoding="utf-8")


# ── Config ──────────────────────────────────────────────────────────────────

def test_config_absen_berarti_nonaktif(ns, tmp_path):
    assert ns.load_config(tmp_path) == (None, [])
    assert ns.load_config(tmp_path, "analyst/nataflow.json") == (None, [])


def test_config_sah_diisi_default(ns, tmp_path):
    write_files(tmp_path, {".claude/nataflow.json": json.dumps({"url": URL, "workspaces": {"utama": WS}, "repo": "x/y"})})
    config, problems = ns.load_config(tmp_path)
    assert problems == []
    assert config == {"url": URL, "workspaces": {"utama": WS}, "pic_id": "", "repo": "x/y"}


@pytest.mark.parametrize("raw,needle", [
    ("{", "bukan JSON sah"),
    ("[]", "harus objek JSON"),
    ('{"workspace":"x"}', "kunci `workspace` tidak dikenal"),
    ('{"pic_id":"bukan-uuid"}', "bukan UUID"),
    ('{"url":1}', "harus string"),
    ('{"repo":"a b"}', "memuat spasi"),
])
def test_config_rusak_bukan_absen(ns, tmp_path, raw, needle):
    data = raw if not raw.startswith("{\"") else json.dumps({"url": URL, **json.loads(raw)})
    write_files(tmp_path, {".claude/nataflow.json": data})
    config, problems = ns.load_config(tmp_path)
    assert config is None and len(problems) == 1
    assert problems[0].startswith(".claude/nataflow.json rusak — ") and needle in problems[0]


def test_config_bukan_utf8(ns, tmp_path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude/nataflow.json").write_bytes(b"\xff\xfe{}")
    assert "bukan UTF-8" in ns.load_config(tmp_path)[1][0]


def test_config_lama_diterima_dan_konflik_ditolak(ns, tmp_path):
    legacy = "analyst/nataflow.json"
    write_files(tmp_path, {legacy: json.dumps({"url": URL, "workspaces": {"utama": WS}})})
    assert ns.load_config(tmp_path, legacy)[0]["workspaces"] == {"utama": WS}
    write_files(tmp_path, {".claude/nataflow.json": json.dumps({"workspaces": {"utama": WS}, "url": URL})})
    assert ns.load_config(tmp_path, legacy)[1] == [], "isi efektif sama → bukan konflik"
    write_files(tmp_path, {".claude/nataflow.json": json.dumps({"url": "https://lain.test/mcp"})})
    config, problems = ns.load_config(tmp_path, legacy)
    assert config is None and "berbeda isi" in problems[0]
    write_files(tmp_path, {legacy: "{"})
    assert ns.load_config(tmp_path, legacy)[1][0].startswith("analyst/nataflow.json rusak — ")


@pytest.mark.parametrize("raw,needle", [
    ("{}", "`url` wajib diisi"),
    ('{"url": ""}', "`url` kosong"),
    ('{"url": "api.flow.natakode.id/mcp"}', "harus URL http(s) lengkap"),
    ('{"url": "http://api.flow.natakode.id/mcp"}', "wajib `https://`"),
    ('{"url": "https://u:p@api.flow.natakode.id/mcp"}', "tidak boleh memuat kredensial"),
    ('{"url": "https://api.flow.natakode.id/api/v1"}', "berakhir di path endpoint `/mcp`"),
    ('{"url": "https://api.flow.natakode.id/mcp?key=x"}', "berakhir di path endpoint `/mcp`"),
    ('{"url": "https://api.flow.natakode.id/mcp", "mcp_server": "nataflow-api"}', "`mcp_server` sudah diganti `url`"),
])
def test_url_wajib_dan_tervalidasi(ns, tmp_path, raw, needle):
    write_files(tmp_path, {".claude/nataflow.json": raw})
    config, problems = ns.load_config(tmp_path)
    assert config is None and any(needle in p for p in problems), problems


@pytest.mark.parametrize("url", ["https://api.flow.natakode.id/mcp", "https://h.test/base/mcp/",
                                 "http://localhost:8080/mcp", "http://127.0.0.1:8080/mcp"])
def test_url_sah(ns, tmp_path, url):
    write_files(tmp_path, {".claude/nataflow.json": json.dumps({"url": url})})
    assert ns.load_config(tmp_path)[0]["url"] == url


# ── MCP key `.claude/nataflow.local.json` (fail-closed) ─────────────────────

KEY = "nfk_rahasia_123"
LOCAL = ".claude/nataflow.local.json"


def keyed(root, ignore=True, data=None):
    write_files(root, {LOCAL: json.dumps({"mcp_key": KEY} if data is None else data)})
    if ignore:
        write_files(root, {".gitignore": LOCAL + "\n"})


def test_key_absen_wajib_setup(ns, make_repo):
    key, problems = ns.load_key(make_repo())
    assert key == "" and "tidak ada" in problems[0] and "mcp_key" in problems[0] and ".gitignore" in problems[0]


def test_key_diabaikan_git_dipakai(ns, make_repo):
    root = make_repo()
    keyed(root)
    assert ns.load_key(root) == (KEY, [])


def test_key_tidak_diabaikan_ditolak(ns, make_repo):
    root = make_repo()
    keyed(root, ignore=False)
    key, problems = ns.load_key(root)
    assert key == "" and "tidak diabaikan git" in problems[0] and KEY not in problems[0]


def test_key_ter_track_ditolak_walau_diabaikan(ns, make_repo):
    root = make_repo()
    keyed(root, ignore=False)
    git(root, "add", LOCAL)
    write_files(root, {".gitignore": LOCAL + "\n"})
    key, problems = ns.load_key(root)
    assert key == "" and "ter-track" in problems[0] and "rotasi" in problems[0] and KEY not in problems[0]


def test_key_root_non_git_diizinkan(ns, tmp_path):
    keyed(tmp_path, ignore=False)
    assert ns.load_key(tmp_path) == (KEY, [])


@pytest.mark.parametrize("data,needle", [
    ([], "harus objek JSON"),
    ({"mcp_key": ""}, "`mcp_key` kosong"),
    ({"mcp_key": 7}, "bukan string"),
    ({"mcp_key": "Bearer abc"}, "memuat spasi"),
    ({"mcp_key": KEY, "url": "x"}, "kunci `url` tidak dikenal"),
])
def test_key_rusak_ditolak_tanpa_membocorkan_nilai(ns, make_repo, data, needle):
    root = make_repo()
    keyed(root, data=data)
    key, problems = ns.load_key(root)
    assert key == "" and needle in problems[0] and KEY not in problems[0]


def test_key_bukan_json(ns, make_repo):
    root = make_repo()
    keyed(root)
    write_files(root, {LOCAL: "{rusak"})
    assert "bukan JSON UTF-8 sah" in ns.load_key(root)[1][0]


# ── Identitas repo ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("url,want", [
    ("https://github.com/nataflow/nataflow-api.git", "github.com/nataflow/nataflow-api"),
    ("https://user:tok@GitHub.com/nataflow/nataflow-api", "github.com/nataflow/nataflow-api"),
    ("git@github.com:nataflow/nataflow-api.git", "github.com/nataflow/nataflow-api"),
    ("ssh://git@github.com:22/nataflow/nataflow-api.git/", "github.com/nataflow/nataflow-api"),
    ("/srv/git/app.git", "/srv/git/app"),
    ("file:///srv/git/app.git", "/srv/git/app"),
])
def test_normalize_remote(ns, url, want):
    assert ns.normalize_remote(url) == want


def test_repo_identity_urutan_sumber(ns, make_repo):
    root = make_repo(name="nama-dir")
    config = {"repo": ""}
    assert ns.repo_identity(root, config) == "nama-dir"
    git(root, "remote", "add", "origin", "git@example.com:tim/app.git")
    assert ns.repo_identity(root, config) == "example.com/tim/app"
    assert ns.repo_identity(root, {"repo": "tim/app"}) == "tim/app"


# ── Isi berkas ──────────────────────────────────────────────────────────────

def test_head_text_hanya_isi_ter_commit(ns, make_repo):
    root = make_repo({"td/A.md": "satu\r\n"})
    assert ns.head_text(root, "td/A.md") == (None, ""), "belum ter-commit → tidak didorong"
    sha = commit(root, "init")
    (root / "td/A.md").write_text("disunting\n", encoding="utf-8")
    assert ns.head_text(root, "td/A.md") == ("satu\r\n", ""), "isi HEAD, bukan working tree"
    assert ns.last_commit(root, "td/A.md").startswith(sha)
    (root / "td/B.md").write_bytes(b"\xff\n")
    commit(root, "b", "td/B.md")
    text, problem = ns.head_text(root, "td/B.md")
    assert text is None and "bukan UTF-8" in problem


def test_head_text_bukan_git(ns, tmp_path):
    (tmp_path / "A.md").write_text("x", encoding="utf-8")
    assert ns.head_text(tmp_path, "A.md") == (None, "")
    assert ns.last_commit(tmp_path, "A.md") == ""


def test_removed_text_versi_terakhir(ns, make_repo):
    root = make_repo({"td/HALT.md": "halt v1\n"})
    commit(root, "halt")
    write_files(root, {"td/HALT.md": "halt v2\n"})
    commit(root, "halt 2")
    git(root, "rm", "-q", "td/HALT.md")
    git(root, "commit", "-qm", "cabut halt")
    text, sha = ns.removed_text(root, "td/HALT.md")
    assert text == "halt v2\n" and sha == git(root, "rev-parse", "HEAD").strip()
    assert ns.removed_text(root, "td/tidak-pernah.md") == (None, "")


def test_head_files_langsung_di_bawah_direktori(ns, make_repo):
    root = make_repo({"td/B.md": "b", "td/A.md": "a", "td/.explore/x.md": "x", "td/sub/c.md": "c", "tdx/D.md": "d"})
    commit(root, "init")
    write_files(root, {"td/baru.md": "belum commit"})
    assert ns.head_files(root, "td") == ["A.md", "B.md"]
    assert ns.head_files(root, "td/") == ["A.md", "B.md"]
    assert ns.head_files(root, "tidak-ada") == []


def test_pick_sections(ns):
    text = ("---\nstatus: ACTIVE\n---\n# Judul\n\n## Chain\n- [ ] BRIEF\n\n## Description\nIsi.\n\n"
            "## Success Criteria\n- SC-1\n\n## Counters\n| a |\n")
    assert ns.pick_sections(text, ("Description", "Success Criteria")) == "## Description\nIsi.\n\n## Success Criteria\n- SC-1"
    assert ns.pick_sections(text, ("Tidak Ada",)) == ""


def test_frontmatter_dan_h1(ns):
    text = '---\nstatus: "APPROVED"\nrisk: MAJOR\n---\n\n# Judul Kerja\n\n## Seksi\n'
    assert ns.frontmatter_value(text, "status") == "APPROVED"
    assert ns.frontmatter_value(text, "lane") == ""
    assert ns.h1_title(text) == "Judul Kerja"
    assert ns.frontmatter_value("# tanpa frontmatter\nstatus: X\n", "status") == ""


# ── Argumen tool ────────────────────────────────────────────────────────────

def test_document_sha_sama_dengan_server(ns):
    content = "baris satu\r\nbaris dua — ünïcode\n"
    doc = ns.document("workdir", "TASK.md", "task", content, ns.doc_meta("backenddev", "r", "td/TASK.md", "ACTIVE", "abc"))
    assert doc["content_sha256"] == hashlib.sha256(content.encode("utf-8")).hexdigest()
    assert doc["metadata"] == '{"source":"backenddev","repo":"r","path":"td/TASK.md","status":"ACTIVE","commit":"abc"}'
    assert "reference_id" not in doc and doc["reference_table"] == "workdir"


def test_doc_meta_removed_dan_commit_kosong(ns):
    meta = ns.doc_meta("quickdev", "r", "plan/a.md", removed=True)
    assert meta == {"source": "quickdev", "repo": "r", "path": "plan/a.md", "commit": "", "removed": True}


def test_task_args_repo_hanya_di_create(ns):
    config = {"url": URL, "workspaces": {"utama": WS}, "pic_id": "", "repo": ""}
    args = ns.task_args(config, WS, {"source": "analyst", "ticket_key": "analyst/tickets/2609231400-x"}, "r", "T", "D")
    assert args["lookup"] == {"metadata": '{"source":"analyst","ticket_key":"analyst/tickets/2609231400-x"}'}
    assert list(args["create"]) == ["title", "description", "workspace_id", "metadata"]
    assert json.loads(args["create"]["metadata"])["repo"] == "r"


def test_task_status_tidak_pernah_turun(ns):
    assert ns.task_status("in_progress") == {"status": "in_progress", "from": ["todo"]}
    assert "done" not in ns.task_status("done")["from"]
    assert ns.task_status("") is None


def test_batas_server_diperiksa_lebih_dulu(ns):
    docs = [ns.document("workdir", "k" * 256, "t" * 51, "", {}), ns.document("workdir", "a", "t", "", {}),
            ns.document("workdir", "a", "t", "", {})]
    problems = ns.check_documents(docs)
    assert len(problems) == 3
    assert ns.workdir_problems("k" * 256, "n", "active") and ns.workdir_problems("k", "n", "selesai")
    assert ns.workdir_problems("k", "n", "blocked") == []



@pytest.mark.regression("15 E11")
@pytest.mark.parametrize("value, ok", [("prd", True), ("unit.report", True), ("docs.api", True),
                                       ("PRD", False), ("UNIT_REPORT", False), ("api-doc", False),
                                       ("unit..report", False), (".prd", False), ("prd2", False), ("", False)])
def test_format_type_server_diperiksa(ns, value, ok):
    problems = ns.check_documents([ns.document("workdir", "a", value, "", {})])
    assert (problems == []) is ok, problems


@pytest.mark.regression("15 E11")
def test_type_remote_lama_dinormalkan(ns):
    assert [ns.remote_type(t) for t in ("UNIT_REPORT", " PRD ", "unit.report", None, "")] == [
        "unit.report", "prd", "unit.report", "", ""]

# ── Manifest remote ─────────────────────────────────────────────────────────

def _remote_view(doc, **over):
    view = {"id": "x", "reference_table": "workdir", "reference_id": "w", "key": doc["key"], "type": doc["type"],
            "mimetype": "text/markdown", "content_sha256": doc["content_sha256"].upper(),
            "metadata": json.loads(doc["metadata"]), "created_by_id": "u", "created_at": "t", "updated_at": "t"}
    view.update(over)
    return view


def test_split_remote_aturan_unchanged(ns):
    a = ns.document("workdir", "TASK.md", "task", "a", {"status": "ACTIVE"})
    b = ns.document("workdir", "PRD.md", "prd", "b", {"status": "APPROVED"})
    c = ns.document("workdir", "brief-01-x.md", "brief", "c", {"status": "READY"})
    d = ns.document("workdir", "REPORT.md", "report", "d", {})
    remote_text = json.dumps([_remote_view(a), _remote_view(b, metadata={"status": "DRAFT"}),
                              _remote_view(c, type="LAIN"), {"key": None, "content_sha256": "x"}])
    remote, problems = ns.read_remote("-", remote_text)
    assert problems == [] and set(remote) == {"TASK.md", "PRD.md", "brief-01-x.md"}
    push, same = ns.split_remote([a, b, c, d], remote)
    assert [p["key"] for p in push] == ["PRD.md", "brief-01-x.md", "REPORT.md"] and same == 1


def test_remote_metadata_string_dan_bungkus(ns):
    a = ns.document("workdir", "TASK.md", "task", "a", {"status": "ACTIVE"})
    wrapped = json.dumps({"documents": [_remote_view(a, metadata=a["metadata"])]})
    remote, _ = ns.read_remote("-", wrapped)
    assert ns.split_remote([a], remote) == ([], 1)


@pytest.mark.parametrize("text,needle", [("", "kosong"), ("bukan json", "bukan JSON sah"),
                                          ('{"x":1}', "harus larik"), ("[1]", "bukan objek")])
def test_remote_rusak(ns, text, needle):
    remote, problems = ns.read_remote("-", text)
    assert remote is None and needle in problems[0]


def test_remote_dari_berkas(ns, tmp_path):
    (tmp_path / "r.json").write_text("[]", encoding="utf-8")
    assert ns.read_remote(str(tmp_path / "r.json"), "") == ({}, [])


@pytest.mark.regression("25 R12")
def test_r12_readme_mendokumentasikan_server_nataflow():
    """Ketergantungan ke server `nataflow-api` didokumentasikan untuk setiap plugin yang memakainya."""
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    section = readme.split("## Server nataflow", 1)[1].split("\n## ", 1)[0]
    assert "/mcp" in section and "`url`" in section and ".claude/nataflow.local.json" in section, \
        "29 S7: setup url + key lokal, bukan pendaftaran server MCP di Claude Code"
    assert "claude mcp add" not in section
    users = sorted(p.name for p in PLUGINS.iterdir() if (p / "skills/_common/nataflow_sync.py").is_file())
    users.append("nataflow")
    rows = [l for l in section.splitlines() if l.startswith("| `")]
    for name in users:
        assert any(f"`{name}`" in r.split("|")[1] for r in rows), name
