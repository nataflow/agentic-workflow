"""Langkah 47 tahap 2 — refaktor mekanis dan aturan validator: brief `mechanical: true` (V10), skrip pendaratan unit
`land_unit.py` (V11), satu SC memikul beberapa temuan (V12), dan `--rules` (V13)."""
import json
import os
import stat

import pytest

from conftest import FE_SKILLS, FE_TD, PLUGINS, commit, fe_approved_chain, fe_brief, fe_lib, fe_run, git, load_module, \
    write_files

VB = "plan/scripts/validate_briefs.py"
LAND = "architect/scripts/land_unit.py"
B1 = f"{FE_TD}/brief-01-orders-lacak-button.md"
SRC = "src/features/orders/OrderDetail.tsx"
TEST = "src/features/orders/OrderDetail.test.tsx"
COMMANDS = ".claude/profile/frontenddev/commands.md"
POLA = "- **Pola mekanis**: `$lib/api/http` → `#lib/api/http`"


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


def _read(rel):
    return (FE_SKILLS / rel).read_text(encoding="utf-8")


# ------------------------------------------------------------------ V10 — brief mekanis


def wide_brief(repo, n, *, mechanical=True, pola=True, layer="components", action="MODIFY"):
    """brief-01 menyentuh `n` berkas non-test di `src/features/f<i>/<layer>/`, semuanya ber-aksi `action`."""
    files = [f"src/features/f{i}/{layer}/item.ts" for i in range(n)]
    if action == "MODIFY":
        write_files(repo, {f: "export const item = 1;\n" for f in files})
        commit(repo, "chore: berkas refaktor", *files)
    rel = fe_brief(repo, "01")
    edit(repo, rel, f"  - {SRC}\n  - {TEST}\n", "".join(f"  - {f}\n" for f in files))
    edit(repo, rel, f"| MODIFY | `{SRC}` | `OrderDetail` |\n| CREATE | `{TEST}` | — |\n",
         "".join(f"| {action} | `{f}` | {'`item`' if action == 'MODIFY' else '—'} |\n" for f in files))
    if mechanical:
        edit(repo, rel, "status: READY\n", "status: READY\nmechanical: true\n")
    if pola:
        edit(repo, rel, "## 4. Implementation Steps\n", f"## 4. Implementation Steps\n{POLA}\n")
    return rel


@pytest.mark.regression("47 V10")
def test_v10_brief_mekanis_berkuota_dua_puluh(fe_chain_repo):
    wide_brief(fe_chain_repo, 12)
    c = briefs(fe_chain_repo)
    assert c["S"]["status"] == "PASS" and c["L"]["status"] == "PASS" and c["R"]["status"] == "PASS", c


@pytest.mark.regression("47 V10")
def test_v10_tanpa_tanda_mekanis_kuota_tetap_lima(fe_chain_repo):
    wide_brief(fe_chain_repo, 6, mechanical=False)
    c = briefs(fe_chain_repo)["L"]
    assert c["status"] == "FAIL" and "kuota 5" in details(c) and "--rules" in c["action"], c


@pytest.mark.regression("47 V10")
def test_v10_mekanis_pun_berbatas(fe_chain_repo):
    wide_brief(fe_chain_repo, 21)
    c = briefs(fe_chain_repo)["L"]
    assert c["status"] == "FAIL" and "kuota 20 (brief mekanis)" in details(c), c


@pytest.mark.regression("47 V10")
def test_v10_mekanis_tanpa_baris_pola_ditolak(fe_chain_repo):
    wide_brief(fe_chain_repo, 6, pola=False)
    c = briefs(fe_chain_repo)["S"]
    assert c["status"] == "FAIL" and "Pola mekanis" in details(c), c


@pytest.mark.regression("47 V10")
@pytest.mark.parametrize("line", ["- **Pola mekanis**: ganti impor", "- **Pola mekanis**: `a` -> `b`",
                                  "Pola mekanis: `a` → `b`"])
def test_v10_baris_pola_wajib_dua_span_berpanah(fe_chain_repo, line):
    rel = wide_brief(fe_chain_repo, 6)
    edit(fe_chain_repo, rel, POLA, line)
    assert briefs(fe_chain_repo)["S"]["status"] == "FAIL"


@pytest.mark.regression("47 V10")
def test_v10_nilai_mechanical_di_luar_boolean_ditolak(fe_chain_repo):
    rel = wide_brief(fe_chain_repo, 3)
    edit(fe_chain_repo, rel, "mechanical: true", "mechanical: sebagian")
    c = briefs(fe_chain_repo)["S"]
    assert c["status"] == "FAIL" and "`true` atau `false`" in details(c), c


@pytest.mark.regression("47 V10")
def test_v10_check_t_mekanis_hanya_menagih_berkas_create(fe_chain_repo):
    repo = fe_chain_repo
    wide_brief(repo, 6, layer="services")                         # MODIFY logic tanpa test: dijaga suite yang ada
    assert briefs(repo)["T"]["status"] == "PASS"
    edit(repo, B1, "mechanical: true\n", "")                      # brief biasa: tetap ditagih
    edit(repo, B1, POLA + "\n", "")
    assert briefs(repo)["T"]["status"] == "FAIL"


@pytest.mark.regression("47 V10")
def test_v10_logic_baru_di_brief_mekanis_tetap_wajib_ber_test(fe_chain_repo):
    wide_brief(fe_chain_repo, 2, layer="services", action="CREATE")
    c = briefs(fe_chain_repo)["T"]
    assert c["status"] == "FAIL" and "tanpa berkas test pendamping" in details(c), c


def test_v10_prosa_plan_template_dan_reviewer_menyebut_brief_mekanis():
    skill, template = _read("plan/SKILL.md"), _read("plan/templates/brief-template.md")
    reviewer = (PLUGINS / "frontend/agents/doc-reviewer.md").read_text(encoding="utf-8")
    assert "mechanical: true" in skill and "validate_briefs.py --rules" in skill
    assert "mechanical: true" in template and "**Pola mekanis**" in template
    assert "mechanical: true" in reviewer and "Pola mekanis" in reviewer


# ------------------------------------------------------------------ V11 — pendaratan unit


def land(repo, *args, nn="01"):
    return fe_run(repo, LAND, "--taskdir", FE_TD, "--brief", nn, *args)


def implement(repo, body="export function OrderDetail() { return 'Lacak' }\n"):
    """Kerja implementor atas unit 01: MODIFY `OrderDetail`, CREATE test."""
    write_files(repo, {SRC: body, TEST: "test('AC-1: label Lacak', () => {})\n"})


def snapshot(repo):
    return git(repo, "status", "--porcelain", "-uall"), git(repo, "rev-parse", "HEAD"), (repo / B1).read_bytes()


@pytest.mark.regression("47 V11")
def test_v11_check_tidak_mengubah_apa_pun(fe_chain_repo):
    repo = fe_chain_repo
    fe_approved_chain(repo)
    implement(repo)
    before = snapshot(repo)
    r = land(repo, "--check")
    assert r.returncode == 0 and "LAND CHECK: [PASS]" in r.out and "COCOK" in r.out, r.out
    assert snapshot(repo) == before


@pytest.mark.regression("47 V11")
def test_v11_mendaratkan_unit_dengan_subjek_yang_dikenali_rantai(fe_chain_repo):
    repo = fe_chain_repo
    fe_approved_chain(repo)
    implement(repo)
    r = land(repo)
    assert r.returncode == 0 and "LAND UNIT: [PASS] unit 01" in r.out, r.out
    assert git(repo, "log", "-1", "--format=%s").strip() == "feat(orders-lacak): implement unit 01 - orders lacak button"
    assert sorted(git(repo, "show", "--name-only", "--format=", "HEAD").split()) == [TEST, SRC]
    assert fe_lib().read_status(repo / B1) == "DONE" and fe_lib().done_landed(repo, B1)
    assert git(repo, "status", "--porcelain").strip() == ""
    assert "fase=PENUTUP; unit_berikutnya=-" in r.out, r.out
    again = land(repo)
    assert again.returncode == 1 and "sudah mendarat" in again.out, again.out


@pytest.mark.regression("47 V11")
def test_v11_berkas_liar_menghentikan_sebelum_mutasi(fe_chain_repo):
    repo = fe_chain_repo
    fe_brief(repo, "01")
    implement(repo)
    write_files(repo, {"src/liar.ts": "export const liar = 1;\n"})
    before = snapshot(repo)
    r = land(repo)
    assert r.returncode == 1 and "scope tidak lolos" in r.out and "src/liar.ts" in r.out, r.out
    assert snapshot(repo) == before
    assert land(repo, "--check").returncode == 1


TWO_FUNCS = ("export function OrderDetail() {\n  return null\n}\n\n\n\n\n\n"
             "export function Lain() {\n  const a = 1\n  return a\n}\n")


@pytest.mark.regression("47 V11")
def test_v11_hunk_di_luar_anchor_berhenti_sampai_diterima_manual(make_repo):
    lib = load_module(FE_SKILLS / "architect/scripts/land_unit.py", "fe_land_unit_47")
    repo = make_repo({SRC: TWO_FUNCS})
    commit(repo, "init")
    write_files(repo, {SRC: TWO_FUNCS.replace("const a = 1", "const a = 2")})
    rows = lib.anchor_report(repo, [SRC], {SRC: ("MODIFY", "`OrderDetail`")})
    assert rows[0]["verdict"] == "LAIN" and "Lain" in rows[0]["other"][0], rows
    assert lib.anchor_report(repo, [SRC], {SRC: ("MODIFY", "`OrderDetail`, `Lain`")})[0]["verdict"] == "COCOK"
    assert lib.anchor_symbols("`OrderDetail` (ekspor default)") == ["OrderDetail"]
    assert lib.anchor_symbols("OrderDetail dan useOrder") == ["OrderDetail", "useOrder"]


@pytest.mark.regression("47 V11")
def test_v11_anchor_lain_menahan_pendaratan_dan_anchor_ok_mencatat_alasan(fe_chain_repo):
    repo = fe_chain_repo
    write_files(repo, {SRC: TWO_FUNCS})
    commit(repo, "chore: dua fungsi", SRC)
    fe_brief(repo, "01")
    implement(repo, TWO_FUNCS.replace("const a = 1", "const a = 2"))
    before = snapshot(repo)
    r = land(repo)
    assert r.returncode == 1 and "hunk di luar `Anchor`" in r.out and "--anchor-ok" in r.out, r.out
    assert snapshot(repo) == before
    r = land(repo, "--anchor-ok", "helper privat OrderDetail")
    assert r.returncode == 0 and "anchor diterima manual (1 berkas): helper privat OrderDetail" in r.out, r.out


def with_format(repo, script):
    write_files(repo, {"tools/fmt.py": script, "src/tetangga.ts": "export const t = 1;\n"})
    text = (repo / COMMANDS).read_text(encoding="utf-8")
    write_files(repo, {COMMANDS: text + "\n- `format`: `python3 tools/fmt.py` — repo bersih format\n"})
    commit(repo, "chore: formatter", "tools/fmt.py", "src/tetangga.ts", COMMANDS)


FMT_OK = "import sys\nfor p in sys.argv[1:]:\n    open(p, 'a', encoding='utf-8').write('// rapi\\n')\n"


@pytest.mark.regression("47 V11")
def test_v11_format_dijalankan_atas_berkas_unit_saja(fe_chain_repo):
    repo = fe_chain_repo
    with_format(repo, FMT_OK)
    fe_brief(repo, "01")
    implement(repo)
    r = land(repo)
    assert r.returncode == 0 and "format OK" in r.out, r.out
    assert git(repo, "show", f"HEAD:{SRC}").endswith("// rapi\n") and git(repo, "show", f"HEAD:{TEST}").endswith("// rapi\n")
    assert git(repo, "show", "HEAD:src/tetangga.ts") == "export const t = 1;\n"


@pytest.mark.regression("47 V11")
def test_v11_formatter_melebar_dipulihkan_dan_gagal_tidak_menahan(fe_chain_repo):
    repo = fe_chain_repo
    with_format(repo, FMT_OK + "open('src/tetangga.ts', 'a').write('// bocor\\n')\n")
    fe_brief(repo, "01")
    implement(repo)
    r = land(repo)
    assert r.returncode == 0 and "melebar, dipulihkan" in r.out and "src/tetangga.ts" in r.out, r.out
    assert (repo / "src/tetangga.ts").read_text(encoding="utf-8") == "export const t = 1;\n"
    assert sorted(git(repo, "show", "--name-only", "--format=", "HEAD").split()) == [TEST, SRC]


@pytest.mark.regression("47 V11")
def test_v11_formatter_exit_bukan_nol_mendarat_tanpa_format(fe_chain_repo):
    repo = fe_chain_repo
    with_format(repo, "import sys\nprint('tak terurai')\nsys.exit(3)\n")
    fe_brief(repo, "01")
    implement(repo)
    r = land(repo)
    assert r.returncode == 0 and "format GAGAL (exit 3)" in r.out and "tak terurai" in r.out, r.out


@pytest.mark.regression("47 V11")
def test_v11_commit_gagal_mengembalikan_status_dan_index(fe_chain_repo):
    repo = fe_chain_repo
    fe_brief(repo, "01")
    implement(repo)
    hook = repo / ".git/hooks/pre-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text("#!/bin/sh\necho tolak >&2\nexit 1\n", encoding="utf-8")
    os.chmod(hook, hook.stat().st_mode | stat.S_IXUSR)
    head = git(repo, "rev-parse", "HEAD")
    r = land(repo)
    assert r.returncode == 1 and "`git commit` gagal" in r.out, r.out
    assert fe_lib().read_status(repo / B1) == "READY" and git(repo, "rev-parse", "HEAD") == head
    assert git(repo, "diff", "--cached", "--name-only").strip() == ""
    assert (repo / TEST).is_file()                                   # kerja implementor tidak dibuang


@pytest.mark.regression("47 V11")
def test_v11_fase_terputus_didaratkan_tanpa_menulis_status(fe_chain_repo):
    repo = fe_chain_repo
    fe_brief(repo, "01", status="DONE")
    implement(repo)
    r = land(repo)
    assert r.returncode == 0, r.out
    assert fe_lib().done_landed(repo, B1)


@pytest.mark.regression("47 V11")
def test_v11_tree_bersih_create_absen_dan_index_asing_ditolak(fe_chain_repo):
    repo = fe_chain_repo
    fe_brief(repo, "01")
    r = land(repo)
    assert r.returncode == 1 and "belum ada di disk" in r.out, r.out      # test CREATE belum ditulis
    write_files(repo, {"src/asing.ts": "export const a = 1;\n"})
    git(repo, "add", "src/asing.ts")
    implement(repo)
    r = land(repo)
    assert r.returncode == 1 and "index memuat perubahan di luar unit" in r.out, r.out
    assert json.loads(land(repo, "--json").stdout)["status"] == "FAIL"


@pytest.mark.regression("47 V11")
def test_v11_berkas_delete_dihapus_di_commit_unit(fe_chain_repo):
    repo = fe_chain_repo
    old = "src/features/orders/legacy.ts"
    write_files(repo, {old: "export const legacy = 1;\n"})
    commit(repo, "chore: legacy", old)
    rel = fe_brief(repo, "01")
    edit(repo, rel, f"  - {TEST}\n", f"  - {TEST}\n  - {old}\n")
    edit(repo, rel, f"| CREATE | `{TEST}` | — |\n", f"| CREATE | `{TEST}` | — |\n| DELETE | `{old}` | — |\n")
    implement(repo)
    r = land(repo, "--type", "refactor")
    assert r.returncode == 0, r.out
    assert git(repo, "log", "-1", "--format=%s").startswith("refactor(orders-lacak): implement unit 01")
    assert f"D\t{old}" in git(repo, "show", "--name-status", "--format=", "HEAD") and not (repo / old).exists()


def test_v11_prosa_architect_memakai_skrip_pendaratan():
    skill, proto = _read("architect/SKILL.md"), _read("architect/references/execution-protocol.md")
    assert "land_unit.py" in skill and "land_unit.py" in proto and "--anchor-ok" in proto


# ------------------------------------------------------------------ V12 — satu SC memikul beberapa temuan

AUDIT = "frontenddev/reviews/2612250900-arsitektur.md"


def task_with_findings(repo, sc_lines):
    edit(repo, f"{FE_TD}/TASK.md", "created: 2026-09-24\n",
         f"created: 2026-09-24\nfinding_source: {AUDIT}\nfindings: [P2-1, P2-2, P3-1]\n")
    edit(repo, f"{FE_TD}/TASK.md",
         "- [ ] **SC-1**: tombol *Lacak* tampil di detail pesanan — verifikasi: test `OrderDetail.test.tsx` hijau\n",
         sc_lines)
    proc = fe_run(repo, "task/scripts/validate_task.py", "--taskdir", FE_TD, "--amend", "--json")
    return {c["id"]: c for c in json.loads(proc.stdout)["checks"]}[7]


@pytest.mark.regression("47 V12")
def test_v12_satu_sc_memikul_beberapa_temuan(fe_chain_repo):
    c = task_with_findings(fe_chain_repo, (
        "- [ ] **SC-1**: impor `$lib` diganti alias `#lib` di tiga fitur (P2-1, P2-2) — verifikasi: test "
        "`OrderDetail.test.tsx` hijau; > Status: FIXED atas P2-1, P2-2\n"
        "- [ ] **SC-2**: berkas yatim dihapus (P3-1) — verifikasi: diff `src/features` tanpa berkas itu; "
        "> Status: FIXED atas P3-1\n"))
    assert c["status"] == "PASS", c


@pytest.mark.regression("47 V12")
def test_v12_temuan_tetap_tepat_satu_pemikul(fe_chain_repo):
    c = task_with_findings(fe_chain_repo, (
        "- [ ] **SC-1**: impor diganti (P2-1, P2-2) — verifikasi: test `OrderDetail.test.tsx` hijau; "
        "> Status: FIXED atas P2-1, P2-2\n"
        "- [ ] **SC-2**: impor diganti lagi (P2-2) — verifikasi: test `OrderDetail.test.tsx` hijau; "
        "> Status: FIXED atas P2-2\n"))
    assert c["status"] == "FAIL" and "P2-2 dipikul 2 butir" in c["summary"] and "P3-1 dipikul 0 butir" in c["summary"], c


def test_v12_prosa_task_tidak_lagi_melarang_gabungan():
    skill = _read("task/SKILL.md")
    assert "Dilarang menggabungkan dua temuan" not in skill
    assert "satu paket kerja" in skill and "validate_task.py --rules" in skill
    assert "batas 7" in _read("lead/references/permintaan-baru.md")


# ------------------------------------------------------------------ V13 — --rules

RULES = [("plan/scripts/validate_briefs.py", ["mechanical: true", "kuota 5", ": 20;", "· deteksi `<pola> @ <glob>`",
                                              "`services/`", "x.svelte.test.ts"]),
         ("task/scripts/validate_task.py", ["1–7 butir aktif", "> Status: FIXED", "QA manual: <langkah>"]),
         ("review/scripts/validate_audit.py", ["AUDIT_REVIEW", "OBSOLETE <YYYY-MM-DD>", "- **Location**:"])]


@pytest.mark.regression("47 V13")
@pytest.mark.parametrize("script, needles", RULES, ids=[r[0].split("/")[-1] for r in RULES])
def test_v13_rules_mencetak_aturan_tanpa_taskdir(make_repo, script, needles):
    repo = make_repo({"a.txt": "x\n"}, git_init=False)                # bahkan di luar repo git
    r = fe_run(repo, script, "--rules")
    assert r.returncode == 0 and r.out.startswith(f"ATURAN {script.split('/')[-1]}"), r.out
    for needle in needles:
        assert needle in r.out, (needle, r.out)
    data = json.loads(fe_run(repo, script, "--rules", "--json").stdout)
    assert data["script"] == script.split("/")[-1] and len(data["rules"]) >= 5


@pytest.mark.regression("47 V13")
def test_v13_aturan_dibaca_dari_konstanta_bukan_teks_tetap():
    vb = load_module(FE_SKILLS / VB, "fe_validate_briefs_47")
    vb.MECHANICAL_MAX_FILES, vb.TEST_REQUIRED_DIRS = 33, ("usecases/",)
    text = " ".join(rule for _, rule in vb.rules())
    assert ": 33;" in text and "`usecases/`" in text and "`services/`" not in text
    vt = load_module(FE_SKILLS / "task/scripts/validate_task.py", "fe_validate_task_47")
    vt.MAX_ACTIVE_SC = 9
    assert "1–9 butir aktif" in " ".join(rule for _, rule in vt.rules())
    assert vb.DRIFT_ROW.match("- axios langsung → apiClient · deteksi `from 'axios'` @ `src/**/*.ts`")
    assert vb.DRIFT_ROW.match(vb.DRIFT_FORMAT.replace("<pola> @ <glob>", "x @ src/**"))


@pytest.mark.regression("47 V13")
@pytest.mark.parametrize("script", [r[0] for r in RULES])
def test_v13_tanpa_rules_argumen_sasaran_tetap_wajib(make_repo, script):
    r = fe_run(make_repo({"a.txt": "x\n"}), script)
    assert r.returncode == 2 and "wajib" in r.out, r.out


def test_v13_prosa_merujuk_rules_bukan_membaca_skrip():
    assert "validate_briefs.py --rules" in _read("profile/SKILL.md")
    assert "validate_audit.py --rules" in _read("arch-review/SKILL.md")
    assert "validate_audit.py --rules" in _read("review/SKILL.md")
