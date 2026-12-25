"""Langkah 47 tahap 1 — uji lapangan arch-review + refaktor: Check C/T brief (V1, V2), segel tuntas dan isi mundur
(V3, V4), arsip taskdir (V5), `.prettierignore` (V6), pesan tolak pagar reviewer (V7), placeholder pola nama (V8),
dan petunjuk galat sinkron (V9)."""
import json

import pytest

from conftest import FE_MINOR_TD, FE_SKILLS, FE_TD, PLUGINS, commit, fe_brief, fe_lib, fe_run, git, load_module, \
    run_script, write_files

VB = "plan/scripts/validate_briefs.py"
STATE = "lead/scripts/taskdir_state.py"
ARCHIVE = "lead/scripts/archive_taskdir.py"
PRETTIER = "profile/scripts/prettier_ignore.py"
B1 = f"{FE_TD}/brief-01-orders-lacak-button.md"
TEST_FILE = "src/features/orders/OrderDetail.test.tsx"


def edit(repo, rel, old, new):
    p = repo / rel
    text = p.read_text(encoding="utf-8")
    assert old in text, (rel, old)
    p.write_text(text.replace(old, new), encoding="utf-8")


def briefs(repo, *args):
    proc = fe_run(repo, VB, "--taskdir", FE_TD, "--json", *args)
    assert "Traceback" not in proc.out, proc.out
    return {c["id"]: c for c in json.loads(proc.stdout)["checks"]}


def details(c) -> str:
    return " ".join([c.get("summary", "")] + list(c.get("details", [])))


def chain(repo, *args, td=FE_MINOR_TD):
    return fe_run(repo, "_common/chain.py", *args, "--taskdir", td)


def state(repo, td=FE_MINOR_TD):
    return json.loads(fe_run(repo, STATE, "--taskdir", td, "--json").stdout)[0]


def outside_commit(repo, name="README.md"):
    """Commit di luar rantai: bukan dokumen, bukan subjek `(<slug>)`."""
    write_files(repo, {name: "catatan\n"})
    return commit(repo, "docs: catatan repo", name)


# ------------------------------------------------------------------ V1 — Check C pada test yang belum ditulis


@pytest.fixture
def lacak(fe_chain_repo):
    fe_brief(fe_chain_repo, "01")
    return fe_chain_repo


@pytest.mark.regression("47 V1")
def test_v1_test_modify_brief_ready_belum_ditagih_nomor_ac(lacak):
    # Berkas test sudah ada di disk (aksi MODIFY) dan belum menyebut AC-1: implementor yang akan menuliskannya.
    write_files(lacak, {TEST_FILE: "test('lama', () => {})\n"})
    edit(lacak, B1, f"| CREATE | `{TEST_FILE}` | — |", f"| MODIFY | `{TEST_FILE}` | `lama` |")
    c = briefs(lacak, "--contract")["C"]
    assert c["status"] == "PASS", c


@pytest.mark.regression("47 V1")
def test_v1_brief_done_tanpa_nomor_ac_tetap_fail(lacak):
    write_files(lacak, {TEST_FILE: "test('lama', () => {})\n"})
    edit(lacak, B1, "status: READY", "status: DONE")
    c = briefs(lacak, "--contract")["C"]
    assert c["status"] == "FAIL" and "AC-1" in details(c), c
    write_files(lacak, {TEST_FILE: "test('AC-1: label Lacak tampil', () => {})\n"})
    assert briefs(lacak, "--contract")["C"]["status"] == "PASS"


# ------------------------------------------------------------------ V2 — pasangan test modul rune


@pytest.mark.regression("47 V2")
@pytest.mark.parametrize("test_name, ok", [("order.controller.test.ts", True),
                                           ("order.controller.svelte.test.ts", True),
                                           ("order.test.ts", False)])
def test_v2_modul_rune_berpasangan_dengan_dua_bentuk_test(lacak, test_name, ok):
    src = "src/features/orders/controllers/order.controller.svelte.ts"
    test = f"src/features/orders/controllers/{test_name}"
    edit(lacak, B1, "  - src/features/orders/OrderDetail.tsx\n  - src/features/orders/OrderDetail.test.tsx\n",
         f"  - {src}\n  - {test}\n")
    edit(lacak, B1, "| MODIFY | `src/features/orders/OrderDetail.tsx` | `OrderDetail` |", f"| CREATE | `{src}` | — |")
    edit(lacak, B1, f"| CREATE | `{TEST_FILE}` | — |", f"| CREATE | `{test}` | — |")
    c = briefs(lacak, "--contract")["T"]
    assert (c["status"] == "PASS") is ok, c


# ------------------------------------------------------------------ V3 — segel tuntas


@pytest.mark.regression("47 V3")
def test_v3_tanpa_segel_commit_luar_rantai_membuka_lagi(fe_minor_chain):
    """Pembanding: perilaku yang diperbaiki segel — tanpa segel, commit README membuat rantai tuntas `PENUTUP`."""
    assert state(fe_minor_chain)["state"] == "TUNTAS"
    outside_commit(fe_minor_chain)
    assert state(fe_minor_chain)["state"] == "PENUTUP"


@pytest.mark.regression("47 V3")
def test_v3_segel_menahan_tuntas_sesudah_commit_apa_pun(fe_minor_chain):
    repo = fe_minor_chain
    r = chain(repo, "seal")
    assert r.returncode == 0 and "CHAIN SEAL" in r.out and "isi mundur" not in r.out, r.out
    events = fe_lib().task_history(repo, FE_MINOR_TD)[0]
    assert events[-1]["kind"] == "tuntas" and "report" in events[-1]["fields"], events[-1]
    outside_commit(repo)
    write_files(repo, {"src/lain.ts": "export const lain = 1;\n"})
    commit(repo, "feat(lain): kerja taskdir lain", "src/lain.ts")
    s = state(repo)
    assert s["state"] == "TUNTAS" and "disegel tuntas" in s["detail"], s
    arch = fe_run(repo, "architect/scripts/check_preconditions.py", "--taskdir", FE_MINOR_TD)
    assert arch.returncode == 0 and "fase=TUNTAS" in arch.out, arch.out
    assert chain(repo, "verify").returncode == 0


@pytest.mark.regression("47 V3")
def test_v3_segel_tidak_mengubah_validasi_laporan(fe_minor_chain):
    assert chain(fe_minor_chain, "seal").returncode == 0
    r = fe_run(fe_minor_chain, "report/scripts/validate_report.py", "--taskdir", FE_MINOR_TD)
    assert r.returncode == 0, r.out


@pytest.mark.regression("47 V3")
def test_v3_segel_dua_kali_dan_kejadian_lain_ditolak_tanpa_perubahan(fe_minor_chain):
    repo = fe_minor_chain
    assert chain(repo, "seal").returncode == 0
    before = (repo / FE_MINOR_TD / "TASK.md").read_bytes()
    for args in (("seal",), ("draft", "--row", "BRIEF"), ("approve", "--row", "BRIEF", "--answer", "setuju"),
                 ("escalate", "--lane", "FAST_FORWARD", "--sections", "architecture", "--reason", "x"),
                 ("amend", "--reason", "x")):
        r = chain(repo, *args)
        assert r.returncode == 1 and "disegel tuntas" in r.out, (args, r.out)
    assert (repo / FE_MINOR_TD / "TASK.md").read_bytes() == before


@pytest.mark.regression("47 V3")
def test_v3_reopen_membuka_segel(fe_minor_chain):
    repo = fe_minor_chain
    assert chain(repo, "seal").returncode == 0
    r = chain(repo, "reopen", "--row", "BRIEF", "--reason", "temuan susulan user")
    assert r.returncode == 0, r.out
    lib = fe_lib()
    assert lib.sealed_event(lib.task_history(repo, FE_MINOR_TD)[0]) is None
    assert state(repo)["state"] != "TUNTAS"


@pytest.mark.regression("47 V3")
@pytest.mark.parametrize("breakage, needle", [
    ("ready", "READY"), ("no_report", "REPORT.md"), ("blocked", "BLOCKED"), ("no_review", "REVIEW.md"),
])
def test_v3_segel_menolak_rantai_yang_belum_selesai(fe_minor_chain, breakage, needle):
    repo, td = fe_minor_chain, fe_minor_chain / FE_MINOR_TD
    if breakage == "ready":
        edit(repo, f"{FE_MINOR_TD}/brief-01-order-button.md", "status: DONE", "status: READY")
    elif breakage == "no_report":
        (td / "REPORT.md").unlink()
    elif breakage == "blocked":
        edit(repo, f"{FE_MINOR_TD}/REVIEW.md", "verdict: PASS", "verdict: BLOCKED")
    else:
        (td / "REVIEW.md").unlink()
    before = (td / "TASK.md").read_bytes()
    r = chain(repo, "seal", "--answer", "segel saja")
    assert r.returncode == 1 and needle in r.out, r.out
    assert (td / "TASK.md").read_bytes() == before


def test_v3_jenis_kejadian_tuntas_terdaftar_dan_segel_dibaca_mundur():
    lib = fe_lib()
    assert lib.HISTORY_KINDS[-1] == "tuntas"
    ev = lambda *kinds: [{"n": i + 1, "kind": k} for i, k in enumerate(kinds)]  # noqa: E731
    assert lib.sealed_event(ev("akar", "approve")) is None
    assert lib.sealed_event(ev("akar", "tuntas"))["n"] == 2
    assert lib.sealed_event(ev("akar", "tuntas", "reopen")) is None
    assert lib.sealed_event(ev("akar", "tuntas", "reopen", "approve", "tuntas"))["n"] == 5


# ------------------------------------------------------------------ V4 — isi mundur


@pytest.mark.regression("47 V4")
def test_v4_review_basi_oleh_commit_luar_rantai_disegel_dengan_jawaban(fe_minor_chain):
    repo = fe_minor_chain
    outside_commit(repo)
    s = state(repo)
    assert s["state"] == "PENUTUP" and "chain.py seal --answer" in s["next"], s
    r = chain(repo, "seal")
    assert r.returncode == 1 and "--answer" in r.out, r.out
    r = chain(repo, "seal", "--answer", "ya, segel semuanya")
    assert r.returncode == 0 and "isi mundur" in r.out, r.out
    event = fe_lib().task_history(repo, FE_MINOR_TD)[0][-1]
    assert event["kind"] == "tuntas" and event["free"] == ("persetujuan", "ya, segel semuanya"), event
    assert state(repo)["state"] == "TUNTAS"


@pytest.mark.regression("47 V4")
def test_v4_commit_rantai_sesudah_review_tidak_pernah_disegel(fe_minor_chain):
    repo = fe_minor_chain
    write_files(repo, {"src/features/order/OrderButton.tsx": "export const OrderButton = () => <button>Beli</button>;\n"})
    commit(repo, "fix(order-checkout): implement unit 02 - label beli", "src/features/order/OrderButton.tsx")
    s = state(repo)
    assert s["state"] == "PENUTUP" and "seal" not in s["next"], s
    r = chain(repo, "seal", "--answer", "segel saja")
    assert r.returncode == 1 and "belum pernah dinilai" in r.out, r.out


# ------------------------------------------------------------------ V5 — arsip


def archive(repo, *names, answer="arsipkan"):
    return fe_run(repo, ARCHIVE, "--taskdir", *names, "--answer", answer, "--json")


@pytest.mark.regression("47 V5")
def test_v5_arsip_memindahkan_tuntas_dan_rusak_lalu_sapuan_bersih(fe_minor_chain):
    repo = fe_minor_chain
    write_files(repo, {"frontenddev/docs/catatan-lama/FLOW.md": "# lama\n"})
    before = sorted(p.name for p in (repo / FE_MINOR_TD).iterdir())
    r = archive(repo, FE_MINOR_TD, "catatan-lama")
    data = json.loads(r.stdout)
    assert r.returncode == 0 and [t["state"] for t in data["taskdirs"]] == ["TUNTAS", "RUSAK"], r.out
    home = repo / "frontenddev/docs/.arsip"
    assert sorted(p.name for p in (home / "2609231200-order-checkout").iterdir()) == before
    assert not (repo / FE_MINOR_TD).exists() and (home / "catatan-lama/FLOW.md").is_file()
    log = (home / "arsip.log").read_text(encoding="utf-8").splitlines()
    assert len(log) == 2 and "TUNTAS · jawaban: arsipkan" in log[0] and "catatan-lama · RUSAK" in log[1], log
    sweep = json.loads(fe_run(repo, STATE, "--all", "--json").stdout)
    assert sweep == [], sweep
    assert git(repo, "status", "--porcelain").strip() == ""


@pytest.mark.regression("47 V5")
def test_v5_taskdir_berjalan_dan_tujuan_terisi_ditolak_tanpa_memindah(fe_chain_repo, fe_minor_chain):
    r = archive(fe_chain_repo, FE_TD)
    assert r.returncode == 1 and "masih berjalan" in json.loads(r.stdout)["error"], r.out
    assert (fe_chain_repo / FE_TD / "TASK.md").is_file()
    repo = fe_minor_chain
    write_files(repo, {"frontenddev/docs/.arsip/2609231200-order-checkout/x.md": "x\n",
                       "frontenddev/docs/lama/FLOW.md": "# lama\n"})
    r = archive(repo, "lama", FE_MINOR_TD)                      # satu gagal → tidak ada yang dipindah
    assert r.returncode == 1 and "tidak pernah menimpa" in json.loads(r.stdout)["error"], r.out
    assert (repo / "frontenddev/docs/lama/FLOW.md").is_file() and (repo / FE_MINOR_TD / "TASK.md").is_file()


@pytest.mark.regression("47 V5")
@pytest.mark.parametrize("name", ["../docs", ".arsip", "a/b", "tidak-ada"])
def test_v5_nama_di_luar_docs_ditolak(fe_minor_chain, name):
    r = archive(fe_minor_chain, name)
    assert r.returncode == 1 and (fe_minor_chain / FE_MINOR_TD / "TASK.md").is_file(), r.out


@pytest.mark.regression("47 V5")
def test_v5_slug_taskdir_terarsip_tetap_terpakai(fe_minor_chain):
    repo = fe_minor_chain
    assert archive(repo, FE_MINOR_TD).returncode == 0
    (repo / "frontenddev/docs/2612251000-order-checkout").mkdir()
    r = fe_run(repo, "task/scripts/check_preconditions.py", "--taskdir", "frontenddev/docs/2612251000-order-checkout",
               "--lane", "HOTFIX_MINOR", "--sections", "-", "--json")
    checks = {c["id"]: c for c in json.loads(r.stdout)["checks"]}
    assert checks[9]["status"] == "FAIL" and ".arsip/2609231200-order-checkout" in checks[9]["summary"], checks[9]


# ------------------------------------------------------------------ V6 — .prettierignore


def prettier(repo, *args):
    r = fe_run(repo, PRETTIER, "--json", *args)
    return json.loads(r.stdout)["status"]


@pytest.mark.regression("47 V6")
def test_v6_baris_ditulis_sekali_dan_gaya_baris_dijaga(make_repo):
    repo = make_repo({"package.json": json.dumps({"devDependencies": {"prettier": "^3"}})})
    assert prettier(repo) == "PERLU" and not (repo / ".prettierignore").exists()
    (repo / ".prettierignore").write_bytes(b"dist\r\nbuild")
    assert prettier(repo, "--write") == "DITULIS"
    assert (repo / ".prettierignore").read_bytes() == b"dist\r\nbuild\r\n/frontenddev/docs/\r\n"
    assert prettier(repo, "--write") == "ADA"
    assert (repo / ".prettierignore").read_bytes().count(b"frontenddev") == 1


@pytest.mark.regression("47 V6")
def test_v6_repo_tanpa_prettier_tidak_disentuh(make_repo):
    repo = make_repo({"package.json": json.dumps({"devDependencies": {"vite": "^6"}})})
    assert prettier(repo, "--write") == "TIDAK_DIPAKAI" and not (repo / ".prettierignore").exists()


@pytest.mark.parametrize("line, ok", [("frontenddev", True), ("/frontenddev/", True), ("frontenddev/docs/**", True),
                                      ("frontenddev/docs/\n!frontenddev/docs", False), ("# frontenddev/docs", False),
                                      ("frontenddev/reviews", False)])
def test_v6_bentuk_baris_yang_sudah_menutup(make_repo, line, ok):
    repo = make_repo({".prettierrc": "{}\n", ".prettierignore": line + "\n"})
    assert fe_lib().uses_prettier(repo)
    assert fe_lib().prettier_ignores_docs(repo) is ok


@pytest.mark.regression("47 V6")
def test_v6_prasyarat_task_memperingatkan_tanpa_menggagalkan(fe_chain_repo):
    repo = fe_chain_repo
    write_files(repo, {".prettierrc": "{}\n", ".claude/nataflow.json": '{"url": "http://x"}\n'})
    commit(repo, "chore: prettier", ".prettierrc", ".claude/nataflow.json")
    args = ("task/scripts/check_preconditions.py", "--taskdir", "frontenddev/docs/2612251000-lain", "--lane",
            "HOTFIX_MINOR", "--sections", "-", "--json")
    c = {x["id"]: x for x in json.loads(fe_run(repo, *args).stdout)["checks"]}[10]
    assert c["status"] == "WARN" and "Prettier" in c["summary"], c
    assert prettier(repo, "--write") == "DITULIS"
    commit(repo, "chore: prettierignore", ".prettierignore")
    c = {x["id"]: x for x in json.loads(fe_run(repo, *args).stdout)["checks"]}[10]
    assert c["status"] == "PASS", c


# ------------------------------------------------------------------ V7 — pesan tolak pagar reviewer

GUARD = PLUGINS / "frontend/hooks/guard_bash.py"


def hook(repo, cmd):
    data = {"cwd": str(repo), "tool_name": "Bash", "tool_input": {"command": cmd}, "hook_event_name": "PreToolUse",
            "agent_type": "frontend:code-reviewer", "agent_id": "a1"}
    return run_script(GUARD, "hook", stdin=json.dumps(data))


@pytest.mark.regression("47 V7")
@pytest.mark.parametrize("cmd, tool", [("git grep -n useOrder", "Grep"), ("grep -rn useOrder src", "Grep"),
                                       ("rg useOrder", "Grep"), ("cat src/a.ts", "Read"), ("find src -name x", "Glob")])
def test_v7_penolakan_menunjuk_tool_pengganti(make_repo, cmd, tool):
    repo = make_repo({"src/a.ts": "x\n"})
    commit(repo, "init")
    r = hook(repo, cmd)
    assert r.returncode == 2 and "DITOLAK" in r.stderr and f"tool `{tool}`" in r.stderr, r.stderr


@pytest.mark.regression("47 V7")
def test_v7_git_baca_tetap_lolos_dan_prosa_reviewer_menyebut_tool_grep(make_repo):
    repo = make_repo({"src/a.ts": "x\n"})
    commit(repo, "init")
    assert hook(repo, "git log --oneline -S useOrder").returncode == 0
    agent = (PLUGINS / "frontend/agents/code-reviewer.md").read_text(encoding="utf-8")
    assert "git grep" in agent and "tool `Grep`" in agent


# ------------------------------------------------------------------ V8 — placeholder pola nama


@pytest.mark.regression("47 V8")
@pytest.mark.parametrize("line, hits", [
    ("pakai `create<Entitas>FilterSource` di tiap fitur", []),
    ("tipe `Array<id>` dan `use<Nama>Query`", []),
    ("berkas `src/features/<slug>/api.ts`", ["<slug>"]),
    ("lihat `<entitas>.service.ts`", ["<entitas>"]),
    ("lihat `brief-<nn>-x.md`", ["<nn>"]),
])
def test_v8_slot_menempel_identifier_bukan_placeholder(line, hits):
    assert fe_lib().find_placeholders(line) == hits


# ------------------------------------------------------------------ V9 — petunjuk galat sinkron


@pytest.mark.regression("47 V9")
def test_v9_invalid_input_diberi_sebab_tipe_dokumen():
    sp = load_module(FE_SKILLS / "_common" / "sync_payload.py", "fe_sync_payload_47")
    fail = {"status": "FAIL", "problems": ["upsert_document: invalid input data"]}
    out = sp.explain_invalid(fail, ["adhoc.review"])
    assert len(out["problems"]) == 2 and "`adhoc.review`" in out["problems"][1] and "document_type" in out["problems"][1]
    assert fail["problems"] == ["upsert_document: invalid input data"]            # masukan tidak dimutasi
    other = {"status": "FAIL", "problems": ["server tak terjangkau"]}
    assert sp.explain_invalid(other, ["adhoc.review"]) == other
    done = {"status": "PASS", "problems": []}
    assert sp.explain_invalid(done, ["adhoc.review"]) == done
    assert sp.REPO_DOCS["review"][1] == "adhoc.review"
