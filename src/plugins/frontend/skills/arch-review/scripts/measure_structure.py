#!/usr/bin/env python3
"""Pengukur struktur repo frontend untuk `frontend:arch-review` (Langkah 45 A2).

Skrip ini menghasilkan **kandidat**, bukan temuan: graf impor antar modul, siklus, berkas besar, nama yang
menyimpang dari mayoritas folder lapisannya, nama berbahasa Indonesia, controller tanpa logika, kode dan ekspresi
keputusan berulang, berkas tanpa pengimpor, berkas selayer antar fitur yang mirip beserta anggotanya yang menyimpang
(Langkah 47), serta tanda profil basi. Yang memutuskan kandidat mana yang benar-benar masalah adalah model sesudah
membuka kodenya.

Batas yang diakui: impor dibaca dari teks, bukan dari compiler. Specifier lokal yang tidak dapat diselesaikan dan
`import()` berargumen dinamis didaftar di `unresolved`/`dynamic_imports` — graf dengan banyak entri itu tidak lengkap.
Penjaga batas dibaca dari `package.json` dan konfigurasi lint repo; konfigurasi bersama dari paket lain tidak terbaca.
Kemiripan antar fitur dihitung dari baris kode sesudah nama fitur diganti `ENTITY`: entitas yang namanya berbeda dari
nama folder fiturnya tetap terbaca berbeda, dan kelompok dibentuk berantai sehingga anggota di ujungnya bisa berperan lain.

- `--path <dir>`  — source root yang diukur (default: `source_root` profil, lalu `src`, lalu root repo).
- `--limit <n>`   — baris per daftar pada keluaran teks (default 15); jumlah total selalu dicetak. `--json` utuh.

Read-only. Exit 0 = terukur, 1 = tidak dapat diukur. Python Standard Library saja.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, NamedTuple, Optional, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_common"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from precondition_lib import cli, find_repo_root, is_git_repo, profile_dir_for  # noqa: E402
from naming_words import INDONESIAN_WORDS  # noqa: E402

CODE_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".svelte")
RESOLVE_SUFFIX = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".svelte", ".svelte.ts", ".svelte.js", ".d.ts",
                  ".native.ts", ".native.tsx", ".ios.tsx", ".android.tsx", ".web.tsx")
SKIP_PARTS = {"node_modules", "dist", "build", "coverage", ".svelte-kit", ".next", ".expo", "vendor", "generated",
              "__generated__"}
TEST_FILE = re.compile(r"(?:\.(?:test|spec|stories)\.|(?:^|/)(?:__tests__|__mocks__|tests?|e2e|mocks|fixtures)/|"
                       r"(?:^|/)test-(?:helpers?|utils?|setup)\.)")
VIRTUAL = re.compile(r"^(?:\$app|\$env|\$service-worker|virtual:|node:|\./\$types)")
FEATURE_DIRS = ("features", "modules")
SHELL_DIRS = ("routes", "app", "router", "routing", "navigation")
COMPOSITION_DIRS = ("pages", "views", "screens")
ROLE_DIRS = {"dto", "services", "service", "api", "actions", "hooks", "view-model", "view-models", "controllers",
             "controller", "stores", "store", "queries", "mutations", "schemas", "types", "utils"}
# `eslint-plugin-import` tidak ada di sini: terpasang belum berarti menjaga batas, yang dihitung aturannya (46 L2).
BOUNDARY_TOOLS = ("dependency-cruiser", "eslint-plugin-boundaries", "steiger", "@nx/eslint-plugin", "@softarc/sheriff-core")
LINT_CONFIG = re.compile(r"(?:eslint\.config\.(?:js|mjs|cjs|ts|mts|cts)|\.eslintrc(?:\.(?:js|cjs|json))?|biome\.jsonc?|"
                         r"\.oxlintrc\.json)$")
BOUNDARY_RULE = re.compile(r"['\"](?P<rule>(?:[\w@-]+/)*no-restricted-(?:imports|paths)|noRestrictedImports)['\"]\s*:\s*")
MODULE_PATH = re.compile(r"['\"][^'\"\n]*(?:\b(?:features?|modules|shared|pages|views|screens|domain)\b|\.\./)[^'\"\n]*['\"]")
LARGE_FILE_LINES = 300
MANY_FEATURES = 3
MEDIUM_FILES = 120           # repo tidak feature-first tetap terukur lewat jumlah berkasnya
DUP_WINDOW = 10
DUP_FILES = 3
PAIR_LINES = 25              # dua berkas saja: baru layak dibuka bila yang identik panjang


class ImportRef(NamedTuple):
    line: int
    spec: str
    names: Tuple[str, ...]
    type_only: bool


class Edge(NamedTuple):
    source: str
    line: int
    target: str
    names: Tuple[str, ...]
    kind: str            # runtime | type | keys


# --- Pembacaan sumber ---------------------------------------------------------------------------

_REGEX_BEFORE = set("(,=:[!&|?{;\n")
_REGEX_LITERAL = re.compile(r"/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/[a-z]*")


def mask(text: str, strings: bool = False) -> str:
    """Komentar dan template literal diganti spasi (panjang dan baris tetap); `strings=True` mengosongkan string juga."""
    out = list(text)
    i, n, prev = 0, len(text), "\n"

    def blank(a: int, b: int) -> None:
        for k in range(a, min(b, n)):
            if out[k] != "\n":
                out[k] = " "

    while i < n:
        c = text[i]
        two = text[i:i + 2]
        if two == "//" and prev != ":":
            end = text.find("\n", i)
            end = n if end == -1 else end
            blank(i, end)
            i = end
            continue
        if two == "/*" or text.startswith("<!--", i):
            closer = "*/" if two == "/*" else "-->"
            end = text.find(closer, i + 2)
            end = n if end == -1 else end + len(closer)
            blank(i, end)
            i = end
            continue
        if c in "'\"":
            j = i + 1
            while j < n and text[j] not in (c, "\n"):
                j += 2 if text[j] == "\\" else 1
            if strings:
                blank(i + 1, j)
            i, prev = min(j + 1, n), c
            continue
        if c == "`":
            j = i + 1
            while j < n and text[j] != "`":
                j += 2 if text[j] == "\\" else 1
            blank(i + 1, j)
            i, prev = min(j + 1, n), c
            continue
        if c == "/" and (prev in _REGEX_BEFORE or text[max(0, i - 7):i].rstrip().endswith("return")):
            m = _REGEX_LITERAL.match(text, i)
            if m:
                blank(i, m.end())
                i, prev = m.end(), "/"
                continue
        if not c.isspace():
            prev = c
        i += 1
    return "".join(out)


_SCRIPT = re.compile(r"<script\b[^>]*>(.*?)</script\s*>", re.DOTALL | re.IGNORECASE)


def script_only(text: str) -> str:
    """Berkas `.svelte`: markup dan style dikosongkan, nomor baris tetap."""
    keep = [False] * len(text)
    for m in _SCRIPT.finditer(text):
        for k in range(m.start(1), m.end(1)):
            keep[k] = True
    return "".join(c if keep[k] or c == "\n" else " " for k, c in enumerate(text))


_STATIC = re.compile(r"(?<![\w$.@])(?P<kw>import|export)\s*(?P<type>type\b(?!\s*(?:,|from\b)))?\s*"
                     r"(?P<clause>[\w$*{},\s]*?)\s*(?<![\w$])from\s*(?P<q>['\"])(?P<spec>[^'\"\n]+)(?P=q)")
_BARE = re.compile(r"(?<![\w$.@])import\s*(?P<q>['\"])(?P<spec>[^'\"\n]+)(?P=q)")
_CALL = re.compile(r"(?<![\w$.])(?:import|require)\s*\(\s*(?:(?P<q>['\"])(?P<spec>[^'\"\n]+)(?P=q)\s*[,)]|(?P<dyn>[^\s)'\"]))")


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def clause_names(clause: str) -> Tuple[Tuple[str, ...], bool]:
    """Nama yang diimpor (nama asli, bukan alias) dan apakah seluruhnya `type`."""
    names: List[str] = []
    inline_types = 0
    m = re.search(r"\{(.*)\}", clause, re.DOTALL)
    for part in (m.group(1).split(",") if m else []):
        words = part.split()
        if not words:
            continue
        if words[0] == "type" and len(words) > 1 and words[1] != "as":
            inline_types += 1
            words = words[1:]
        names.append(words[0])
    outside = re.sub(r"\{.*\}", "", clause, flags=re.DOTALL)
    for part in outside.split(","):
        words = part.split()
        if words:
            names.append("*" if words[0] == "*" else words[0])
    return tuple(names), bool(names) and inline_types == len(names)


def parse_imports(code: str) -> Tuple[List[ImportRef], List[int]]:
    """`code` sudah lewat `mask`. Mengembalikan impor dan baris `import()` berargumen dinamis."""
    refs: List[ImportRef] = []
    dynamic: List[int] = []
    for m in _STATIC.finditer(code):
        names, all_types = clause_names(m.group("clause"))
        refs.append(ImportRef(line_of(code, m.start()), m.group("spec"), names, bool(m.group("type")) or all_types))
    for m in _BARE.finditer(code):
        refs.append(ImportRef(line_of(code, m.start()), m.group("spec"), (), False))
    for m in _CALL.finditer(code):
        if m.group("spec"):
            refs.append(ImportRef(line_of(code, m.start()), m.group("spec"), (), False))
        else:
            dynamic.append(line_of(code, m.start()))
    return sorted(refs), sorted(dynamic)


# --- Alias dan resolusi --------------------------------------------------------------------------

def read_jsonc(path: Path) -> Dict[str, Any]:
    """`tsconfig.json`: JSON berkomentar dan berkoma penutup. Tidak terbaca → `{}`."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return {}
    out, i, n = [], 0, len(text)
    while i < n:
        if text[i] == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            out.append(text[i:j + 1])
            i = j + 1
        elif text.startswith("//", i):
            end = text.find("\n", i)
            i = n if end == -1 else end
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
        else:
            out.append(text[i])
            i += 1
    try:
        data = json.loads(re.sub(r",(\s*[}\]])", r"\1", "".join(out)))
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def tsconfig_paths(path: Path, seen: Optional[Set[Path]] = None) -> Dict[str, List[Path]]:
    """`compilerOptions.paths` beserta rantai `extends` lokal; milik berkas terdekat menang."""
    seen = seen if seen is not None else set()
    path = path.resolve()
    if path in seen or not path.is_file():
        return {}
    seen.add(path)
    data = read_jsonc(path)
    result: Dict[str, List[Path]] = {}
    parents = data.get("extends", [])
    for parent in parents if isinstance(parents, list) else [parents]:
        if isinstance(parent, str) and parent.startswith("."):
            target = path.parent / parent
            result.update(tsconfig_paths(target if target.suffix == ".json" else Path(f"{target}.json"), seen))
    for ref in data.get("references", []) if isinstance(data.get("references"), list) else []:
        if isinstance(ref, dict) and isinstance(ref.get("path"), str):
            target = path.parent / ref["path"]
            for key, value in tsconfig_paths(target / "tsconfig.json" if target.is_dir() else target, seen).items():
                result.setdefault(key, value)
    options = data.get("compilerOptions")
    options = options if isinstance(options, dict) else {}
    base = path.parent / options["baseUrl"] if isinstance(options.get("baseUrl"), str) else path.parent
    paths = options.get("paths")
    for key, targets in (paths.items() if isinstance(paths, dict) else []):
        if isinstance(targets, list):
            result[key] = [Path(os.path.normpath(base / t)) for t in targets if isinstance(t, str)]
    return result


_ALIAS_PATH = r"[^'\":\n]*['\"](?P<path>\.{0,2}/?[\w./*-]+)['\"]"     # './src', path.resolve(__dirname, './src'), new URL(...)
_ALIAS_ENTRY = re.compile(r"['\"]?(?P<key>[@~$#][\w$@~#/*-]*)['\"]?\s*:" + _ALIAS_PATH)
_ALIAS_ITEM = re.compile(r"\bfind\s*:\s*['\"](?P<key>[^'\"\n]+)['\"]\s*,\s*replacement\s*:" + _ALIAS_PATH)


def config_aliases(app_root: Path) -> Dict[str, List[Path]]:
    """Alias bundler yang ditulis literal di `vite.config.*`, `svelte.config.*`, atau `babel.config.*`."""
    result: Dict[str, List[Path]] = {}
    for name in ("vite.config", "svelte.config", "babel.config", "metro.config"):
        for ext in (".ts", ".js", ".mjs", ".cjs"):
            path = app_root / (name + ext)
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            entries = [e for m in re.finditer(r"\balias\b\s*:\s*\{(?P<body>[^{}]*)\}", text)
                       for e in _ALIAS_ENTRY.finditer(m.group("body"))] + list(_ALIAS_ITEM.finditer(text))
            for entry in entries:
                target = Path(os.path.normpath(app_root / entry.group("path").lstrip("/").removesuffix("/*")))
                key = entry.group("key").removesuffix("/*").rstrip("/")
                result.setdefault(key, [target])
                result.setdefault(key + "/*", [target / "*"])
    return result


def package_imports(app_root: Path) -> Dict[str, List[Path]]:
    """Subpath imports Node (`imports` di `package.json`, 47 V17): `"#lib/*": "./src/lib/*"`.

    Nilainya boleh string, larik, atau objek bersyarat (`{"types": …, "default": …}`); semua target lokal dicoba.
    """
    data = read_jsonc(app_root / "package.json").get("imports")
    result: Dict[str, List[Path]] = {}

    def targets(value: Any) -> List[str]:
        if isinstance(value, str):
            return [value]
        if isinstance(value, list):
            return [t for item in value for t in targets(item)]
        if isinstance(value, dict):
            return [t for item in value.values() for t in targets(item)]
        return []

    for key, value in (data.items() if isinstance(data, dict) else ()):
        if not isinstance(key, str) or not key.startswith("#"):
            continue
        paths: List[Path] = []
        for target in targets(value):
            path = Path(os.path.normpath(app_root / target))
            if target.startswith(".") and path not in paths:
                paths.append(path)
        if paths:
            result[key] = paths
    return result


def workspace_packages(root: Path, files: Iterable[str]) -> Dict[str, Path]:
    """Nama paket monorepo → direktorinya."""
    result: Dict[str, Path] = {}
    for rel in files:
        if rel.endswith("/package.json"):
            name = read_jsonc(root / rel).get("name")
            if isinstance(name, str) and name:
                result[name] = (root / rel).parent
    return result


class Resolver:
    def __init__(self, root: Path, app_root: Path, source_root: Path, files: Set[str], packages: Dict[str, Path]):
        self.root, self.files, self.packages = root, files, packages
        aliases: Dict[str, List[Path]] = {}
        for name in ("tsconfig.json", "tsconfig.app.json", "jsconfig.json"):
            for key, value in tsconfig_paths(app_root / name).items():
                aliases.setdefault(key, value)
        for key, value in config_aliases(app_root).items():
            aliases.setdefault(key, value)
        for key, value in package_imports(app_root).items():
            aliases.setdefault(key, value)
        if (source_root / "lib").is_dir():
            aliases.setdefault("$lib", [source_root / "lib"])
            aliases.setdefault("$lib/*", [source_root / "lib" / "*"])
        # Pola terpanjang dulu: `@/lib/*` menang atas `@/*`.
        self.aliases = sorted(aliases.items(), key=lambda kv: -len(kv[0].split("*", 1)[0]))

    def _probe(self, base: Path) -> str:
        """Path relatif root repo dari satu calon, atau kosong."""
        try:
            rel = Path(os.path.normpath(base)).relative_to(self.root).as_posix()
        except ValueError:
            return ""
        candidates = [rel] + [rel + s for s in RESOLVE_SUFFIX]
        stem, ext = os.path.splitext(rel)
        if ext in (".js", ".jsx", ".mjs"):
            candidates += [stem + ".ts", stem + ".tsx"]
        candidates += [f"{rel}/index{s}" for s in RESOLVE_SUFFIX[:7]]
        return next((c for c in candidates if c in self.files), "")

    def _alias_targets(self, spec: str) -> Optional[List[Path]]:
        for key, targets in self.aliases:
            if key.endswith("*") and key != "*" and spec.startswith(key[:-1]):
                rest = spec[len(key) - 1:]
                return [Path(str(t).replace("*", rest)) if "*" in str(t) else t for t in targets]
            if key == spec:
                return targets
        return None

    def resolve(self, source: str, spec: str) -> Tuple[str, str]:
        """`(vonis, path)`: `local`, `asset`, `external`, atau `unresolved`."""
        spec = spec.split("?", 1)[0]
        if VIRTUAL.match(spec):
            return "external", ""
        if spec.startswith("."):
            bases: Optional[List[Path]] = [self.root / os.path.dirname(source) / spec]
        else:
            bases = self._alias_targets(spec)
            if bases is None:
                package = next((p for p in sorted(self.packages, key=len, reverse=True)
                                if spec == p or spec.startswith(p + "/")), None)
                if package:
                    rest = spec[len(package):].strip("/")
                    home = self.packages[package]
                    bases = [home / rest, home / "src" / rest] if rest else [home / "src" / "index", home / "index"]
                elif re.match(r"^(?:@/|~/|\$|#)", spec):
                    return "unresolved", ""
                else:
                    return "external", ""
        for base in bases:
            hit = self._probe(base)
            if hit:
                return ("local" if hit.endswith(CODE_EXT) else "asset"), hit
        if any(base.is_file() for base in bases):
            return "asset", ""
        return "unresolved", ""


# --- Klasifikasi modul ---------------------------------------------------------------------------

def singular(word: str) -> str:
    word = word.lower()
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    return word[:-1] if word.endswith("s") and not word.endswith("ss") and len(word) > 3 else word


DOMAIN_PACKAGE = re.compile(r"^(?:domain|feature)-(?P<name>.+)$")


def feature_of(parts: Tuple[str, ...]) -> str:
    if parts[:1] == ("packages",) and len(parts) > 2:
        m = DOMAIN_PACKAGE.match(parts[1])
        return m.group("name") if m else ""
    for i, part in enumerate(parts[:-1]):
        if part in FEATURE_DIRS and i + 1 < len(parts) - 1:
            return parts[i + 1]
    return ""


class Modules:
    """Zona tiap berkas relatif source root: `routes`, `pages`, `feature:<nama>`, atau `shared`.

    `routes` mencakup cangkang aplikasi: folder rute/router dan berkas langsung di source root (`App.tsx`, `main.ts`),
    yang tugasnya memang mengimpor semua lapisan di bawahnya.
    """

    def __init__(self, source_rel: str, files: Iterable[str]):
        self.prefix = "" if source_rel in ("", ".") else source_rel.rstrip("/") + "/"
        self.features = sorted({f for f in (feature_of(self.parts(p)) for p in files) if f})
        self.by_key = {singular(f): f for f in self.features}

    def parts(self, rel: str) -> Tuple[str, ...]:
        parts = Path(rel[len(self.prefix):] if rel.startswith(self.prefix) else rel).parts
        if parts[:1] == ("apps",) and len(parts) > 2:
            parts = parts[2:]
        for wrapper in ("src", "lib"):
            if parts[:1] == (wrapper,) and len(parts) > 1:
                parts = parts[1:]
        return parts

    def scattered_owner(self, rel: str) -> str:
        """Fitur yang namanya dipakai folder atau berkas di luar folder fitur, mis. `components/projects/`."""
        parts = self.parts(rel)
        if parts[:1] == ("packages",):
            return ""
        for part in parts[:-1]:
            owner = self.by_key.get(singular(part))
            if owner:
                return owner
        # Nama berkas hanya dihitung di folder lapisan (`api/orders.ts`); `ui/User.tsx` bisa jadi ikon.
        if len(parts) > 1 and parts[-2] in ROLE_DIRS:
            return self.by_key.get(singular(parts[-1].split(".", 1)[0]), "")
        return ""

    def zone(self, rel: str) -> str:
        if self.prefix and not rel.startswith(self.prefix):
            return "external-package"
        parts = self.parts(rel)
        feature = feature_of(parts)
        if feature:
            return f"feature:{feature}"
        head = parts[0] if parts else ""
        direct = rel[len(self.prefix):] if self.prefix else ""
        if (head in SHELL_DIRS and len(parts) > 1) or (direct and "/" not in direct):
            return "routes"
        if head in COMPOSITION_DIRS and len(parts) > 1:
            return "pages"
        owner = self.scattered_owner(rel)
        return f"feature:{owner}" if owner else "shared"


def edge_kind(ref: ImportRef, target: str) -> str:
    if ref.type_only or ".dto." in target or target.endswith(".d.ts"):
        return "type"
    if ref.names and all(re.fullmatch(r"[A-Z][A-Z0-9_]*_KEYS", n) for n in ref.names):
        return "keys"
    return "runtime"


def strongly_connected(graph: Dict[str, Set[str]]) -> List[List[str]]:
    """Tarjan iteratif; hanya komponen ≥ 2 simpul."""
    index: Dict[str, int] = {}
    low: Dict[str, int] = {}
    on_stack: Set[str] = set()
    stack: List[str] = []
    result: List[List[str]] = []
    for start in sorted(graph):
        if start in index:
            continue
        work = [(start, iter(sorted(graph.get(start, ()))))]
        index[start] = low[start] = len(index)
        stack.append(start)
        on_stack.add(start)
        while work:
            node, children = work[-1]
            for child in children:
                if child not in index:
                    index[child] = low[child] = len(index)
                    stack.append(child)
                    on_stack.add(child)
                    work.append((child, iter(sorted(graph.get(child, ())))))
                    break
                if child in on_stack:
                    low[node] = min(low[node], index[child])
            else:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[node])
                if low[node] == index[node]:
                    group = []
                    while True:
                        item = stack.pop()
                        on_stack.discard(item)
                        group.append(item)
                        if item == node:
                            break
                    if len(group) > 1:
                        result.append(sorted(group))
    return sorted(result, key=lambda g: (-len(g), g))


# --- Penamaan ------------------------------------------------------------------------------------

_WORD = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+")
_IDENT = r"[A-Za-z_$][\w$]*"
_DECLARATIONS = (
    re.compile(rf"\b(?:const|let|var)\s+(?P<name>{_IDENT})\s*(?=[:=;,\n])"),
    re.compile(rf"\bfunction\s*\*?\s+(?P<name>{_IDENT})\s*(?=[(<])"),
    re.compile(rf"\b(?:interface|class|enum)\s+(?P<name>{_IDENT})\s*(?=[{{<]|extends\b|implements\b)"),
    re.compile(rf"\btype\s+(?P<name>{_IDENT})\s*(?=[=<])"),
)
_GROUPS = (
    re.compile(r"\b(?:const|let|var)\s*[{\[](?P<body>[^{}\[\]=]*)[}\]]\s*(?::[^=\n]*)?="),
    re.compile(rf"\bfunction\b\s*{_IDENT}?\s*(?:<[^>()]*>)?\((?P<body>[^()]*)\)"),
    re.compile(r"\((?P<body>[^()]*)\)\s*(?::[^=\n(){}]*)?=>"),
)


def split_words(name: str) -> List[str]:
    return [w.lower() for w in _WORD.findall(name)]


def declared_names(code: str) -> List[Tuple[str, int]]:
    """Nama yang dideklarasikan; `code` tanpa komentar dan isi string."""
    found = [(m.group("name"), line_of(code, m.start("name"))) for rx in _DECLARATIONS for m in rx.finditer(code)]
    for rx in _GROUPS:
        for m in rx.finditer(code):
            offset = m.start("body")
            for part in re.finditer(r"[^,]+", m.group("body")):
                # `{ nama: customerName }` → alias yang dideklarasikan; `value: Tipe` → parameter.
                head = part.group(0).split("=", 1)[0]
                names = re.findall(_IDENT, head)
                if not names:
                    continue
                pick = names[-1] if rx is _GROUPS[0] else names[0]
                found.append((pick, line_of(code, offset + part.start() + head.find(pick))))
    return sorted(set(found), key=lambda x: (x[1], x[0]))


def file_stem(name: str) -> str:
    return name.split(".", 1)[0]


def name_style(stem: str) -> str:
    if re.fullmatch(r"[a-z0-9]+", stem):
        return "lower"             # satu kata: sah untuk kebab, camel, maupun snake
    if re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)+", stem):
        return "kebab"
    if re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)+", stem):
        return "snake"
    if re.fullmatch(r"[A-Z][A-Za-z0-9]*", stem):
        return "pascal"
    return "camel" if re.fullmatch(r"[a-z][A-Za-z0-9]*", stem) else "other"


# Peran yang sah berdampingan di satu folder lapisan (`api/`), bukan pola yang saling menyimpang (46 L3).
SIBLING_ROLES = {".mutation": ".query", ".mutations": ".query", ".queries": ".query"}


def file_signature(name: str) -> Tuple[str, str, str]:
    """`(gaya, prefix use, suffix peran)`: `order.query.ts` → `(lower, '', .query)`.

    Peran bersaudara disetarakan, dan `.svelte` pada modul rune dilepas: `x.controller.svelte.ts` = `x.controller.ts`.
    """
    stem = file_stem(name)
    suffix = name[len(stem):]
    for ext in CODE_EXT:
        if suffix.endswith(ext):
            suffix = suffix[:-len(ext)]
            break
    suffix = re.sub(r"(?<=.)\.svelte$", "", suffix)
    return name_style(stem), "use" if re.match(r"use[A-Z]", stem) else "", SIBLING_ROLES.get(suffix, suffix)


def naming_outliers(files: Iterable[str]) -> List[Dict[str, Any]]:
    """Berkas yang menyimpang dari mayoritas (≥ 60%, ≥ 3 berkas) di folder lapisan bernama sama.

    Hanya folder fitur: `shared/api/` memuat infrastruktur, bukan lapisan yang sama dengan `features/*/api/`.
    """
    groups: Dict[str, List[str]] = defaultdict(list)
    for rel in files:
        parent = Path(rel).parent.name
        if parent in ROLE_DIRS and file_stem(Path(rel).name) != "index":
            groups[parent].append(rel)
    result = []
    for role, members in sorted(groups.items()):
        signatures = {rel: file_signature(Path(rel).name) for rel in members}
        shape = Counter((s[1], s[2]) for s in signatures.values())
        styles = Counter(s[0] for s in signatures.values() if s[0] != "lower")
        top, count = shape.most_common(1)[0]
        style, style_count = styles.most_common(1)[0] if styles else ("", 0)
        for rel, (own_style, prefix, suffix) in sorted(signatures.items()):
            reasons = []
            if count >= 3 and count / len(members) >= 0.6 and (prefix, suffix) != top:
                reasons.append(f"pola `{prefix}*{suffix}` ≠ mayoritas `{top[0]}*{top[1]}` ({count}/{len(members)})")
            total = sum(styles.values())
            if style_count >= 3 and style_count / total >= 0.6 and own_style not in ("lower", style):
                reasons.append(f"gaya {own_style} ≠ mayoritas {style} ({style_count}/{total})")
            if reasons:
                result.append({"file": rel, "role": role, "reason": "; ".join(reasons)})
    return result


# --- Pengukuran ----------------------------------------------------------------------------------

def list_files(root: Path) -> List[str]:
    """Berkas ter-track dan yang belum ter-track tetapi tidak diabaikan git, yang ada di disk."""
    proc = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "-co", "--exclude-standard"],
                          capture_output=True, timeout=60)
    names = proc.stdout.decode("utf-8", "surrogateescape").split("\0") if proc.returncode == 0 else []
    return sorted({n for n in names if n and not SKIP_PARTS.intersection(Path(n).parts) and (root / n).is_file()})


def code_lines(masked: str) -> List[Tuple[int, str]]:
    return [(i, re.sub(r"\s+", " ", line.strip())) for i, line in enumerate(masked.splitlines(), 1) if line.strip()]


_LOGIC = re.compile(r"\$state\b|\$effect\b|\buse(?:State|Reducer|Effect|Callback|Form|Navigate|Router|Mutation)\b|"
                    r"\b(?:create|use)\w*Mutation\b|\bmutate(?:Async)?\b|\bgoto\(|\bnavigate\(|\brouter\.|"
                    r"\$derived\.by\b|\bwritable\(|\bif\s*\(|\bfilter\(|\bawait\b|&&|\|\||\s\?\s")


def is_controller(rel: str) -> bool:
    name = Path(rel).name
    return ".controller." in name or bool(re.match(r"use\w+(?:Page|Screen|Controller)\.", name))


# Getter penerus, `return x;`, dan penutup kurung: berulang karena bentuk kode, bukan karena aturan yang disalin.
_BOILERPLATE = re.compile(r"^(?:(?:readonly\s+)?get \w+\(\).*|return [\w.$?]+;?|[\w$]+,|[\W_]*)$")


Windows = Dict[str, List[Tuple[str, Tuple[int, ...]]]]


def code_windows(sources: Dict[str, List[Tuple[int, str]]]) -> Windows:
    """Isi jendela `DUP_WINDOW` baris kode → tempatnya (berkas, nomor barisnya)."""
    windows: Windows = defaultdict(list)
    for rel, lines in sources.items():
        body = [(n, l) for n, l in lines if not re.match(r"(?:import|export)\b[^=(]*\bfrom\b|import\b", l)]
        for i in range(len(body) - DUP_WINDOW + 1):
            chunk = [l for _, l in body[i:i + DUP_WINDOW]]
            if sum(1 for l in chunk if not _BOILERPLATE.match(l)) >= 6:
                windows["\n".join(chunk)].append((rel, tuple(n for n, _ in body[i:i + DUP_WINDOW])))
    return windows


def duplicate_blocks(windows: Windows) -> List[Dict[str, Any]]:
    """Jendela `DUP_WINDOW` baris kode yang sama di ≥ `DUP_FILES` berkas, digabung bila berurutan."""
    merged: Dict[Tuple[str, ...], Dict[str, int]] = {}
    for hits in windows.values():
        files = tuple(sorted({rel for rel, _ in hits}))
        if len(files) >= DUP_FILES:
            first = merged.setdefault(files, {})
            for rel, numbers in hits:
                first[rel] = min(first.get(rel, numbers[0]), numbers[0])
    result: List[Tuple[str, ...]] = []
    for files in sorted(merged, key=lambda f: (-len(f), f)):
        if not any(set(files) <= set(kept) for kept in result):   # keluarga berkas yang sama dilaporkan sekali
            result.append(files)
    return [{"files": [f"{rel}:{merged[files][rel]}" for rel in files]} for files in result]


def duplicate_pairs(windows: Windows, families: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Dua berkas dengan ≥ `PAIR_LINES` baris identik (46 L1).

    Salinan ketiga yang sudah berbeda membuat keluarga ≥ 3 berkas tidak terbentuk, padahal justru itu yang berisiko.
    Pasangan yang seluruhnya berada di satu keluarga `duplicate_blocks` tidak diulang.
    """
    covered = [{f.rsplit(":", 1)[0] for f in family["files"]} for family in families]
    shared: Dict[Tuple[str, str], Dict[str, Set[int]]] = defaultdict(lambda: defaultdict(set))
    for hits in windows.values():
        by_file: Dict[str, List[Tuple[int, ...]]] = defaultdict(list)
        for rel, numbers in hits:
            by_file[rel].append(numbers)
        names = sorted(by_file)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                for rel in (a, b):
                    shared[(a, b)][rel].update(n for numbers in by_file[rel] for n in numbers)
    result = [{"files": [f"{rel}:{min(shared[pair][rel])}" for rel in pair],
               "lines": min(len(shared[pair][rel]) for rel in pair)}
              for pair in shared if not any(set(pair) <= family for family in covered)]
    return sorted((r for r in result if r["lines"] >= PAIR_LINES), key=lambda r: (-r["lines"], r["files"]))


_TOKEN = re.compile(rf"'[^'\n]*'|\"[^\"\n]*\"|(?<![\w$.]){_IDENT}(?:\??\.{_IDENT})*")
_KEYWORDS = {"instanceof", "typeof", "in", "null", "undefined", "true", "false", "new", "await", "void", "return", "as"}
_TERNARY = re.compile(r"\s\?\s.+\s:\s")
_CONDITION = re.compile(r"\binstanceof\b|\btypeof\b|[=!]==?|&&|\|\||\s[<>]=?\s")


def decision_shape(line: str) -> str:
    """Bentuk ternary dengan nama variabel dinormalkan; `""` bila bukan keputusan.

    `query.error instanceof Error ? query.error.message : FALLBACK` dan `cause instanceof Error ? cause.message : TEXT`
    menghasilkan bentuk yang sama. Nama tipe, fungsi, dan isi string dipertahankan karena itulah aturannya.
    """
    text = re.sub(r"^(?:export\s+)?(?:(?:const|let|var|return)\s+)?(?:[\w$.]+(?:\s*:\s*[\w$<>\[\] |]+)?\s*=(?!=)\s*)?", "", line)
    text = text.rstrip(",; ")
    while text.startswith("$derived(") and text.endswith(")"):
        text = text[len("$derived("):-1]
    # Template literal sudah dikosongkan `mask`, jadi dua isi yang berbeda akan tampak sama.
    if not _TERNARY.search(text) or not _CONDITION.search(text) or "`" in text:
        return ""
    tokens = list(_TOKEN.finditer(text))

    def variable(m: "re.Match[str]") -> str:
        """Bagian token yang merupakan nama variabel; pemanggilan method menyisakan pemiliknya."""
        token = m.group(0)
        if token[0] in "'\"" or token in _KEYWORDS or re.match(r"[A-Z]", token):
            return ""
        if text[m.end():m.end() + 1] == "(":
            return token.rpartition(".")[0].rstrip("?")
        return token

    paths = {v.replace("?.", ".") for v in map(variable, tokens) if v}
    names: Dict[str, str] = {}
    out, last = [], 0
    for m in tokens:
        token, path = m.group(0), variable(m)
        out.append(text[last:m.start()])
        last = m.end()
        if path:
            plain = path.replace("?.", ".")
            base = min((p for p in paths if plain == p or plain.startswith(p + ".")), key=len)
            out.append(names.setdefault(base, f"v{len(names) + 1}") + plain[len(base):] + token[len(path):])
        elif re.fullmatch(r"[A-Z][A-Z0-9_]+", token):
            out.append("CONST")
        else:
            out.append(token)
    return "".join(out) + text[last:]


def repeated_decisions(sources: Dict[str, List[Tuple[int, str]]]) -> List[Dict[str, Any]]:
    """Ternary bersyarat yang sama di ≥ `DUP_FILES` berkas: aturan satu baris yang tidak terjangkau blok (46 L1)."""
    places: Dict[str, List[str]] = defaultdict(list)
    sample: Dict[str, str] = {}
    for rel, lines in sources.items():
        joined: List[Tuple[int, str]] = []
        for number, line in lines:
            if joined and re.match(r"[?:]\s", line):      # Prettier memecah ternary panjang ke beberapa baris
                joined[-1] = (joined[-1][0], f"{joined[-1][1]} {line}")
            else:
                joined.append((number, line))
        for number, line in joined:
            shape = decision_shape(line)
            if shape:
                places[shape].append(f"{rel}:{number}")
                sample.setdefault(shape, line)
    result = [{"shape": shape, "sample": sample[shape], "places": where} for shape, where in places.items()
              if len({p.rsplit(":", 1)[0] for p in where}) >= DUP_FILES]
    return sorted(result, key=lambda r: (-len(r["places"]), r["shape"]))


def repeated_functions(masked: Dict[str, str]) -> List[Dict[str, Any]]:
    """Fungsi tingkat modul bernama sama di ≥ 3 berkas."""
    homes: Dict[str, List[str]] = defaultdict(list)
    rx = re.compile(rf"^(?:export\s+)?(?:async\s+)?(?:function\s+(?P<a>{_IDENT})\s*[(<]|"
                    rf"const\s+(?P<b>{_IDENT})\s*(?::[^=\n]+)?=\s*(?:async\s*)?(?:\([^()]*\)|{_IDENT})\s*(?::[^=\n]+)?=>)",
                    re.MULTILINE)
    for rel, code in masked.items():
        if "/routes/" in f"/{rel}" or "/app/" in f"/{rel}":
            continue
        for m in rx.finditer(code):
            homes[m.group("a") or m.group("b")].append(f"{rel}:{line_of(code, m.start())}")
    return [{"name": name, "files": places} for name, places in sorted(homes.items())
            if len({p.rsplit(":", 1)[0] for p in places}) >= DUP_FILES]


def indonesian_names(sources: Dict[str, str], source_prefix: str) -> List[Dict[str, Any]]:
    """Satu entri per kata: tempat, jumlah, dan apakah padanan Inggrisnya juga dipakai (konsep bernama ganda)."""
    dto_fields: Set[str] = set()
    for rel, code in sources.items():
        if ".dto." in rel or "/dto/" in rel:
            dto_fields.update(re.findall(rf"\b({_IDENT})\s*\??\s*:", code))
    places: Dict[str, List[str]] = defaultdict(list)
    examples: Dict[str, Set[str]] = defaultdict(set)
    vocabulary: Set[str] = set()
    seen_paths: Set[str] = set()
    for rel, code in sources.items():
        inner = rel[len(source_prefix):] if rel.startswith(source_prefix) else rel
        parts = inner.split("/")
        for i, part in enumerate(parts):
            label = file_stem(part) if i == len(parts) - 1 else part
            here = "/".join(parts[:i + 1])
            words = split_words(label)
            vocabulary.update(words)
            if here in seen_paths:
                continue
            seen_paths.add(here)
            for word in words:
                if word in INDONESIAN_WORDS:
                    places[word].append(f"{rel}:1" if i == len(parts) - 1 else f"{source_prefix}{here}/")
                    examples[word].add(part)
        if ".dto." in rel or "/dto/" in rel:
            continue
        for name, line in declared_names(code):
            words = split_words(name)
            vocabulary.update(words)
            if name in dto_fields:
                continue
            for word in words:
                if word in INDONESIAN_WORDS:
                    places[word].append(f"{rel}:{line}")
                    examples[word].add(name)
    result = []
    for word, where in places.items():
        english = INDONESIAN_WORDS[word]
        both = sorted(e for e in english if e in vocabulary or singular(e) in {singular(v) for v in vocabulary})
        result.append({"word": word, "english": list(english), "count": len(where), "places": where,
                       "names": sorted(examples[word]), "also_named": both})
    return sorted(result, key=lambda r: (not r["also_named"], -r["count"], r["word"]))


def read_profile(root: Path) -> Dict[str, Any]:
    return read_jsonc(profile_dir_for(root) / "index.json")


PROFILE_EVIDENCE = ("structure.md", "layer-adoption.md", "invariants.md", "surface-map.md")
_EVIDENCE = re.compile(r"`(?P<path>[^`\s<>*{}#]+/[^`\s<>*{}#/]+\.(?:ts|tsx|js|jsx|svelte|css))"
                       r"(?:#(?P<symbol>[^`]*)|:\d+(?:-\d+)?)?`")
_FEATURE_COUNT = re.compile(r"(?<![\w.])(\d+)\s+(?:fitur|features?)\b", re.IGNORECASE)


def profile_staleness(root: Path, features: List[str]) -> Dict[str, Any]:
    """Tanda profil basi (46 L4, 47 V14).

    - `unlisted_features`: fitur di disk yang tidak ada di daftar *Features Path*. Hanya dibandingkan bila profil memang
      merinci namanya (sedikitnya separuh fitur di disk disebut).
    - `feature_count`: profil menulis jumlahnya ("33 fitur") dan jumlah di disk berbeda — tanda yang tetap menyala pada
      profil yang tidak merinci nama.
    - `missing_evidence`: bukti yang berkasnya hilang. `missing_symbols`: bukti `path#simbol` yang berkasnya masih ada
      tetapi simbolnya tidak lagi muncul di dalamnya.
    """
    texts = {}
    for name in PROFILE_EVIDENCE:
        try:
            texts[name] = (profile_dir_for(root) / name).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
    listed: Set[str] = set()
    written: Optional[int] = None
    inside = False
    for line in texts.get("structure.md", "").splitlines():
        if re.match(r"(?:- |#)", line):
            inside = "**Features Path**" in line
        if inside:
            listed.update(re.findall(r"`([\w-]+)/?`", line))
            count = _FEATURE_COUNT.search(line)
            if count and written is None:
                written = int(count.group(1))
    itemized = 2 * sum(f in listed for f in features) >= len(features)
    dead: List[str] = []
    gone: List[str] = []
    for name, text in texts.items():
        for m in _EVIDENCE.finditer(text):
            path = m.group("path").lstrip("/")
            # Hanya jalur dari root repo yang dapat dipastikan; `components/x.svelte` bisa relatif terhadap apa saja.
            if not (root / path.split("/", 1)[0]).is_dir():
                continue
            if not (root / path).exists():
                entry = f"{name}: `{path}`"
                if entry not in dead:
                    dead.append(entry)
                continue
            symbol = re.search(_IDENT, m.group("symbol") or "")
            if not symbol or len(symbol.group(0)) < 3 or re.fullmatch(r"L\d+", symbol.group(0)):
                continue
            try:
                body = (root / path).read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError):
                continue
            if not re.search(rf"(?<![\w$]){re.escape(symbol.group(0))}(?![\w$])", body):
                entry = f"{name}: `{path}#{symbol.group(0)}`"
                if entry not in gone:
                    gone.append(entry)
    count = ({"profile": written, "disk": len(features)}
             if features and written is not None and written != len(features) else None)
    return {"unlisted_features": [f for f in features if f not in listed] if itemized else [], "feature_count": count,
            "missing_evidence": dead, "missing_symbols": gone}


def boundary_rules(root: Path, app_root: Path) -> List[str]:
    """Aturan pembatas impor antar modul di konfigurasi lint; larangan paket (`lodash`) dan aturan `off` tidak dihitung."""
    found = []
    for folder in dict.fromkeys((app_root, root)):
        for path in sorted(p for p in folder.iterdir() if p.is_file() and LINT_CONFIG.match(p.name)):
            try:
                text = mask(path.read_text(encoding="utf-8-sig"))
            except UnicodeDecodeError:
                continue
            shape = mask(text, strings=True)
            for m in BOUNDARY_RULE.finditer(text):
                depth, end = 0, m.end()
                while end < len(text):           # nilai aturan: sampai koma atau penutup di tingkat yang sama
                    c = shape[end]
                    if c in ")]}" and depth == 0 or c == "," and depth == 0:
                        break
                    depth += (c in "([{") - (c in ")]}")
                    end += 1
                value = text[m.end():end]
                if re.match(r"\[?\s*(?:['\"]off['\"]|0\b)", value) or not MODULE_PATH.search(value):
                    continue
                label = f"{m.group('rule')} ({path.relative_to(root).as_posix()})"
                if label not in found:
                    found.append(label)
    return found


# --- Konsistensi antar fitur (47 V16) -------------------------------------------------------------

SIMILAR = 0.6                # dua berkas selayer dianggap satu pola
NEAR_COPY = 0.8              # nyaris salinan: kandidat ekstraksi
MIN_LAYER_LINES = 8          # pembungkus tipis mirip karena pendek, bukan karena disalin
MIN_FEATURES = 3             # pola baru berarti bila dipakai sedikitnya tiga fitur; dua fitur hanya bila nyaris salinan
GAP_FEATURES = 4             # lapisan mayoritas baru dinilai pada repo ber-fitur cukup
GAP_SHARE = 0.75
_IMPORT_LINE = re.compile(r"(?:import|export)\b[^=(]*\bfrom\b|import\b")


def feature_home(parts: Tuple[str, ...]) -> Tuple[str, Tuple[str, ...]]:
    """`(fitur, sisa path di dalam folder fitur)`; fitur kosong bila berkas bukan di folder fitur."""
    if parts[:1] == ("packages",) and len(parts) > 2:
        m = DOMAIN_PACKAGE.match(parts[1])
        rest = parts[2:]
        return (m.group("name"), rest[1:] if rest[:1] == ("src",) and len(rest) > 1 else rest) if m else ("", ())
    for i, part in enumerate(parts[:-1]):
        if part in FEATURE_DIRS and i + 1 < len(parts) - 1:
            return parts[i + 1], parts[i + 2:]
    return "", ()


def entity_pattern(feature: str) -> "re.Pattern[str]":
    """Nama fitur dalam semua ejaan kode: `purchase-orders` → `purchaseOrder`, `PurchaseOrders`, `PURCHASE_ORDER`."""
    words = [w.lower() for w in split_words(feature.replace("-", " ").replace("_", " ")) if w] or [feature.lower()]
    last = singular(words[-1])
    tail = re.escape(last[:-1]) + "(?:y|ies)" if last.endswith("y") and len(last) > 2 else re.escape(last) + "(?:e?s)?"
    return re.compile("[-_ ]?".join([re.escape(w) for w in words[:-1]] + [tail]), re.IGNORECASE)


def layer_key(rest: Tuple[str, ...]) -> str:
    """Lapisan sebuah berkas di dalam fitur: folder pertamanya dan suffix perannya (`controllers/*.controller`)."""
    name = rest[-1]
    _, prefix, suffix = file_signature(name)
    ext = next((e for e in CODE_EXT if name.endswith(e)), "")
    folder = rest[0] if len(rest) > 1 else ""
    return f"{folder}/{prefix + '*' if prefix else '*'}{suffix}{'.svelte' if ext == '.svelte' else ''}".lstrip("/")


def consistency(modules: "Modules", lines: Dict[str, List[Tuple[int, str]]]) -> Dict[str, Any]:
    """Berkas selayer antar fitur yang nyaris sama, dan di mana anggotanya menyimpang dari mayoritas.

    Nama fitur dinormalkan ke `ENTITY` lebih dulu, sehingga `orderController` dan `productController` terbaca sama.
    Yang dilaporkan tiga hal: kelompok berkas mirip (pola yang ditulis berulang per fitur), anggota kelompok yang tidak
    memuat baris milik mayoritas (perilaku yang ada di kebanyakan fitur tetapi tidak di sini), dan folder lapisan yang
    dimiliki hampir semua fitur tetapi absen di sebagian.
    """
    homes: Dict[str, Tuple[str, Tuple[str, ...]]] = {}
    for rel in lines:
        feature, rest = feature_home(modules.parts(rel))
        if feature and rest:
            homes[rel] = (feature, rest)
    features = sorted({f for f, _ in homes.values()})
    patterns = {f: entity_pattern(f) for f in features}
    body: Dict[str, List[Tuple[int, str, str]]] = {}       # (nomor baris, baris ternormal, baris asli)
    bags: Dict[str, Counter] = {}
    groups: Dict[str, List[str]] = defaultdict(list)
    for rel, (feature, rest) in homes.items():
        own = [(n, patterns[feature].sub("ENTITY", l), l) for n, l in lines[rel] if not _IMPORT_LINE.match(l)]
        if len(own) < MIN_LAYER_LINES:
            continue
        body[rel], bags[rel] = own, Counter(l for _, l, _ in own)
        groups[layer_key(rest)].append(rel)

    similar: List[Dict[str, Any]] = []
    for layer, members in sorted(groups.items()):
        if len({homes[m][0] for m in members}) < 2:
            continue
        parent = {m: m for m in members}

        def find(x: str) -> str:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        scores: Dict[Tuple[str, str], float] = {}
        ordered = sorted(members, key=lambda m: len(body[m]))
        for i, a in enumerate(ordered):
            for b in ordered[i + 1:]:
                if len(body[a]) < SIMILAR * len(body[b]):
                    break                      # terurut panjang: sisanya makin jauh
                if homes[a][0] == homes[b][0]:
                    continue
                score = sum((bags[a] & bags[b]).values()) / len(body[b])
                if score >= SIMILAR:
                    scores[(a, b)] = score
                    parent[find(a)] = find(b)
        clusters: Dict[str, List[str]] = defaultdict(list)
        for m in members:
            clusters[find(m)].append(m)
        for cluster in clusters.values():
            owners = sorted({homes[m][0] for m in cluster})
            inside = set(cluster)
            inner = [v for (a, b), v in scores.items() if a in inside and b in inside]
            average = sum(inner) / len(inner) if inner else 0.0
            if len(owners) < 2 or (len(owners) < MIN_FEATURES and average < NEAR_COPY):
                continue
            cluster = sorted(cluster)
            # Baris milik mayoritas: dimiliki semua anggota kecuali segelintir (satu, atau seperlima kelompok besar).
            need = len(cluster) - max(1, len(cluster) // 5)
            seen: Dict[str, List[str]] = defaultdict(list)
            for m in cluster:
                for line in bags[m]:
                    seen[line].append(m)
            divergent = []
            for m in cluster if len(cluster) >= 3 else ():          # dua anggota tidak punya mayoritas
                missing = [line for line, holders in seen.items()
                           if need <= len(holders) < len(cluster) and m not in holders
                           and len(line) >= 12 and not _BOILERPLATE.match(line)]
                if not missing:
                    continue
                sample = max(missing, key=lambda line: (len(seen[line]), len(line)))
                holder = seen[sample][0]
                number, original = next((n, raw) for n, l, raw in body[holder] if l == sample)
                divergent.append({"file": m, "missing": len(missing), "sample": original[:140],
                                  "seen_at": f"{holder}:{number}"})
            similar.append({"layer": layer, "features": owners, "files": cluster, "similarity": round(average, 2),
                            "divergent": sorted(divergent, key=lambda d: (-d["missing"], d["file"]))})
    similar.sort(key=lambda c: (-len(c["files"]), -c["similarity"], c["layer"]))

    gaps: List[Dict[str, Any]] = []
    if len(features) >= GAP_FEATURES:
        owners_of: Dict[str, Set[str]] = defaultdict(set)
        for feature, rest in homes.values():
            if len(rest) > 1:
                owners_of[rest[0]].add(feature)
        for folder, have in sorted(owners_of.items()):
            if GAP_SHARE * len(features) <= len(have) < len(features):
                gaps.append({"layer": folder, "have": len(have), "of": len(features),
                             "missing": [f for f in features if f not in have]})
    return {"similar_layers": similar, "layer_gaps": gaps}


# --- Berkas tanpa pengimpor (47 V19) --------------------------------------------------------------

ENTRY_FILE = re.compile(r"(?:^|/)(?:main|hooks(?:\.server|\.client)?|service-worker|middleware|instrumentation(?:-client)?"
                        r"|proxy|setupTests|vitest\.setup|reportWebVitals)\.[a-z.]+$|\.config\.[a-z]+$|(?:^|/)lib/index\.[a-z]+$")
_GLOB_IMPORT = re.compile(r"import\.meta\.glob(?:Eager)?\(\s*\[?\s*['\"]([^'\"*\n]*)")
_URL_IMPORT = re.compile(r"new URL\(\s*['\"](\.[^'\"\n]+)['\"]\s*,\s*import\.meta\.url")
UNRESOLVED_SHARE = 0.05      # ambang yang sama dengan "graf tidak lengkap" di SKILL Phase 0


def orphan_files(root: Path, masked: Dict[str, str], zones: Dict[str, str], edges: List["Edge"], resolver: "Resolver",
                 test_files: List[str], counts: Dict[str, int], stack: str) -> List[Dict[str, Any]]:
    """Berkas dalam cakupan yang tidak diimpor berkas non-test mana pun — sisa template, kode mati, atau entri yang
    dimuat framework. Zona `routes` (cangkang aplikasi dan berkas rute), berkas entri/konfigurasi, dan berkas di bawah
    pola `import.meta.glob` tidak dihitung. Yang hanya diimpor test dilaporkan beserta test-nya.
    """
    imported = {e.target for e in edges}
    globbed: List[str] = []
    for rel, code in masked.items():
        for m in _URL_IMPORT.finditer(code):                       # worker: `new URL('./x.ts', import.meta.url)`
            imported.add(resolver.resolve(rel, m.group(1))[1])
        for m in _GLOB_IMPORT.finditer(code):
            base = os.path.normpath(os.path.join(os.path.dirname(rel), m.group(1)))
            globbed.append(base.rstrip("/") + "/")
    by_test: Dict[str, List[str]] = defaultdict(list)
    for rel in test_files:
        try:
            refs, _ = parse_imports(mask((root / rel).read_text(encoding="utf-8-sig")))
        except (OSError, UnicodeDecodeError):
            continue
        for ref in refs:
            verdict, target = resolver.resolve(rel, ref.spec)
            if verdict == "local" and target in masked and rel not in by_test[target]:
                by_test[target].append(rel)
    skipped = ("routes", "pages") if stack == "nextjs" else ("routes",)
    return [{"file": rel, "lines": counts[rel], "tests": by_test.get(rel, [])[:3]}
            for rel in sorted(masked)
            if rel not in imported and zones[rel] not in skipped and not ENTRY_FILE.search(rel)
            and not any(rel.startswith(g) for g in globbed)]


def suggest_scale(features: int, apps: int, composers: int, files: int) -> Tuple[str, str]:
    if apps >= 2:
        return "large", f"{apps} aplikasi di satu repo berbagi kode"
    if features >= 16:
        return "large", f"{features} fitur"
    facts = f"{features} fitur, {files} berkas, {composers} berkas fitur/shared menggabungkan ≥ {MANY_FEATURES} fitur"
    return ("medium" if features >= 4 or composers or files >= MEDIUM_FILES else "small"), facts


def measure(root: Path, path: str = "") -> Dict[str, Any]:
    profile = read_profile(root)
    configured = profile.get("source_root") if isinstance(profile.get("source_root"), str) else ""
    source = path or configured or ("src" if (root / "src").is_dir() else ".")
    source_root = (root / source).resolve()
    try:
        source_rel = source_root.relative_to(root).as_posix()
    except ValueError:
        raise ValueError(f"path `{source}` berada di luar repo")
    if not source_root.is_dir():
        raise ValueError(f"source root `{source}` tidak ada")
    prefix = "" if source_rel == "." else source_rel + "/"
    everything = list_files(root)
    all_code = [f for f in everything if f.endswith(CODE_EXT) and not f.endswith(".d.ts")]
    in_scope = [f for f in all_code if f.startswith(prefix)]
    files = [f for f in in_scope if not TEST_FILE.search(f[len(prefix):])]
    if not files:
        raise ValueError(f"tidak ada berkas kode di `{source_rel}`")
    app_root = source_root
    while app_root != root and not (app_root / "package.json").is_file():
        app_root = app_root.parent
    packages = workspace_packages(root, everything)
    resolver = Resolver(root, app_root, source_root, set(everything), packages)
    modules = Modules(source_rel, files)

    raw: Dict[str, str] = {}
    size: Dict[str, int] = {}
    unreadable: List[str] = []
    for rel in files:
        try:
            text = (root / rel).read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            unreadable.append(rel)
            continue
        if rel.endswith(".svelte"):
            size[rel] = sum(1 for line in text.splitlines() if line.strip())
            text = script_only(text)
        raw[rel] = text
    masked = {rel: mask(text) for rel, text in raw.items()}
    bare = {rel: mask(text, strings=True) for rel, text in raw.items()}
    lines = {rel: code_lines(code) for rel, code in masked.items()}

    edges: List[Edge] = []
    unresolved: List[str] = []
    dynamic: List[str] = []
    imports = 0
    for rel, code in masked.items():
        refs, dyn = parse_imports(code)
        dynamic += [f"{rel}:{n}" for n in dyn]
        for ref in refs:
            imports += 1
            verdict, target = resolver.resolve(rel, ref.spec)
            if verdict == "unresolved":
                unresolved.append(f"{rel}:{ref.line} `{ref.spec}`")
            elif verdict == "local" and target != rel and not TEST_FILE.search(target):
                edges.append(Edge(rel, ref.line, target, ref.names, edge_kind(ref, target)))

    zones = {rel: modules.zone(rel) for rel in masked}
    pairs: Dict[Tuple[str, str], List[Edge]] = defaultdict(list)
    shared_up: List[Edge] = []
    upward: List[Edge] = []
    fan_out: Dict[str, Set[str]] = defaultdict(set)
    file_graph: Dict[str, Set[str]] = defaultdict(set)
    for e in edges:
        a, b = zones[e.source], zones.get(e.target) or modules.zone(e.target)
        if b.startswith("feature:"):
            fan_out[e.source].add(b)
        if e.kind != "type":
            file_graph[e.source].add(e.target)
        if a == b:
            continue
        if a.startswith("feature:") and b.startswith("feature:"):
            pairs[(a[8:], b[8:])].append(e)
        elif a == "shared" and (b.startswith("feature:") or b in ("pages", "routes")):
            shared_up.append(e)
        elif (a.startswith("feature:") and b in ("pages", "routes")) or (a == "pages" and b == "routes"):
            upward.append(e)

    def show(edge: Edge) -> Dict[str, Any]:
        return {"at": f"{edge.source}:{edge.line}", "target": edge.target, "names": list(edge.names), "kind": edge.kind}

    runtime_graph: Dict[str, Set[str]] = defaultdict(set)
    for (a, b), items in pairs.items():
        if any(e.kind == "runtime" for e in items):
            runtime_graph[a].add(b)
    mutual = [{"features": [a, b], "evidence": [{"from": p[0], **show(e)} for p in ((a, b), (b, a))
                                                for e in pairs[p] if e.kind == "runtime"]}
              for a in sorted(runtime_graph) for b in sorted(runtime_graph[a]) if a < b and a in runtime_graph.get(b, ())]
    # Rute dan `pages/` memang bertugas menggabungkan fitur; yang dihitung penggabung di dalam fitur atau shared.
    composers = [rel for rel in masked if len(fan_out[rel]) >= MANY_FEATURES and zones[rel] not in ("routes", "pages")]
    # Komponen Svelte dinilai utuh: markup ikut menentukan ukurannya, walau impor hanya dibaca dari `<script>`.
    counts = {rel: size.get(rel, len(lines[rel])) for rel in masked}
    large = [{"file": rel, "lines": counts[rel], "features": sorted(z[8:] for z in fan_out[rel])}
             for rel in sorted(masked, key=lambda r: -counts[r])
             if counts[rel] >= LARGE_FILE_LINES or rel in composers]
    scattered: Dict[str, Set[str]] = defaultdict(set)
    for rel in masked:
        if zones[rel].startswith("feature:"):
            parent = Path(rel).parent
            home = parent.as_posix() if not feature_of(modules.parts(rel)) else ""
            scattered[zones[rel][8:]].add(home or "(folder fitur)")
    thin = [{"file": rel, "lines": counts[rel]} for rel in sorted(masked)
            if is_controller(rel) and counts[rel] <= 80 and not _LOGIC.search(bare[rel])]
    app_dirs = {Path(rel).parent.as_posix() for rel in everything if re.fullmatch(r"apps/[^/]+/package\.json", rel)}
    manifest = read_jsonc(app_root / "package.json")
    root_manifest = read_jsonc(root / "package.json")
    dependencies = {name for data in (manifest, root_manifest) for field in ("dependencies", "devDependencies")
                    if isinstance(data.get(field), dict) for name in data[field]}
    windows = code_windows(lines)
    blocks = duplicate_blocks(windows)
    stack = profile.get("stack") if isinstance(profile.get("stack"), str) else ""
    measured = set(files)
    orphans = orphan_files(root, masked, zones, edges, resolver, [f for f in in_scope if f not in measured], counts, stack)
    scale, reason = suggest_scale(len(modules.features), len(app_dirs), len(composers), len(masked))
    return {
        "status": "MEASURED",
        "source_root": source_rel,
        "stack": stack,
        "coverage": {"files": len(masked), "test_files_skipped": len(in_scope) - len(files), "imports": imports,
                     "unresolved": unresolved, "dynamic_imports": dynamic, "unreadable": unreadable},
        "shape": {"features": modules.features, "apps": sorted(app_dirs), "zones": dict(Counter(
                      z.split(":", 1)[0] for z in zones.values())),
                  "composition_layer": any(z == "pages" for z in zones.values()),
                  "boundary_tools": sorted(t for t in BOUNDARY_TOOLS if t in dependencies) + boundary_rules(root, app_root)},
        "scale": {"suggested": scale, "reason": reason},
        # Profil mencatat satu aplikasi; `--path` ke aplikasi lain tidak dibandingkan dengannya.
        "profile": profile_staleness(
            root, modules.features if not configured or source_rel == Path(configured).as_posix() else []),
        "modules": {
            "mutual_features": mutual,
            "feature_cycles": strongly_connected(runtime_graph),
            "file_cycles": strongly_connected(file_graph),
            "cross_feature": [{"from": a, "to": b, "count": len(items), "kinds": dict(Counter(e.kind for e in items)),
                               "evidence": [show(e) for e in sorted(items, key=lambda e: (e.kind != "runtime", e))]}
                              for (a, b), items in sorted(pairs.items(), key=lambda kv: (-len(kv[1]), kv[0]))],
            "shared_to_feature": [show(e) for e in shared_up],
            "upward": [show(e) for e in upward]},
        "structure": {"scattered_features": [{"feature": f, "places": sorted(p)} for f, p in sorted(scattered.items())
                                             if len(p) > 1]},
        "naming": {"outliers": naming_outliers(rel for rel in masked if feature_of(modules.parts(rel))), "indonesian": indonesian_names(bare, prefix)},
        "responsibility": {"large_or_composing": large},
        "simplicity": {"thin_controllers": thin, "repeated_functions": repeated_functions(bare),
                       "duplicate_blocks": blocks, "duplicate_pairs": duplicate_pairs(windows, blocks),
                       "repeated_decisions": repeated_decisions(lines), "orphans": orphans,
                       # Impor yang tak terselesaikan bisa saja menunjuk berkas "tanpa pengimpor".
                       "orphans_reliable": len(unresolved) <= UNRESOLVED_SHARE * imports},
        "consistency": consistency(modules, lines),
    }


# --- Keluaran ------------------------------------------------------------------------------------

def format_text(data: Dict[str, Any], limit: int) -> str:
    cov, shape, mod = data["coverage"], data["shape"], data["modules"]
    out = [f"STRUCTURE: {data['source_root']} · {cov['files']} berkas ({cov['test_files_skipped']} test dilewati) · "
           f"{cov['imports']} impor · {len(cov['unresolved'])} tak terselesaikan · "
           f"{len(cov['dynamic_imports'])} impor dinamis",
           f"Skala usulan: {data['scale']['suggested']} — {data['scale']['reason']}",
           f"Fitur ({len(shape['features'])}): {', '.join(shape['features']) or '—'}",
           f"Lapisan penggabung (pages/views/screens): {'ada' if shape['composition_layer'] else 'tidak ada'} · "
           f"alat penjaga batas: {', '.join(shape['boundary_tools']) or 'tidak terdeteksi'}"]

    stale = data["profile"]
    facts = ([f"fitur belum tercatat di `structure.md`: {', '.join(stale['unlisted_features'])}"]
             if stale["unlisted_features"] else [])
    if stale["feature_count"]:
        facts.append(f"`structure.md` menulis {stale['feature_count']['profile']} fitur, di disk "
                     f"{stale['feature_count']['disk']}")
    for key, what in (("missing_evidence", "berkas yang tidak ada"), ("missing_symbols", "simbol yang tidak ada lagi")):
        if stale[key]:
            facts.append(f"{len(stale[key])} bukti menunjuk {what} (" + ", ".join(stale[key][:5])
                         + (", …" if len(stale[key]) > 5 else "") + ")")
    if facts:
        out.append(f"PROFIL BASI: {'; '.join(facts)}")

    def section(title: str, rows: List[str]) -> None:
        out.append(f"\n## {title} ({len(rows)})")
        out.extend(f"- {r}" for r in rows[:limit])
        if len(rows) > limit:
            out.append(f"- … {len(rows) - limit} lagi (`--limit {len(rows)}` atau `--json`)")

    def link(e: Dict[str, Any]) -> str:
        return f"`{e['at']}` → `{e['target']}` ({', '.join(e['names'][:4]) or 'side effect'}; {e['kind']})"

    section("Fitur saling impor", [f"{' ↔ '.join(m['features'])}: " + "; ".join(
        link(next(e for e in m["evidence"] if e["from"] == feature)) for feature in m["features"])
        for m in mod["mutual_features"]])
    section("Siklus fitur", [" · ".join(g) for g in mod["feature_cycles"]])
    section("Siklus berkas", [" · ".join(g[:6]) + (f" · +{len(g) - 6}" if len(g) > 6 else "") for g in mod["file_cycles"]])
    section("Impor antar fitur", [f"{p['from']} → {p['to']}: {p['count']} "
                                  f"({', '.join(f'{k} {n}' for k, n in sorted(p['kinds'].items()))}) · "
                                  f"{link(p['evidence'][0])}" for p in mod["cross_feature"]])
    section("Shared mengimpor lapisan atas", [link(e) for e in mod["shared_to_feature"]])
    section("Fitur atau pages mengimpor lapisan atas", [link(e) for e in mod["upward"]])
    section("Fitur tersebar", [f"{s['feature']}: {', '.join(f'`{p}`' for p in s['places'])}"
                               for s in data["structure"]["scattered_features"]])
    section("Nama berkas menyimpang", [f"`{o['file']}` — {o['reason']}" for o in data["naming"]["outliers"]])
    section("Nama berbahasa Indonesia", [
        f"`{w['word']}` → {'/'.join(w['english'])}: {w['count']} tempat, mis. `{w['places'][0]}` "
        f"({', '.join(w['names'][:3])})" + (f" · KONSEP GANDA dengan `{', '.join(w['also_named'])}`" if w["also_named"] else "")
        for w in data["naming"]["indonesian"]])
    section("Berkas besar atau penggabung", [f"`{f['file']}` — {f['lines']} baris kode · {len(f['features'])} fitur"
                                             + (f" ({', '.join(f['features'])})" if f["features"] else "")
                                             for f in data["responsibility"]["large_or_composing"]])
    simple = data["simplicity"]
    section("Controller tanpa logika", [f"`{t['file']}` — {t['lines']} baris kode" for t in simple["thin_controllers"]])
    section("Fungsi bernama sama di ≥ 3 berkas", [f"`{r['name']}`: {', '.join(f'`{p}`' for p in r['files'][:5])}"
                                                  for r in simple["repeated_functions"]])
    section("Blok kode berulang di ≥ 3 berkas", [", ".join(f"`{p}`" for p in b["files"][:5])
                                                 + (f" +{len(b['files']) - 5}" if len(b["files"]) > 5 else "")
                                                 for b in simple["duplicate_blocks"]])
    section(f"Pasangan berkas dengan ≥ {PAIR_LINES} baris identik", [
        f"{' ↔ '.join(f'`{p}`' for p in d['files'])} — {d['lines']} baris" for d in simple["duplicate_pairs"]])
    section("Ekspresi keputusan berulang di ≥ 3 berkas", [
        f"{len(d['places'])} tempat: `{d['sample'][:140].replace('`', '')}` · {', '.join(f'`{p}`' for p in d['places'][:5])}"
        + (f" +{len(d['places']) - 5}" if len(d["places"]) > 5 else "") for d in simple["repeated_decisions"]])
    section("Berkas tanpa pengimpor" + ("" if simple["orphans_reliable"] else
                                         " — impor tak terselesaikan tinggi, periksa alias lebih dulu"), [
        f"`{o['file']}` — {o['lines']} baris kode"
        + (f" · hanya diimpor test: {', '.join(f'`{t}`' for t in o['tests'])}" if o["tests"] else "")
        for o in simple["orphans"]])
    same = data["consistency"]
    section("Lapisan serupa antar fitur", [
        f"`{c['layer']}` · {len(c['features'])} fitur · rata-rata {round(c['similarity'] * 100)}% sama"
        + (" · NYARIS SALINAN" if c["similarity"] >= NEAR_COPY else "") + " · "
        + ", ".join(f"`{f}`" for f in c["files"][:4]) + (f" +{len(c['files']) - 4}" if len(c["files"]) > 4 else "")
        for c in same["similar_layers"]])
    section("Anggota yang menyimpang dari pola mayoritas", [
        f"`{d['file']}` tanpa {d['missing']} baris yang dimiliki mayoritas `{c['layer']}`, mis. "
        f"`{d['sample'].replace('`', '')}` (`{d['seen_at']}`)"
        for c, d in sorted(((c, d) for c in same["similar_layers"] for d in c["divergent"]),
                           key=lambda cd: (-cd[1]["missing"], cd[1]["file"]))])
    section("Lapisan mayoritas yang absen", [
        f"`{g['layer']}/` ada di {g['have']} dari {g['of']} fitur · absen: {', '.join(g['missing'])}"
        for g in same["layer_gaps"]])
    section("Impor tak terselesaikan", cov["unresolved"])
    if cov["unreadable"]:
        section("Berkas bukan UTF-8", cov["unreadable"])
    out.append("\nSeluruh baris di atas adalah kandidat; buka kodenya sebelum menjadikannya temuan.")
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Pengukur struktur repo frontend (kandidat, bukan temuan)")
    parser.add_argument("--path", default="", help="source root yang diukur, relatif root repo")
    parser.add_argument("--limit", type=int, default=15, help="baris per daftar pada keluaran teks")
    parser.add_argument("--root", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    root = (Path(args.root) if args.root else find_repo_root()).resolve()
    problem = "" if is_git_repo(root) else f"`{root}` bukan repo git"
    if not problem:
        try:
            data = measure(root, args.path)
        except ValueError as exc:
            problem = str(exc)
    if problem:
        print(json.dumps({"status": "FAIL", "error": problem}, ensure_ascii=False, indent=2) if args.json
              else f"STRUCTURE: [FAIL] {problem}")
        return 1
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else format_text(data, max(1, args.limit)))
    return 0


if __name__ == "__main__":
    sys.exit(cli(main))
