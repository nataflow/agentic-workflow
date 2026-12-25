"""Langkah 46 — perbaikan `frontend:arch-review` sesudah uji lapangan pertama (L1–L5)."""
import json

import pytest

from conftest import FE_SKILLS, fe_profile, load_module, run_script, write_files

SKILL = FE_SKILLS / "arch-review"
MEASURE = SKILL / "scripts" / "measure_structure.py"
M = load_module(MEASURE, "fe_measure_structure_46")


def measure(root, *args):
    proc = run_script(MEASURE, "--root", str(root), "--json", *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def text_of(root):
    return run_script(MEASURE, "--root", str(root)).stdout


@pytest.fixture
def repo(make_repo):
    return lambda files: make_repo({"package.json": "{}", "src/a.ts": "export const a = 1;\n", **files})


# --- L1: duplikasi -------------------------------------------------------------------------------

def list_controller(total, own=()):
    body = [f"  const step{n} = compute(page, {n});" for n in range(total)]
    for at in own:
        body[at] = f"  const own{at} = special({at});"
    return "export function createList() {\n" + "\n".join(body) + "\n}\n"


@pytest.mark.regression("46 L1")
def test_pasangan_terlihat_walau_salinan_ketiga_sudah_berbeda(repo):
    simple = measure(repo({
        "src/features/user/controllers/user.controller.ts": list_controller(30),
        "src/features/example/controllers/example.controller.ts": list_controller(30),
        "src/features/price/controllers/price.controller.ts": list_controller(30, own=range(0, 30, 5))}))["simplicity"]
    assert simple["duplicate_blocks"] == []
    assert [([f.split("/")[2] for f in p["files"]], p["lines"] >= 30) for p in simple["duplicate_pairs"]] == [
        (["example", "user"], True)]


def test_pasangan_pendek_dan_anggota_keluarga_tidak_dilaporkan(repo):
    short = {f"src/features/{n}/utils/{n}.ts": list_controller(15) for n in ("a", "b")}
    assert measure(repo(short))["simplicity"]["duplicate_pairs"] == []


def test_keluarga_tiga_berkas_tidak_diulang_sebagai_pasangan(repo):
    simple = measure(repo({f"src/features/{n}/utils/{n}.ts": list_controller(30) for n in ("a", "b", "c")}))["simplicity"]
    assert len(simple["duplicate_blocks"]) == 1 and simple["duplicate_pairs"] == []


@pytest.mark.regression("46 L1")
def test_aturan_galat_satu_baris_terkumpul_lintas_nama_variabel_dan_format(repo):
    data = measure(repo({
        "src/features/a/c.ts": "const errorMessage = $derived(\n  query.error instanceof Error ? query.error.message : FALLBACK\n);\n",
        "src/features/b/c.ts": "errorMessage = cause instanceof Error ? cause.message : LOAD_FAILED;\n",
        "src/features/c/c.ts": "return result.error instanceof Error\n  ? result.error.message\n  : FALLBACK;\n",
        "src/features/d/c.ts": "x = cause instanceof ApiError && cause.message ? cause.message : FALLBACK;\n"}))
    [rule] = data["simplicity"]["repeated_decisions"]
    assert rule["shape"] == "v1 instanceof Error ? v1.message : CONST" and len(rule["places"]) == 3


@pytest.mark.parametrize("line", [
    "...(name ? { name: name } : {}),", "const label = isOpen ? 'buka' : 'tutup';", "enabled: enabled ? enabled() : true,",
    "const t = mode === 'edit' ? `Ubah ${n}` : `Tambah ${n}`;", "function f(a?: string, b: number) {", "const a = b;"])
def test_bukan_keputusan(line):
    assert M.decision_shape(M.mask(line)) == ""


@pytest.mark.parametrize("a,b,same", [
    ("x = a.b > 0 ? a.b : 0;", "return total > 0 ? total : 0;", True),
    ("x = s === 'paid' ? 'Lunas' : 'Belum';", "x = s === 'void' ? 'Lunas' : 'Belum';", False),
    ("x = isPaid(o) && o.total ? 1 : 0;", "x = isVoid(o) && o.total ? 1 : 0;", False),
    ("x = list.includes(id) && ok ? 1 : 0;", "x = ids.includes(key) && ready ? 1 : 0;", True),
    ("x = a > b ? a : b;", "x = a > b ? b : a;", False),
])
def test_bentuk_keputusan(a, b, same):
    assert (M.decision_shape(a) == M.decision_shape(b)) is same


# --- L2: penjaga batas ---------------------------------------------------------------------------

GROUP = "{ patterns: [{ group: ['$lib/features/**'] }] }"


@pytest.mark.regression("46 L2")
@pytest.mark.parametrize("name,text,found", [
    ("eslint.config.js", f"export default [{{ rules: {{ 'no-restricted-imports': ['error', {GROUP}] }} }}];", True),
    ("eslint.config.mjs", "export default [{ rules: { 'import/no-restricted-paths': ['error', { zones: [{ target: './src/shared', "
                          "from: './src/features' }] }] } }];", True),
    (".eslintrc.json", '{"rules": {"@typescript-eslint/no-restricted-imports": ["error", {"patterns": ["../../*"]}]}}', True),
    ("biome.json", '{"linter": {"rules": {"style": {"noRestrictedImports": {"level": "error", "options": '
                   '{"patterns": [{"group": ["@/features/**"]}]}}}}}}', True),
    ("eslint.config.js", "export default [{ rules: { 'no-restricted-imports': ['error', 'lodash'] } }];", False),
    ("eslint.config.js", f"export default [{{ rules: {{ 'no-restricted-imports': ['off', {GROUP}] }} }}];", False),
    ("eslint.config.js", "export default [{ rules: { 'no-restricted-imports': 'off' }, files: ['src/features/**'] }];", False),
    ("eslint.config.js", f"export default [{{ rules: {{\n// 'no-restricted-imports': ['error', {GROUP}]\n}} }}];", False),
])
def test_penjaga_batas_dari_konfigurasi_lint(repo, name, text, found):
    root = repo({name: text})
    tools = measure(root)["shape"]["boundary_tools"]
    assert bool(tools) is found and all(name in t for t in tools)
    assert ("alat penjaga batas: tidak terdeteksi" in text_of(root)) is not found


@pytest.mark.parametrize("package,found", [("eslint-plugin-import", False), ("eslint-plugin-boundaries", True)])
def test_plugin_import_terpasang_bukan_penjaga(repo, package, found):
    root = repo({"package.json": json.dumps({"devDependencies": {package: "1.0.0"}})})
    assert measure(root)["shape"]["boundary_tools"] == ([package] if found else [])


# --- L3: penamaan --------------------------------------------------------------------------------

@pytest.mark.regression("46 L3")
def test_mutation_setara_query_dan_controller_tanpa_rune(repo):
    files = {f"src/lib/features/{n}/api/{n}.query.ts": "export const x = 1;\n" for n in ("a", "b", "c", "d", "e", "f")}
    files.update({f"src/lib/features/{n}/controllers/{n}.controller.svelte.ts": "export const y = 1;\n" for n in ("a", "b", "c", "d")})
    files.update({"src/lib/features/a/api/create-a.mutation.ts": "export const z = 1;\n",
                  "src/lib/features/b/controllers/session.controller.ts": "export const z = 1;\n",
                  "src/lib/features/c/api/fetcher.ts": "export const z = 1;\n"})
    assert [o["file"] for o in measure(repo(files))["naming"]["outliers"]] == ["src/lib/features/c/api/fetcher.ts"]


# --- L4: profil basi -----------------------------------------------------------------------------

def with_structure(root, features_path, invariant=""):
    base = fe_profile(root, "react-vite", extra={"source_root": "src"})
    directory = root / ".claude/profile/frontenddev"
    (directory / "structure.md").write_text(
        f"# Structure\n\n- **Source Root**: `src/`\n- **Features Path**: `src/features/<fitur>/` — {features_path}\n"
        "- **Shared**: `ghost`\n", encoding="utf-8")
    (directory / "invariants.md").write_text(f"# Invariants\n\n1. Aturan. {invariant}\n", encoding="utf-8")
    return base


FEATURES = {f"src/features/{n}/api/{n}.ts": "export const x = 1;\n" for n in ("auth", "user", "ghost")}


@pytest.mark.regression("46 L4")
def test_fitur_belum_tercatat_dan_bukti_hilang(repo):
    root = repo(FEATURES)
    with_structure(root, "`auth`\n  dan `user`", "Bukti: `src/features/auth/lama.ts#x`, `src/a.ts#a`, `src/<fitur>/x.ts`, `lib/x.ts`.")
    assert measure(root)["profile"] == {"unlisted_features": ["ghost"], "feature_count": None, "missing_symbols": [],
                                        "missing_evidence": ["invariants.md: `src/features/auth/lama.ts`"]}
    text = text_of(root)
    assert "PROFIL BASI: fitur belum tercatat di `structure.md`: ghost; 1 bukti" in text


@pytest.mark.parametrize("listed", ["`auth`, `user`, `ghost`", "3 fitur", "3 fitur, mis. `auth`"])
def test_profil_segar_atau_tidak_merinci_tidak_dituduh(repo, listed):
    root = repo(FEATURES)
    with_structure(root, listed)
    assert measure(root)["profile"] == {"unlisted_features": [], "feature_count": None, "missing_evidence": [],
                                        "missing_symbols": []}
    assert "PROFIL BASI" not in text_of(root)


def test_path_aplikasi_lain_tidak_dibandingkan_dan_tanpa_profil(repo):
    root = repo({**FEATURES, "web/features/x/api/x.ts": "export const x = 1;\n"})
    assert measure(root)["profile"] == {"unlisted_features": [], "feature_count": None, "missing_evidence": [],
                                        "missing_symbols": []}
    with_structure(root, "`auth`, `user`")
    assert measure(root, "--path", "web")["profile"]["unlisted_features"] == []


# --- L5 dan prosa --------------------------------------------------------------------------------

def read(rel):
    return (SKILL / rel).read_text(encoding="utf-8")


@pytest.mark.regression("46 L5")
def test_terbit_ditanyakan_bersama_skala():
    phase1 = read("SKILL.md").split("### Phase 1", 1)[1].split("### Phase 2", 1)[0]
    assert "`write` kosong" in phase1 and "AskUserQuestion" in phase1 and "--write" in phase1


@pytest.mark.regression("46 L5")
def test_template_memuat_kandidat_gugur_dan_tetap_sah(repo):
    block = read("templates/arch-template.md").split("````markdown\n", 1)[1].split("````", 1)[0]
    assert "## Kandidat yang Gugur" in block
    for slot, value in {"<PASS | WARNING | BLOCKED>": "WARNING", "p1: <n>": "p1: 0", "p2: <n>": "p2: 1", "p3: <n>": "p3: 0",
                        "<n> (<x> P1, <y> P2, <z> P3)": "1 (0 P1, 1 P2, 0 P3)", "<judul>": "Aturan galat disalin",
                        "`<file:baris>`": "`src/a.ts:1`", "<kandidat atau kelompoknya>": "`toRowUI` di 4 berkas",
                        "<alasan gugur>": "entitasnya berbeda",
                        "<alasan belum dibuka>": "di atas batas 20 berkas"}.items():
        block = block.replace(slot, value)
    root = repo({})
    rel = "frontenddev/reviews/2612250900-arch-x.md"
    write_files(root, {rel: block})
    proc = run_script(FE_SKILLS / "review/scripts/validate_audit.py", "--root", str(root), "--path", rel)
    assert proc.returncode == 0, proc.stdout


def test_judul_kandidat_di_katalog_sama_dengan_keluaran_skrip(repo):
    text, catalog = text_of(repo({})), read("references/structure-dimensions.md")
    for title in ("Pasangan berkas dengan ≥ 25 baris identik", "Ekspresi keputusan berulang di ≥ 3 berkas"):
        assert f"## {title} (0)" in text and f"`{title}`" in catalog


@pytest.mark.regression("46 L1")
def test_sapuan_di_luar_skrip_wajib():
    phase2 = read("SKILL.md").split("### Phase 2", 1)[1].split("### Phase 3", 1)[0]
    assert "Sapuan di luar skrip" in phase2 and "**Sapuan di luar skrip**" in read("references/structure-dimensions.md")
