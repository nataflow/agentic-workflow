"""Langkah 47 tahap 3 — profil dan `frontend:arch-review` sesudah uji lapangan 2026-12-25 (V14–V19)."""
import json

import pytest

from conftest import FE_SKILLS, fe_profile, load_module, run_script, write_files

SKILL = FE_SKILLS / "arch-review"
MEASURE = SKILL / "scripts" / "measure_structure.py"
M = load_module(MEASURE, "fe_measure_structure_47")


def measure(root, *args):
    proc = run_script(MEASURE, "--root", str(root), "--json", *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout)


def text_of(root, *args):
    return run_script(MEASURE, "--root", str(root), *args).stdout


@pytest.fixture
def repo(make_repo):
    return lambda files, manifest="{}": make_repo({"package.json": manifest, "src/a.ts": "export const a = 1;\n", **files})


def read(rel):
    return (FE_SKILLS / rel).read_text(encoding="utf-8")


# --- V14: profil basi ----------------------------------------------------------------------------

def with_structure(root, features_path, invariant=""):
    fe_profile(root, "react-vite", extra={"source_root": "src"})
    directory = root / ".claude/profile/frontenddev"
    (directory / "structure.md").write_text(
        f"# Structure\n\n- **Source Root**: `src/`\n- **Features Path**: `src/features/<fitur>/` {features_path}\n"
        "- **Shared**: 9 fitur bersama\n", encoding="utf-8")
    (directory / "invariants.md").write_text(f"# Invariants\n\n1. Aturan. {invariant}\n", encoding="utf-8")


FEATURES = {f"src/features/{n}/api/{n}.ts": f"export const {n}Rows = 1;\n" for n in ("auth", "user", "ghost")}


@pytest.mark.regression("47 V14")
@pytest.mark.parametrize("written", ["(5 fitur)", "— 5 features, mis. `auth`", "(5 Fitur)"])
def test_jumlah_fitur_profil_berbeda_dari_disk(repo, written):
    root = repo(FEATURES)
    with_structure(root, written)
    profile = measure(root)["profile"]
    assert profile["feature_count"] == {"profile": 5, "disk": 3}
    assert profile["unlisted_features"] == []          # profil tidak merinci nama: hanya jumlahnya yang dituduh
    assert "PROFIL BASI: `structure.md` menulis 5 fitur, di disk 3" in text_of(root)


@pytest.mark.regression("47 V14")
@pytest.mark.parametrize("written", ["(3 fitur)", "tanpa jumlah", "versi 2.5 fitur-flag"])
def test_jumlah_sama_atau_tidak_ditulis_tidak_dituduh(repo, written):
    root = repo(FEATURES)
    with_structure(root, written)
    assert measure(root)["profile"]["feature_count"] is None
    assert "PROFIL BASI" not in text_of(root)


def test_jumlah_di_luar_baris_features_path_tidak_dibaca(repo):
    root = repo(FEATURES)
    with_structure(root, "tanpa jumlah")               # baris `Shared` menulis "9 fitur bersama"
    assert measure(root)["profile"]["feature_count"] is None


@pytest.mark.regression("47 V14")
def test_simbol_bukti_yang_hilang_dilaporkan(repo):
    root = repo(FEATURES)
    with_structure(root, "(3 fitur)", "Bukti: `src/features/auth/api/auth.ts#authRows`, `src/features/user/api/user.ts#createUserQuery()`, "
                                      "`src/features/ghost/api/ghost.ts#L12`, `src/a.ts#a`, `src/features/auth/lama.ts#x`.")
    profile = measure(root)["profile"]
    assert profile["missing_symbols"] == ["invariants.md: `src/features/user/api/user.ts#createUserQuery`"]
    assert profile["missing_evidence"] == ["invariants.md: `src/features/auth/lama.ts`"]
    text = text_of(root)
    assert "1 bukti menunjuk berkas yang tidak ada" in text and "1 bukti menunjuk simbol yang tidak ada lagi" in text


def test_simbol_dicocokkan_sebagai_kata_utuh(repo):
    root = repo({**FEATURES, "src/features/auth/api/more.ts": "export const createAuthQueryOptions = 1;\n"})
    with_structure(root, "(3 fitur)", "Bukti: `src/features/auth/api/more.ts#createAuthQuery`.")
    assert measure(root)["profile"]["missing_symbols"] == ["invariants.md: `src/features/auth/api/more.ts#createAuthQuery`"]


def test_tanpa_profil_kunci_tetap_lengkap(repo):
    assert measure(repo(FEATURES))["profile"] == {"unlisted_features": [], "feature_count": None, "missing_evidence": [],
                                                 "missing_symbols": []}


# --- V17: alias `imports` di package.json ---------------------------------------------------------

@pytest.mark.regression("47 V17")
def test_subpath_imports_package_json_terselesaikan(repo):
    manifest = json.dumps({"imports": {"#lib/*": "./src/lib/*", "#cfg": {"types": "./src/cfg.d.ts", "default": "./src/cfg.ts"},
                                       "#arr/*": ["./src/arr/*"], "#ext": "some-package", "biasa": "./src/x.ts"}})
    root = repo({"src/lib/util.ts": "export const u = 1;\n", "src/cfg.ts": "export const c = 1;\n",
                 "src/arr/x.ts": "export const x = 1;\n",
                 "src/features/order/api/order.ts": "import { u } from '#lib/util';\nimport { c } from '#cfg';\n"
                                                    "import { x } from '#arr/x';\nimport { z } from '#none/z';\n"
                                                    "export const o = [u, c, x, z];\n"}, manifest)
    data = measure(root)
    assert data["coverage"]["unresolved"] == ["src/features/order/api/order.ts:4 `#none/z`"]
    assert [o["file"] for o in data["simplicity"]["orphans"]] == ["src/features/order/api/order.ts"]


def test_package_imports_tanpa_field_atau_rusak(tmp_path):
    assert M.package_imports(tmp_path) == {}
    write_files(tmp_path, {"package.json": '{"imports": ["#lib"]}'})
    assert M.package_imports(tmp_path) == {}


# --- V16: konsistensi antar fitur ----------------------------------------------------------------

def controller(entity, skip=(), extra=()):
    """Controller daftar ±20 baris; `skip` membuang baris bernomor itu (perilaku yang tidak ikut disalin)."""
    name = entity[0].upper() + entity[1:]
    body = [f"export function create{name}ListController() {{",
            "  const pager = createPager({ size: 20 });",
            f"  const query = create{name}sQuery(() => pager.params);",
            "  const loaded = $derived(query.data === undefined ? null : query.data);",
            "  const list = $derived(pager.isOutOfRange ? undefined : loaded);",
            "  const isLoading = $derived(query.data === undefined && !query.isError);",
            "  const isError = $derived(query.data === undefined && query.isError);",
            f"  const message = $derived(toMessage(query.error, 'Gagal memuat daftar {entity}.'));",
            "  $effect(() => { if (pager.isOutOfRange) pager.reset(); });",
            "  function retry() {",
            "    return Promise.resolve(query.refetch());",
            "  }",
            "  function setPage(page: number) {",
            "    pager.setPage(page);",
            "  }",
            "  return { list, isLoading, isError, message, retry, setPage };",
            "}"]
    lines = [line for i, line in enumerate(body) if i not in skip] + list(extra)
    return "import { createPager } from '../../shared/pager';\n" + "\n".join(lines) + "\n"


def list_controllers(**per_feature):
    return {f"src/features/{f}/controllers/{f}-list.controller.svelte.ts": text for f, text in per_feature.items()}


@pytest.mark.regression("47 V16")
def test_controller_selayer_terkelompok_dan_penyimpang_disebut(repo):
    root = repo(list_controllers(order=controller("order"), product=controller("product"), user=controller("user", skip=(4, 8)),
                                 report="export function createReportController() {\n" + "\n".join(
                                     f"  const part{n} = build(part, {n});" for n in range(14)) + "\n}\n"))
    data = measure(root)["consistency"]
    assert len(data["similar_layers"]) == 1
    cluster = data["similar_layers"][0]
    assert cluster["layer"] == "controllers/*.controller" and cluster["features"] == ["order", "product", "user"]
    assert cluster["similarity"] >= 0.8
    assert [d["file"] for d in cluster["divergent"]] == ["src/features/user/controllers/user-list.controller.svelte.ts"]
    divergent = cluster["divergent"][0]
    assert divergent["missing"] == 2 and "pager.isOutOfRange" in divergent["sample"]
    assert divergent["seen_at"].startswith("src/features/order/controllers/order-list.controller.svelte.ts:")
    text = text_of(root)
    assert "## Lapisan serupa antar fitur (1)" in text and "3 fitur" in text and "NYARIS SALINAN" in text
    assert "## Anggota yang menyimpang dari pola mayoritas (1)" in text
    assert "`src/features/user/controllers/user-list.controller.svelte.ts` tanpa 2 baris" in text


@pytest.mark.regression("47 V16")
def test_kelompok_seragam_tanpa_penyimpang(repo):
    root = repo(list_controllers(order=controller("order"), product=controller("product"), user=controller("user")))
    cluster = measure(root)["consistency"]["similar_layers"][0]
    assert cluster["similarity"] == 1.0 and cluster["divergent"] == []


def test_dua_fitur_hanya_bila_nyaris_salinan(repo):
    near = repo(list_controllers(order=controller("order"), product=controller("product", skip=(8,))))
    cluster = measure(near)["consistency"]["similar_layers"][0]
    assert cluster["features"] == ["order", "product"] and cluster["divergent"] == []     # dua anggota tidak punya mayoritas


def test_dua_fitur_yang_hanya_mirip_tidak_dilaporkan(repo):
    far = repo(list_controllers(order=controller("order"), product=controller("product", skip=(4, 5, 6, 8, 9, 10))))
    assert measure(far)["consistency"]["similar_layers"] == []


def test_berkas_sefitur_dan_berkas_pendek_tidak_dikelompokkan(repo):
    same = controller("order")
    root = repo({"src/features/order/controllers/order-list.controller.svelte.ts": same,
                 "src/features/order/controllers/order-archive.controller.svelte.ts": same,
                 **{f"src/features/{f}/api/{f}.query.ts": f"export const {f}Keys = ['{f}'];\nexport const size = 20;\n"
                    for f in ("order", "product", "user")}})
    assert measure(root)["consistency"]["similar_layers"] == []


def test_lapisan_berbeda_tidak_dicampur(repo):
    root = repo({"src/features/order/controllers/order-list.controller.svelte.ts": controller("order"),
                 "src/features/product/view-model/product-list.vm.ts": controller("product"),
                 "src/features/user/services/user-list.service.ts": controller("user")})
    assert measure(root)["consistency"]["similar_layers"] == []


@pytest.mark.parametrize("feature,code", [
    ("purchase-orders", "createPurchaseOrderQuery PURCHASE_ORDERS purchase-order purchaseOrders purchase_order"),
    ("category", "createCategoriesQuery categoryKeys Category"),
    ("user", "createUsersQuery userKeys UserDTO"),
    ("boxHistory", "box-history BoxHistories"),
])
def test_nama_fitur_dinormalkan_di_semua_ejaan(feature, code):
    assert feature.lower().replace("-", "")[:3] not in M.entity_pattern(feature).sub("ENTITY", code).lower()


def test_kunci_lapisan():
    assert M.layer_key(("controllers", "order-list.controller.svelte.ts")) == "controllers/*.controller"
    assert M.layer_key(("api", "order.mutation.ts")) == "api/*.query"                    # peran bersaudara (46 L3)
    assert M.layer_key(("hooks", "useOrderList.ts")) == "hooks/use*"
    assert M.layer_key(("components", "order-table.svelte")) == "components/*.svelte"
    assert M.layer_key(("order.service.ts",)) == "*.service"


@pytest.mark.regression("47 V16")
def test_lapisan_mayoritas_yang_absen(repo):
    files = {f"src/features/{f}/{layer}/{f}.ts": "export const x = 1;\n"
             for f in ("auth", "order", "product", "user") for layer in ("api", "view-model")}
    del files["src/features/user/view-model/user.ts"]
    root = repo(files)
    assert measure(root)["consistency"]["layer_gaps"] == [{"layer": "view-model", "have": 3, "of": 4, "missing": ["user"]}]
    assert "`view-model/` ada di 3 dari 4 fitur · absen: user" in text_of(root)


def test_tiga_fitur_belum_punya_lapisan_mayoritas(repo):
    files = {f"src/features/{f}/{layer}/{f}.ts": "export const x = 1;\n"
             for f in ("order", "product", "user") for layer in ("api", "view-model")}
    del files["src/features/user/view-model/user.ts"]
    assert measure(repo(files))["consistency"]["layer_gaps"] == []


def test_repo_tanpa_fitur_konsistensi_kosong(repo):
    assert measure(repo({}))["consistency"] == {"similar_layers": [], "layer_gaps": []}


# --- V19: berkas tanpa pengimpor -----------------------------------------------------------------

@pytest.mark.regression("47 V19")
def test_berkas_tanpa_pengimpor(repo):
    root = repo({
        "src/routes/+page.svelte": "<script>import { used } from '../lib/used';\nimport '../lib/registry';</script>\n",
        "src/lib/used.ts": "export const used = 1;\n",
        "src/lib/registry.ts": "export const icons = import.meta.glob('./icons/*.ts');\n"
                               "export const w = new Worker(new URL('./worker.ts', import.meta.url));\n",
        "src/lib/icons/home.ts": "export const home = 1;\n",
        "src/lib/worker.ts": "export const run = 1;\n",
        "src/lib/template/progress.ts": "export const progress = 1;\nexport const bar = 2;\n",
        "src/lib/only-test.ts": "export const helper = 1;\n",
        "src/lib/only-test.test.ts": "import { helper } from './only-test';\nexport const t = helper;\n",
        "src/hooks.server.ts": "export const handle = 1;\n",
        "src/lib/index.ts": "export const barrel = 1;\n",
    })
    data = measure(root)["simplicity"]
    assert data["orphans"] == [
        {"file": "src/lib/only-test.ts", "lines": 1, "tests": ["src/lib/only-test.test.ts"]},
        {"file": "src/lib/template/progress.ts", "lines": 2, "tests": []}]
    assert data["orphans_reliable"] is True
    text = text_of(root)
    assert "## Berkas tanpa pengimpor (2)" in text
    assert "`src/lib/only-test.ts` — 1 baris kode · hanya diimpor test: `src/lib/only-test.test.ts`" in text


def test_impor_tak_terselesaikan_tinggi_menandai_daftar(repo):
    root = repo({"src/lib/x.ts": "import { y } from '@/tidak/ada';\nexport const x = y;\n"})
    assert measure(root)["simplicity"]["orphans_reliable"] is False
    assert "## Berkas tanpa pengimpor — impor tak terselesaikan tinggi, periksa alias lebih dulu (1)" in text_of(root)


def test_pages_router_next_bukan_berkas_mati(repo):
    root = repo({"src/pages/index.tsx": "export default function Home() { return null; }\n"})
    assert [o["file"] for o in measure(root)["simplicity"]["orphans"]] == ["src/pages/index.tsx"]
    fe_profile(root, "nextjs", extra={"source_root": "src"})
    assert measure(root)["simplicity"]["orphans"] == []


# --- Kunci lama tidak berubah --------------------------------------------------------------------

def test_kunci_json_lama_tetap_ada(repo):
    data = measure(repo(FEATURES))
    assert {"status", "source_root", "stack", "coverage", "shape", "scale", "profile", "modules", "structure", "naming",
            "responsibility", "simplicity", "consistency"} == set(data)
    assert {"thin_controllers", "repeated_functions", "duplicate_blocks", "duplicate_pairs", "repeated_decisions"} \
        <= set(data["simplicity"])
    assert {"unlisted_features", "missing_evidence"} <= set(data["profile"])


# --- Prosa ---------------------------------------------------------------------------------------

@pytest.mark.regression("47 V16")
def test_katalog_enam_dimensi_selaras_dengan_skrip(repo):
    text, catalog = text_of(repo({})), read("arch-review/references/structure-dimensions.md")
    assert catalog.startswith("# Enam Dimensi Audit Struktur")
    assert "## 6. Konsistensi Antar Fitur (`consistency`)" in catalog and "## 7. Severity" in catalog
    for title in ("Lapisan serupa antar fitur", "Anggota yang menyimpang dari pola mayoritas", "Lapisan mayoritas yang absen",
                  "Berkas tanpa pengimpor"):
        assert f"## {title} (0)" in text and f"`{title}`" in catalog


@pytest.mark.regression("47 V16")
def test_skill_menilai_enam_dimensi():
    skill = read("arch-review/SKILL.md")
    phase2 = skill.split("### Phase 2", 1)[1].split("### Phase 3", 1)[0]
    assert "Enam Dimensi" in phase2 and "6 Konsistensi Antar Fitur" in phase2 and "`seen_at`" in phase2
    assert "`simplicity`, `consistency`." in skill and "bagian 7" in skill.split("### Phase 3", 1)[1].split("### Phase 4", 1)[0]
    assert "Keseragaman antar fitur." in read("contract/references/layer-patterns.md").split("## 4. Skala & Batas Modul", 1)[1]


@pytest.mark.regression("47 V18")
def test_kandidat_belum_dibuka_terpisah_dari_yang_gugur():
    template = read("arch-review/templates/arch-template.md")
    block = template.split("````markdown\n", 1)[1].split("````", 1)[0]
    assert block.index("## Kandidat yang Gugur") < block.index("## Kandidat Belum Dibuka") < block.index("## 6 Dimensi")
    assert "| 6 | Konsistensi Antar Fitur | PASS |" in block and "## 5 Dimensi" not in block
    assert "bukan gugur dan bukan temuan" in template
    phase2 = read("arch-review/SKILL.md").split("### Phase 2", 1)[1].split("### Phase 3", 1)[0]
    assert "**Kandidat Belum Dibuka**" in phase2 and "belum dinilai, bukan bersih" in phase2


@pytest.mark.regression("47 V15")
def test_profil_menawarkan_suntingan_claude_md():
    skill = read("profile/SKILL.md")
    phase7 = skill.split("### Phase 7", 1)[1].split("\n## ", 1)[0]
    for needle in ("**Usulan `CLAUDE.md`**", "MIGRATE dan PATCH melewatinya", "AskUserQuestion", "*Terapkan* atau *Lewati*",
                   "docs: sync CLAUDE.md with frontend profile", "`force: true` → usulan hanya dirinci di laporan",
                   "gate ini tidak membuatnya"):
        assert needle in phase7, needle
    assert "`CLAUDE.md` HANYA DISUNTING SESUDAH USER MENYETUJUI USULANNYA DI PHASE 7, DALAM COMMIT TERPISAH." in skill
    guard = next(line for line in skill.splitlines() if line.startswith("- **LOKASI OUTPUT TUNGGAL**"))
    assert "`CLAUDE.md` di root repo, hanya lewat usulan Phase 7 butir 5 yang disetujui user" in guard
