"""Langkah 45 — `frontend:arch-review`: pengukur struktur, prasyarat, standar skala, dan penamaan Inggris."""
import json

import pytest

from conftest import FE_SKILLS, PLUGINS, commit, fe_profile, git, load_module, run_script, write_files

SKILL = FE_SKILLS / "arch-review"
MEASURE = SKILL / "scripts" / "measure_structure.py"
PRE = SKILL / "scripts" / "check_preconditions.py"
VALIDATE = FE_SKILLS / "review" / "scripts" / "validate_audit.py"
M = load_module(MEASURE, "fe_measure_structure_45")

TSCONFIG = """{
  // komentar dan koma penutup sah di tsconfig
  "compilerOptions": { "baseUrl": ".", "paths": { "@/*": ["./src/*"], }, },
}
"""


def measure(root, *args):
    proc = run_script(MEASURE, "--root", str(root), "--json", *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


@pytest.fixture
def repo(make_repo):
    def _make(files, tsconfig=TSCONFIG):
        root = make_repo({"package.json": "{}", "tsconfig.json": tsconfig, **files})
        return root
    return _make


# --- Impor -----------------------------------------------------------------------------------------

@pytest.mark.parametrize("code,spec,names,type_only", [
    ("import { a, b as c } from './x';", "./x", ("a", "b"), False),
    ("import D, { a } from './x'", "./x", ("a", "D"), False),
    ("import * as x from './x';", "./x", ("*",), False),
    ("import type { A } from './x';", "./x", ("A",), True),
    ("import { type A, type B } from './x';", "./x", ("A", "B"), True),
    ("import { type A, b } from './x';", "./x", ("A", "b"), False),
    ("import {\n  a,\n  // catatan\n  b,\n} from './x';", "./x", ("a", "b"), False),
    ("export { a } from './x';", "./x", ("a",), False),
    ("export * from './x';", "./x", ("*",), False),
    ("import './x';", "./x", (), False),
    ("const p = import('./x');", "./x", (), False),
    ("import type from './x';", "./x", ("type",), False),
])
def test_bentuk_impor(code, spec, names, type_only):
    refs, dynamic = M.parse_imports(M.mask(code))
    assert [(r.spec, r.names, r.type_only) for r in refs] == [(spec, names, type_only)] and dynamic == []


@pytest.mark.parametrize("code", [
    "// import { a } from './x';",
    "/* import { a } from './x'; */",
    "const doc = `import { a } from './x'`;",
    "const re = /['\"`]/; // import { a } from './x'",
])
def test_impor_di_komentar_dan_template_diabaikan(code):
    assert M.parse_imports(M.mask(code)) == ([], [])


def test_regex_berisi_kutip_tidak_menelan_impor_sesudahnya():
    code = "const re = /[`'\"]/g;\nfunction f() { return /`/ }\nimport { a } from './x';\n"
    refs, _ = M.parse_imports(M.mask(code))
    assert [(r.line, r.spec) for r in refs] == [(3, "./x")]


def test_impor_dinamis_dilaporkan(repo):
    data = measure(repo({"src/a.ts": "export const l = (n: string) => import(n);\n"}))
    assert data["coverage"]["dynamic_imports"] == ["src/a.ts:1"]


def test_svelte_hanya_script_dan_nomor_baris_tetap(repo):
    root = repo({"src/lib/features/a/components/A.svelte":
                 "<p>import { x } from './hilang'</p>\n<script lang=\"ts\">\n  import { b } from '$lib/features/b/view-model/b.vm';\n</script>\n",
                 "src/lib/features/b/view-model/b.vm.ts": "export const b = 1;\n"})
    data = measure(root)
    assert data["coverage"]["unresolved"] == []
    assert data["modules"]["cross_feature"][0]["evidence"][0]["at"] == "src/lib/features/a/components/A.svelte:3"


def test_alias_extends_baseurl_js_index_dan_aset(repo):
    root = repo({
        "tsconfig.json": '{"extends": "./tsconfig.base"}',
        "tsconfig.base.json": TSCONFIG,
        "src/a.ts": "import x from '@/b.js';\nimport y from '@/dir';\nimport z from '@/hilang';\nimport css from './a.css';\n"
                    "import react from 'react';\nimport q from './b?raw';\n",
        "src/b.ts": "export default 1;\n", "src/dir/index.ts": "export default 1;\n", "src/a.css": "a{}\n"})
    data = measure(root)
    assert data["coverage"]["unresolved"] == ["src/a.ts:3 `@/hilang`"] and data["coverage"]["imports"] == 6


@pytest.mark.parametrize("alias", [
    "{ '~': path.resolve(__dirname, './src') }", "{ '~': './src' }", "{ '~/*': './src/*' }", "{ '~': __dirname + '/src' }",
    "{ '~': fileURLToPath(new URL('./src', import.meta.url)) }", "{ x: './y', '~': resolve('src') }",
    "[{ find: '~', replacement: path.resolve(__dirname, 'src') }]"])
def test_alias_vite_dan_paket_workspace(repo, alias):
    root = repo({
        "vite.config.ts": f"export default {{ resolve: {{ alias: {alias} }} }}\n",
        "packages/ui/package.json": '{"name": "@x/ui"}', "packages/ui/src/index.ts": "export const B = 1;\n",
        "src/a.ts": "import { b } from '~/b';\nimport { B } from '@x/ui';\n", "src/b.ts": "export const b = 1;\n"},
        tsconfig="{}")
    assert measure(root)["coverage"]["unresolved"] == []


# --- Batas modul -----------------------------------------------------------------------------------

def feature_files(**bodies):
    return {f"src/features/{name}/hooks/use{name.title()}.ts": body for name, body in bodies.items()}


def test_saling_impor_dan_siklus(repo):
    data = measure(repo(feature_files(
        order="import { useCart } from '@/features/cart/hooks/useCart';\nexport const useOrder = 1;\n",
        cart="import { useOrder } from '@/features/order/hooks/useOrder';\nexport const useCart = 1;\n")))
    mutual = data["modules"]["mutual_features"]
    assert [m["features"] for m in mutual] == [["cart", "order"]]
    assert {e["from"] for e in mutual[0]["evidence"]} == {"cart", "order"}
    assert data["modules"]["feature_cycles"] == [["cart", "order"]]
    assert data["modules"]["file_cycles"] == [["src/features/cart/hooks/useCart.ts", "src/features/order/hooks/useOrder.ts"]]


@pytest.mark.parametrize("line,kind", [
    ("import type { Order } from '@/features/order/hooks/useOrder';", "type"),
    ("import { ORDER_KEYS } from '@/features/order/hooks/useOrder';", "keys"),
])
def test_tipe_dan_query_key_bukan_saling_impor(repo, line, kind):
    data = measure(repo(feature_files(
        order="import { useCart } from '@/features/cart/hooks/useCart';\nexport const ORDER_KEYS = {};\n",
        cart=line + "\nexport const useCart = 1;\n")))
    assert data["modules"]["mutual_features"] == [] and data["modules"]["feature_cycles"] == []
    assert {k for p in data["modules"]["cross_feature"] if p["from"] == "cart" for k in p["kinds"]} == {kind}


def test_cangkang_aplikasi_bukan_shared(repo):
    files = feature_files(order="export const useOrder = 1;\n")
    line = "import { useOrder } from '@/features/order/hooks/useOrder';\n"
    data = measure(repo({**files, "src/App.tsx": line, "src/router/index.ts": line, "src/shared/utils/x.ts": line}))
    assert [e["at"] for e in data["modules"]["shared_to_feature"]] == ["src/shared/utils/x.ts:1"]


def test_pages_boleh_menggabungkan_fitur_tetapi_fitur_tidak(repo):
    body = "".join(f"import {{ use{n.title()} }} from '@/features/{n}/hooks/use{n.title()}';\n" for n in ("a", "b", "c"))
    leaf = {n: f"export const use{n.title()} = 1;\n" for n in ("a", "b", "c")}
    data = measure(repo({**feature_files(**leaf, d=body), "src/pages/home/HomePage.tsx": body}))
    assert [f["file"] for f in data["responsibility"]["large_or_composing"]] == ["src/features/d/hooks/useD.ts"]
    assert data["shape"]["composition_layer"] is True


def test_fitur_tersebar_dan_ikon_shared(repo):
    data = measure(repo({"src/lib/features/projects/dto/project.dto.ts": "export interface P { id: string }\n",
                         "src/lib/api/projects.ts": "export const f = 1;\n",
                         "src/lib/components/projects/Card.svelte": "<p></p>\n",
                         "src/lib/components/ui/Project.svelte": "<p></p>\n"}))
    assert data["structure"]["scattered_features"] == [
        {"feature": "projects", "places": ["(folder fitur)", "src/lib/api", "src/lib/components/projects"]}]


def test_berkas_test_dilewati(repo):
    root = repo({**feature_files(order="export const useOrder = 1;\n", cart="export const useCart = 1;\n"),
                 "src/features/order/hooks/useOrder.test.ts": "import { useCart } from '@/features/cart/hooks/useCart';\n"})
    data = measure(root)
    assert data["coverage"]["test_files_skipped"] == 1 and data["modules"]["cross_feature"] == []


# --- Penamaan --------------------------------------------------------------------------------------

def test_nama_indonesia_dan_konsep_ganda(repo):
    data = measure(repo({
        "src/features/pesanan/hooks/usePesanan.ts": "export function usePesanan(jumlahBarang: number) { return jumlahBarang; }\n",
        "src/features/cart/hooks/useCart.ts": "export const orderTotal = 1;\nconst { nama: customerName } = x;\n"}))
    words = {w["word"]: w for w in data["naming"]["indonesian"]}
    assert set(words) == {"pesanan", "jumlah", "barang"}
    assert words["pesanan"]["also_named"] == ["order"] and words["barang"]["also_named"] == []


def test_dto_teks_ui_komentar_dan_istilah_lokal_dikecualikan(repo):
    data = measure(repo({
        "src/features/customer/dto/customer.dto.ts": "export interface CustomerDTO { nama_pelanggan: string; alamat: string }\n",
        "src/features/customer/hooks/useCustomer.ts":
            "// simpan pelanggan\nexport const npwp = 'Simpan pesanan';\nconst { alamat } = dto;\nconst label = `Hapus tugas`;\n"
            "const kelurahan = 1;\n",
        "src/features/customer/components/Form.tsx": "export const Form = () => <p>Simpan nama pelanggan</p>;\n"}))
    assert data["naming"]["indonesian"] == []


def test_kosakata_tidak_memuat_kata_inggris():
    english = {"data", "status", "total", "detail", "format", "menu", "admin", "bank", "main", "item", "order", "user",
               "type", "date", "list", "page", "name", "code", "price", "stock", "local", "model", "video", "filter"}
    assert not english & set(M.INDONESIAN_WORDS)
    assert not {"npwp", "nik", "kelurahan", "kecamatan", "kabupaten"} & set(M.INDONESIAN_WORDS)


def test_nama_berkas_menyimpang_hanya_di_folder_fitur(repo):
    files = {f"src/features/{n}/api/{n}.query.ts": "export const x = 1;\n" for n in ("a", "b", "c", "d")}
    data = measure(repo({**files, "src/features/e/api/fetchE.ts": "export const x = 1;\n",
                         "src/shared/api/client.ts": "export const x = 1;\n"}))
    assert [o["file"] for o in data["naming"]["outliers"]] == ["src/features/e/api/fetchE.ts"]


# --- Kesederhanaan ---------------------------------------------------------------------------------

def test_controller_penerus_dan_yang_berlogika(repo):
    thin = "export const useAPage = () => {\n  const { data } = useAQuery();\n  return { data };\n};\n"
    logic = "export const useBPage = () => {\n  const { data } = useBQuery();\n  return { data: isAdmin && data };\n};\n"
    data = measure(repo({"src/features/a/hooks/useAPage.ts": thin, "src/features/b/hooks/useBPage.ts": logic}))
    assert [t["file"] for t in data["simplicity"]["thin_controllers"]] == ["src/features/a/hooks/useAPage.ts"]


def test_blok_dan_fungsi_berulang_getter_diabaikan(repo):
    rule = "export function toTier(points: number) {\n" + "".join(
        f"  if (points > {n}00) results.push(computeTier(points, {n}));\n" for n in range(12)) + "}\n"
    getters = "export const box = {\n" + "".join(f"  get field{n}() {{\n    return field{n};\n  }},\n" for n in range(12)) + "};\n"
    files = {f"src/features/{n}/utils/{n}.ts": rule + getters for n in ("a", "b", "c")}
    simple = measure(repo(files))["simplicity"]
    assert [r["name"] for r in simple["repeated_functions"]] == ["toTier"]
    assert [len(b["files"]) for b in simple["duplicate_blocks"]] == [3]


# --- Skala, sumber, kegagalan ----------------------------------------------------------------------

@pytest.mark.parametrize("args,scale", [((2, 0, 0, 20), "small"), ((4, 0, 0, 20), "medium"), ((2, 0, 1, 20), "medium"),
                                        ((0, 0, 0, 200), "medium"), ((16, 0, 0, 20), "large"), ((1, 2, 0, 20), "large")])
def test_usulan_skala(args, scale):
    assert M.suggest_scale(*args)[0] == scale


def test_source_root_dari_profil_lalu_path(repo):
    root = repo({"web/a.ts": "export const a = 1;\n", "src/b.ts": "export const b = 1;\n"})
    fe_profile(root, "react-vite", extra={"source_root": "web"})
    assert measure(root)["source_root"] == "web" and measure(root, "--path", "src")["source_root"] == "src"


@pytest.mark.parametrize("path", ["../luar", "tidak-ada", "kosong"])
def test_tidak_terukur_fail_json(repo, path):
    root = repo({"src/a.ts": "x\n", "kosong/a.md": "x\n"})
    (root.parent / "luar").mkdir()
    proc = run_script(MEASURE, "--root", str(root), "--path", path, "--json")
    assert proc.returncode == 1 and json.loads(proc.stdout)["status"] == "FAIL"


def test_read_only_dan_daftar_terpotong_disebut(repo):
    root = repo({f"src/features/f{n}/hooks/useF{n}.ts": "import x from '@/hilang';\n" for n in range(6)})
    commit(root, "chore: awal")
    text = run_script(MEASURE, "--root", str(root), "--limit", "2").stdout
    assert "## Impor tak terselesaikan (6)" in text and "… 4 lagi" in text and "kandidat" in text
    assert git(root, "status", "--porcelain") == ""


# --- Prasyarat dan laporan -------------------------------------------------------------------------

@pytest.fixture
def profiled(repo):
    root = repo({"src/a.ts": "export const a = 1;\n"})
    fe_profile(root, "react-vite")
    commit(root, "chore: awal")
    return root


def test_prasyarat_pass(profiled):
    proc = run_script(PRE, "--root", str(profiled), "--scale", "medium", "--write", "--json")
    assert proc.returncode == 0 and json.loads(proc.stdout)["total_count"] == 7


@pytest.mark.parametrize("args,cid", [(("--path", ".."), 1), (("--path", "src/a.ts"), 1), (("--scale", "besar"), 5)])
def test_prasyarat_fail(profiled, args, cid):
    proc = run_script(PRE, "--root", str(profiled), *args, "--json")
    assert proc.returncode == 1
    assert [c["id"] for c in json.loads(proc.stdout)["checks"] if c["status"] == "FAIL"] == [cid]


def test_prasyarat_tree_kotor_hanya_saat_write(profiled):
    write_files(profiled, {"src/b.ts": "b\n"})
    assert run_script(PRE, "--root", str(profiled)).returncode == 0
    assert run_script(PRE, "--root", str(profiled), "--write").returncode == 1


def test_laporan_lolos_validator_dan_sah_sebagai_dokumen_repo(profiled):
    template = (SKILL / "templates/arch-template.md").read_text(encoding="utf-8")
    text = template.split("````markdown\n", 1)[1].split("````", 1)[0]
    for slot, value in {"<PASS | WARNING | BLOCKED>": "WARNING", "p1: <n>": "p1: 0", "p2: <n>": "p2: 1", "p3: <n>": "p3: 0",
                        "<n> (<x> P1, <y> P2, <z> P3)": "1 (0 P1, 1 P2, 0 P3)", "<judul>": "Fitur saling impor",
                        "`<file:baris>`": "`src/a.ts:1`", "<YYYY-MM-DD>": "2026-12-24"}.items():
        text = text.replace(slot, value)
    rel = "frontenddev/reviews/2612240900-arch-x.md"
    write_files(profiled, {rel: text})
    proc = run_script(VALIDATE, "--root", str(profiled), "--path", rel)
    assert proc.returncode == 0, proc.stdout


# --- Prosa -----------------------------------------------------------------------------------------

def read(path):
    return path.read_text(encoding="utf-8")


def test_standar_satu_rumah_dibaca_perancang_dan_auditor():
    patterns = read(FE_SKILLS / "contract/references/layer-patterns.md")
    assert "## 4. Skala & Batas Modul" in patterns and "## 5. Penamaan" in patterns
    for rel in ("contract/SKILL.md", "arch-review/SKILL.md", "arch-review/references/structure-dimensions.md"):
        assert "layer-patterns.md" in read(FE_SKILLS / rel)
    assert all(f"`{s}`" in patterns and s in read(SKILL / "SKILL.md") for s in ("small", "medium", "large"))


def test_nextjs_tidak_memakai_src_pages():
    assert "src/views/" in read(FE_SKILLS / "contract/references/layer-patterns.md")


@pytest.mark.parametrize("rel", ["agents/contract-reviewer.md", "agents/code-implementor.md", "skills/contract/SKILL.md"])
def test_penamaan_inggris_ditegakkan_di_tiga_titik(rel):
    text = read(PLUGINS / "frontend" / rel)
    assert "DTO" in text and ("berbahasa Inggris" in text or "berbahasa Indonesia" in text)


def test_lane_review_audit_memilah_dua_skill():
    for rel in ("lead/references/permintaan-baru.md", "lead/references/lane-routing-matrix.md"):
        row = next(l for l in read(FE_SKILLS / rel).splitlines() if "REVIEW_AUDIT" in l and l.startswith("|"))
        assert "`frontend:review`" in row and "`frontend:arch-review`" in row


def test_layar_tanpa_controller_ditawarkan_di_phase_4():
    text = read(FE_SKILLS / "contract/SKILL.md")
    phase4 = text.split("### Phase 4", 1)[1].split("### Phase 5", 1)[0]
    assert "Tanpa Controller" in phase4 and "`without_controller`" in text
