#!/usr/bin/env python3
"""Frontend Brief Validator.

Menegakkan predikat brief yang **dapat divonis atas token** — struktur
frontmatter, kelengkapan seri unit, keasikliskan DAG, kuota berkas, co-location
test, larangan verifikasi per unit, placeholder, aksi berkas terhadap disk,
perintah verifikasi terhadap profil, penamaan lintas stack, tumpang tindih
berkas, cakupan terhadap `CONTRACT.md`, cakupan Acceptance Criteria, dan
keterpikulan tiap `SC-{n}` akar `TASK.md` lewat `fulfills` (Check G).

Plafon ronde audit Gate Plan Review **tidak** di sini lagi: ia dijaga
`skills/_common/review_round.py`, yang juga dibaca `chain.py approve`.

Predikat yang menuntut penilaian (apakah brief benar-benar mengerjakan yang
kontrak janjikan, apakah pemecahan unitnya masuk akal) **tidak** ada di sini;
itu wewenang `frontend:doc-reviewer`. Pemisahan itulah alasan skrip ini ada:
subagent berbayar tidak boleh membakar satu dispatch untuk menghitung ulang hal
yang deterministik.

Dipakai `frontend:plan` (per brief dan per batch), `chain.py approve --row
BRIEF` (syarat approval breakdown), dan `frontend:architect` (prasyarat).

Zero external dependencies (Python Standard Library only). Satu impor
intra-plugin: `skills/_common/precondition_lib.py` — parser frontmatter yang
sama dengan seluruh gerbang lain, supaya status brief tidak pernah divonis
berbeda oleh dua skrip.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_common"))
from precondition_lib import (  # noqa: E402
    profile_dir_for,
    TASKDIR_PATTERN,
    FrontmatterError,
    ac_rows,
    brief_actions,
    emit_rules,
    FILE_ACTIONS,
    inside_root,
    normalize_taskdir,
    section_lines,
    split_frontmatter,
    table_cells,
    parse_berkas,
    sc_ids,
    success_criteria,
    task_history,
    find_placeholders,
    PLACEHOLDER_ACTION,
)
from precondition_lib import cli  # noqa: E402
BRIEF_PATTERN = re.compile(r"^brief-(\d{2})-[a-z0-9-]+\.md$")

REQUIRED_FM_FIELDS = [
    "status", "slug", "stack", "based_on", "order", "unit",
    "total_units", "depends_on", "fulfills", "covers", "files_touched", "verification",
]
VALID_STATUS = {"READY", "DONE", "BLOCKED"}
LIST_FIELDS = ("depends_on", "fulfills", "covers", "files_touched", "verification")
LOCKED_STATUS = {"DONE", "BLOCKED"}

REQUIRED_SECTIONS = [
    "## 1. Intent & Scope Boundaries",
    "## 2. Interfaces & Contracts",
    "## 3. Current Repo State & Reference Symbols",
    "## 4. Implementation Steps",
    "## 5. Done Criteria & Verification Baseline",
]

# Check F — larangan verifikasi per unit di seksi 4.
#
# Tiga pola sempit, bukan satu pola lebar. Pola lebar "kata kerja + nama
# perintah dalam 40 karakter" menandai kalimat sah seperti "pastikan berkas
# test pendamping terdaftar": `test` di situ kata benda, bukan perintah.
_CMD = (r"typecheck|type-check|tsc|svelte-check|lint|eslint|vitest|jest|build"
        r"|dev server|npm run|pnpm|yarn|npx")
# Kata pengisi yang boleh berdiri antara kata kerja dan nama perintah.
_FILLER = r"(?:(?:perintah|skrip|ulang|kembali|seluruh|semua|lagi|dulu|juga)\s+){0,2}"

FORBIDDEN_RUN = [
    # 1. Kata kerja eksekusi langsung pada nama perintah: "jalankan typecheck".
    #    `test` ikut di sini karena "jalankan test" tidak punya bacaan lain.
    re.compile(rf"\b(?:jalankan|jalankanlah|eksekusi|eksekusikan|run)\b\s+{_FILLER}"
               rf"[`'\"]?\b(?:{_CMD}|tests?)\b", re.IGNORECASE),
    # 2. Kata kerja penjaminan pada nama perintah: "pastikan build lolos".
    #    `test` sengaja TIDAK ikut — "pastikan berkas test terdaftar" sah.
    re.compile(rf"\b(?:pastikan|memastikan)\b[^.\n]{{0,30}}?\b(?:{_CMD})\b",
               re.IGNORECASE),
    # 3. Penjaminan atas hasil test: "pastikan seluruh test lulus".
    re.compile(r"\b(?:pastikan|memastikan)\b[^.\n]{0,30}?\btests?\b[^.\n]{0,20}?"
               r"\b(?:lolos|lulus|hijau|passing|pass|berhasil|bersih)\b", re.IGNORECASE),
]


def forbidden_run(line: str) -> bool:
    """True bila baris menyuruh menjalankan verifikasi terminal."""
    return any(p.search(line) for p in FORBIDDEN_RUN)
TERMINAL_HINT = re.compile(
    r"\b(typecheck|type-check|tsc|svelte-check|lint|eslint|vitest|jest|npm run|pnpm|yarn|npx|build)\b",
    re.IGNORECASE,
)
CLOSING_MARK = "(verifikasi penutup)"

# Check T — layer yang wajib punya test pendamping.
TEST_REQUIRED_DIRS = ("services/", "view-model/", "hooks/api/", "controllers/")
TEST_FILE = re.compile(r"\.(test|spec)\.[a-z]+$", re.IGNORECASE)

# Check L — kuota berkas non-test per brief.
MAX_FILES = 5
# Brief mekanis (47 V10): satu substitusi yang sama diulang di banyak berkas (ganti path impor, ganti nama simbol,
# pindah berkas) tanpa mengubah perilaku. Kuota 5 memecah refaktor seperti itu menjadi puluhan unit yang isinya
# identik; kuotanya dilonggarkan, dan imbalannya pola wajib ditulis sebagai satu baris yang dapat diperiksa reviewer.
MECHANICAL_FIELD = "mechanical"
MECHANICAL_MAX_FILES = 20
MECHANICAL_LINE = re.compile(r"^- \*\*Pola mekanis\*\*:\s*`[^`]+`\s*\u2192\s*`[^`]+`")
MECHANICAL_FORMAT = "- **Pola mekanis**: `<sebelum>` \u2192 `<sesudah>`"
DRIFT_FORMAT = "- <warisan> \u2192 <modern> \u00b7 deteksi `<pola> @ <glob>`"


def is_mechanical(fm: Dict[str, Any]) -> bool:
    return str(fm.get(MECHANICAL_FIELD, "")).strip().lower() == "true"

# Check K — penamaan lintas stack.
REACT_STACKS = {"react-vite", "react-native", "nextjs"}
SVELTE_STACKS = {"sveltekit", "svelte-vite"}
REACT_HOOK_FILE = re.compile(r"/use[A-Z][A-Za-z0-9]*\.ts$")

# Check P — resep deteksi pada baris Drift profil.
DRIFT_ROW = re.compile(
    r"^\s*-\s+(?P<warisan>.+?)\s+\u2192\s+(?P<modern>.+?)\s+\u00b7\s+deteksi\s+"
    r"`(?P<pola>[^`]+?)\s*@\s*(?P<glob>[^`]+?)`"          # satu span: `pola @ glob`
    r"|^\s*-\s+(?P<warisan2>.+?)\s+\u2192\s+(?P<modern2>.+?)\s+\u00b7\s+deteksi\s+"
    r"`(?P<pola2>[^`]+?)`\s*@\s*`(?P<glob2>[^`]+?)`"      # dua span: `pola` @ `glob`
)

# Check V — operator shell di perintah yang bukan salinan persis perintah profil (12 J14): `verification`
# dijalankan `run_verification.py` lewat shell, jadi `pnpm test || true` bukan argumen path/pola.
SHELL_META = re.compile(r"[;&|$`<>\n\r]")
EMPTY_ANCHOR = {"", "-", "—", "–"}
CARRIER_STATUS = ("READY", "DONE")


def parse_frontmatter(text: str) -> Tuple[Dict[str, Any], str]:
    """Pembungkus ketat parser bersama: frontmatter rusak adalah `FrontmatterError`."""
    return split_frontmatter(text, strict=True)


def read_section(text: str, heading: str) -> str:
    """Ambil badan satu heading markdown sampai heading setingkat berikutnya.

    Pemotong seksi bersama `precondition_lib.section_lines`: heading di dalam blok kode ``` atau ~~~
    bukan heading (12 J40).
    """
    return "\n".join(section_lines(text, heading))


def strip_code_fences(text: str) -> str:
    """Buang blok kode berpagar ``` atau ~~~; contoh kode bukan instruksi menjalankan sesuatu."""
    return re.sub(r"(```|~~~).*?\1", "", text, flags=re.DOTALL)


class BriefValidator:
    def __init__(
        self,
        taskdir: str,
        root: Optional[Path] = None,
        brief_filter: Optional[str] = None,
        contract_mode: bool = False,
        max_files_per_unit: int = MAX_FILES,
        profile_dir: Optional[str] = None,
    ):
        self.root = (root or self._find_repo_root()).resolve()
        self.taskdir_rel = normalize_taskdir(taskdir)
        self.taskdir = (self.root / self.taskdir_rel).resolve()
        self.brief_filter = brief_filter
        self.contract_mode = contract_mode
        self.max_files = max_files_per_unit
        self.profile_dir = profile_dir_for(self.root, profile_dir)
        self.stacks_dir = Path(__file__).resolve().parents[2] / "profile" / "stacks"
        self.briefs: List[Dict[str, Any]] = []
        self.results: List[Dict[str, Any]] = []
        self._events: Optional[List[Dict[str, Any]]] = None
        self.fatal: Optional[str] = None

    @staticmethod
    def _find_repo_root() -> Path:
        try:
            out = subprocess.check_output(
                ["git", "rev-parse", "--show-toplevel"],
                stderr=subprocess.DEVNULL, universal_newlines=True,
            ).strip()
            return Path(out)
        except Exception:
            return Path.cwd()

    def _add(self, cid: str, name: str, status: str, summary: str,
             action: str = "", details: Optional[List[str]] = None) -> None:
        self.results.append({
            "id": cid, "name": name, "status": status,
            "summary": summary, "action": action, "details": details or [],
        })

    # ------------------------------------------------------------------ load

    def load(self) -> bool:
        if not TASKDIR_PATTERN.match(self.taskdir_rel):
            self.fatal = (
                f"taskdir `{self.taskdir_rel}` tidak berpola "
                "`frontenddev/docs/<YYMMDDhhmm>-<slug>`"
            )
            return False
        if not self.taskdir.is_dir():
            self.fatal = f"taskdir `{self.taskdir_rel}` tidak ada di {self.root}"
            return False

        for path in sorted(self.taskdir.glob("brief-*.md")):
            m = BRIEF_PATTERN.match(path.name)
            if not m:
                self.fatal = (
                    f"`{path.name}` tidak berpola `brief-<NN>-<unit>.md`"
                )
                return False
            text = path.read_text(encoding="utf-8")
            try:
                fm, body = parse_frontmatter(text)
            except FrontmatterError as exc:
                self.fatal = f"{path.name}: {exc}"
                return False
            status = str(fm.get("status", "")).strip()
            self.briefs.append({
                "path": path,
                "name": path.name,
                "nn": m.group(1),
                "fm": fm,
                "body": body,
                "text": text,
                "status": status,
                "locked": status in LOCKED_STATUS,
            })

        if not self.briefs:
            self.fatal = f"tidak ada `brief-*.md` di `{self.taskdir_rel}`"
            return False
        return True

    def active(self) -> List[Dict[str, Any]]:
        """Brief yang ditagih predikat rencana: tidak terkunci, dan lolos filter."""
        out = [b for b in self.briefs if not b["locked"]]
        if self.brief_filter:
            out = [b for b in out if b["nn"] == self.brief_filter]
        return out

    # ---------------------------------------------------------------- checks

    def run_all(self) -> bool:
        if not self.load():
            return False
        self._check_s_struct()
        self._check_n_series()
        self._check_d_dag()
        self._check_l_quota()
        self._check_t_test_colocation()
        self._check_f_no_run()
        self._check_b_placeholder()
        self._check_r_repo_state()
        self._check_v_verification()
        self._check_k_naming()
        self._check_o_overlap()
        self._check_e_contract()
        self._check_c_acceptance()
        self._check_p_drift()
        self._check_g_fulfills()
        self._check_m_remedies()
        return not any(r["status"] == "FAIL" for r in self.results)

    def _files(self, brief: Dict[str, Any]) -> List[str]:
        value = brief["fm"].get("files_touched", [])
        return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []

    def carriers(self) -> List[Dict[str, Any]]:
        """Brief yang sah memikul SC/AC/berkas kontrak: `READY` atau `DONE` (12 J24).

        Brief `BLOCKED` sudah di-rollback dan tidak pernah naik lagi; janjinya dipikul remedinya, atau
        belum dipikul siapa pun — selaras Check O.
        """
        return [b for b in self.briefs if b["status"] in CARRIER_STATUS]

    def _check_s_struct(self) -> None:
        """Berlaku atas **seluruh** brief, termasuk yang terkunci: brief `DONE` tanpa seksi atau
        tanpa field bukanlah unit yang pernah dieksekusi, melainkan status yang diketik."""
        cid, name = "S", "Struktur frontmatter & seksi"
        targets = [b for b in self.briefs if not self.brief_filter or b["nn"] == self.brief_filter]
        problems: List[str] = []
        for b in targets:
            missing = [f for f in REQUIRED_FM_FIELDS if f not in b["fm"]]
            if missing:
                problems.append(f"{b['name']}: field frontmatter hilang → {', '.join(missing)}")
            for f in LIST_FIELDS:
                if f in b["fm"] and not isinstance(b["fm"][f], list):
                    problems.append(f"{b['name']}: `{f}` wajib list (`[...]` atau butir `- `), bukan skalar")
            if b["status"] not in VALID_STATUS:
                problems.append(
                    f"{b['name']}: status `{b['status']}` di luar "
                    f"{sorted(VALID_STATUS)}"
                )
            flag = str(b["fm"].get(MECHANICAL_FIELD, "false")).strip().lower()
            if flag not in ("true", "false"):
                problems.append(f"{b['name']}: `{MECHANICAL_FIELD}: {flag}` wajib `true` atau `false`")
            elif flag == "true" and not any(
                    MECHANICAL_LINE.match(line)
                    for line in strip_code_fences(read_section(b["body"], REQUIRED_SECTIONS[3])).splitlines()):
                problems.append(f"{b['name']}: brief `{MECHANICAL_FIELD}: true` wajib memuat satu baris pola di seksi 4 "
                                f"berbentuk `{MECHANICAL_FORMAT}`")
            unit = str(b["fm"].get("unit", "")).strip()
            if "unit" in b["fm"] and not (unit.isdigit() and int(unit) == int(b["nn"])):
                problems.append(f"{b['name']}: `unit: {unit or '(kosong)'}` ≠ nomor nama berkas `{b['nn']}` (12 J32)")
            pos = -1
            for heading in REQUIRED_SECTIONS:
                idx = b["body"].find("\n" + heading)
                if idx == -1:
                    problems.append(f"{b['name']}: seksi `{heading}` tidak ada")
                    continue
                if idx < pos:
                    problems.append(f"{b['name']}: seksi `{heading}` tidak berurutan")
                pos = idx
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} pelanggaran struktur",
                      "Samakan frontmatter dan judul seksi dengan "
                      "`templates/brief-template.md` bagian 1, persis huruf demi huruf.",
                      problems)
        else:
            self._add(cid, name, "PASS", f"{len(targets)} brief berstruktur sah")

    def _check_n_series(self) -> None:
        cid, name = "N", "Kelengkapan seri unit"
        nns = [b["nn"] for b in self.briefs]
        problems: List[str] = []
        expected = [f"{i:02d}" for i in range(1, len(self.briefs) + 1)]
        if sorted(nns) != expected:
            problems.append(
                f"nomor unit {sorted(nns)} bukan seri berurutan dari `01` "
                f"(diharapkan {expected})"
            )
        # Brief terkunci mempertahankan `total_units` saat ia ditulis: APPEND tidak menyunting
        # brief DONE/BLOCKED, jadi hanya brief aktif yang ditagih menyebut jumlah akhir.
        pool = [b for b in self.briefs if not b["locked"]]
        totals = {str(b["fm"].get("total_units", "")).strip().lstrip("0") or "0" for b in pool}
        if len(totals) > 1:
            problems.append(f"`total_units` tidak seragam antar brief aktif: {sorted(totals)}")
        declared = totals.pop() if len(totals) == 1 else None
        # Nilai ber-nol-depan ("03") dan tanpa ("3") setara; template memakai dua digit.
        if declared is not None and declared != str(len(self.briefs)):
            problems.append(
                f"`total_units: {declared}` tidak sama dengan jumlah brief "
                f"({len(self.briefs)})"
            )
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} cacat seri",
                      "Perbaiki penomoran `unit`; `total_units` brief aktif = jumlah seluruh brief. "
                      "Brief DONE/BLOCKED tidak disunting.",
                      problems)
        else:
            self._add(cid, name, "PASS", f"seri 01..{len(self.briefs):02d} lengkap")

    def _check_d_dag(self) -> None:
        cid, name = "D", "DAG dependensi"
        known = {b["nn"] for b in self.briefs}
        edges: Dict[str, List[str]] = {}
        problems: List[str] = []
        for b in self.briefs:
            deps = b["fm"].get("depends_on", [])
            deps = [str(d).strip() for d in deps] if isinstance(deps, list) else []
            edges[b["nn"]] = deps
            for d in deps:
                if d not in known:
                    problems.append(f"{b['name']}: `depends_on` menunjuk unit `{d}` yang tidak ada")
                elif d >= b["nn"]:
                    problems.append(
                        f"{b['name']}: `depends_on` menunjuk `{d}` yang tidak lebih kecil "
                        f"dari `{b['nn']}` — urutan eksekusi tidak dapat ditentukan"
                    )
        state: Dict[str, int] = {}

        def visit(node: str, trail: List[str]) -> None:
            if state.get(node) == 2:
                return
            if state.get(node) == 1:
                problems.append(f"siklus dependensi: {' -> '.join(trail + [node])}")
                return
            state[node] = 1
            for nxt in edges.get(node, []):
                if nxt in edges:
                    visit(nxt, trail + [node])
            state[node] = 2

        for nn in edges:
            visit(nn, [])
        roots = [nn for nn, deps in edges.items() if not deps]
        if edges and not roots:
            problems.append("tidak ada unit akar (`depends_on: []`); rantai tidak punya titik mulai")
        # Remedi yang bergantung (langsung/transitif) pada unit asalnya tidak pernah dapat berangkat: unit
        # `BLOCKED` hanya tertutup lewat remedinya sendiri (12 J58, `TERHENTI (DAG)`). Hanya brief `READY` —
        # brief terkunci adalah riwayat.
        for b in self.briefs:
            origin = str(b["fm"].get("remedies", "") or "").strip()
            if not origin or b["status"] != "READY":
                continue
            seen, stack = set(), list(edges.get(b["nn"], []))
            while stack:
                d = stack.pop()
                if d not in seen:
                    seen.add(d)
                    stack.extend(edges.get(d, []))
            if origin in seen:
                problems.append(f"{b['name']}: remedi unit `{origin}` bergantung pada unit asalnya lewat `depends_on` "
                                f"— `{origin}` hanya tertutup lewat remedinya sendiri, jadi brief ini tidak pernah "
                                f"dapat berangkat; tunjuk prasyarat `{origin}` sendiri, bukan `{origin}`")
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} cacat DAG",
                      "Buat `depends_on` linier satu arah ke unit bernomor lebih kecil; "
                      "hapus siklus.", problems)
        else:
            self._add(cid, name, "PASS", f"{len(edges)} unit asiklik dan terjangkau")

    def _check_l_quota(self) -> None:
        cid, name = "L", "Kuota berkas per unit"
        targets = self.active()
        if not targets:
            self._add(cid, name, "SKIP", "seluruh brief terkunci")
            return
        problems: List[str] = []
        for b in targets:
            files = self._files(b)
            deleted = self._deleted(b)
            non_test = [f for f in files if not TEST_FILE.search(f) and f not in deleted]
            quota = MECHANICAL_MAX_FILES if is_mechanical(b["fm"]) else self.max_files
            if not files:
                problems.append(f"{b['name']}: `files_touched` kosong")
            if len(non_test) > quota:
                problems.append(
                    f"{b['name']}: {len(non_test)} berkas non-test melampaui kuota "
                    f"{quota}{' (brief mekanis)' if is_mechanical(b['fm']) else ''} → {non_test}"
                )
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} unit melampaui kuota",
                      f"Pecah unit sampai maksimal {self.max_files} berkas non-test per brief. Satu substitusi yang "
                      f"sama di banyak berkas boleh dijadikan brief `{MECHANICAL_FIELD}: true` (kuota "
                      f"{MECHANICAL_MAX_FILES}); aturannya: `validate_briefs.py --rules`.", problems)
        else:
            self._add(cid, name, "PASS", f"{len(targets)} unit di dalam kuota")

    def _check_t_test_colocation(self) -> None:
        cid, name = "T", "Co-location test"
        targets = self.active()
        if not targets:
            self._add(cid, name, "SKIP", "seluruh brief terkunci")
            return
        problems: List[str] = []
        for b in targets:
            deleted = self._deleted(b)
            files = [f for f in self._files(b) if f not in deleted]
            tests = [f for f in files if TEST_FILE.search(f)]
            # Brief mekanis (47 V10) tidak mengubah perilaku berkas yang disuntingnya, jadi berkas `MODIFY` dijaga
            # suite yang sudah ada lewat verifikasi penutup; hanya logic yang baru lahir (`CREATE`) wajib ber-test.
            created = ({p for p, (a, _) in self._action_table(b).items() if a == "CREATE"}
                       if is_mechanical(b["fm"]) else None)
            for f in files:
                if TEST_FILE.search(f):
                    continue
                if not any(seg in f for seg in TEST_REQUIRED_DIRS):
                    continue
                if created is not None and f not in created:
                    continue
                stem = Path(f).name
                stem = stem[: stem.rfind(".")] if "." in stem else stem
                # Modul rune `x.controller.svelte.ts` berpasangan dengan `x.controller.svelte.test.ts` maupun
                # `x.controller.test.ts` (47 V2): `.svelte` di situ penanda kompilator, bukan bagian nama unit.
                stems = [stem] + ([stem[: -len(".svelte")]] if stem.endswith(".svelte") else [])
                if not any(Path(t).name.startswith(s + ".") for t in tests for s in stems):
                    problems.append(
                        f"{b['name']}: `{f}` berlayer logic tanpa berkas test pendamping "
                        "di `files_touched` yang sama"
                    )
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} berkas logic tanpa test",
                      "Tambahkan berkas `*.test.*` pendamping ke `files_touched` brief "
                      "yang sama; implementor dilarang menyentuh berkas di luar daftar.",
                      problems)
        else:
            self._add(cid, name, "PASS", "seluruh berkas logic baru berpasangan test")

    def _check_f_no_run(self) -> None:
        cid, name = "F", "Larangan verifikasi per unit"
        targets = self.active()
        if not targets:
            self._add(cid, name, "SKIP", "seluruh brief terkunci")
            return
        problems: List[str] = []
        for b in targets:
            steps = strip_code_fences(read_section(b["body"], REQUIRED_SECTIONS[3]))
            for line in steps.splitlines():
                if forbidden_run(line):
                    problems.append(
                        f"{b['name']} seksi 4: instruksi menjalankan perintah terminal → "
                        f"{line.strip()[:90]}"
                    )
            done = read_section(b["body"], REQUIRED_SECTIONS[4])
            for line in done.splitlines():
                if not line.strip().startswith("- ["):
                    continue
                if TERMINAL_HINT.search(line) and CLOSING_MARK not in line:
                    problems.append(
                        f"{b['name']} seksi 5: butir terminal tanpa penanda "
                        f"`{CLOSING_MARK}` → {line.strip()[:90]}"
                    )
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} pelanggaran",
                      "Hapus langkah menjalankan terminal dari seksi 4, dan beri "
                      f"penanda `{CLOSING_MARK}` pada tiap butir Done Criteria berbasis perintah.",
                      problems)
        else:
            self._add(cid, name, "PASS", "nol instruksi eksekusi terminal per unit")

    def _check_b_placeholder(self) -> None:
        cid, name = "B", "Placeholder tersisa"
        targets = self.active()
        if not targets:
            self._add(cid, name, "SKIP", "seluruh brief terkunci")
            return
        problems: List[str] = []
        for b in targets:
            for heading in REQUIRED_SECTIONS[1:]:
                body = strip_code_fences(read_section(b["body"], heading))
                for line in body.splitlines():
                    if find_placeholders(line):
                        problems.append(
                            f"{b['name']} `{heading[:6].strip()}`: placeholder tersisa → "
                            f"{line.strip()[:90]}"
                        )
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} placeholder",
                      "Seksi 2–5: " + PLACEHOLDER_ACTION + " Implementor membaca brief apa adanya.",
                      problems)
        else:
            self._add(cid, name, "PASS", "seksi 2–5 bebas placeholder")

    def _deleted(self, brief: Dict[str, Any]) -> Set[str]:
        """Berkas ber-aksi `DELETE` (36 D1): dihapus `architect` saat commit unit, bukan dikerjakan implementor —
        tidak dihitung kuota L, tidak menuntut atau menjadi test pendamping (T), dan bukan bukti AC (C)."""
        return {p for p, (a, _) in self._action_table(brief).items() if a == "DELETE"}

    def _action_table(self, brief: Dict[str, Any]) -> Dict[str, Tuple[str, str]]:
        """Baca tabel aksi seksi 3 menjadi {path: (aksi, anchor)} — pembaca bersama `brief_actions` (36 S1)."""
        return brief_actions(brief["body"])

    def _check_r_repo_state(self) -> None:
        cid, name = "R", "Aksi & anchor berkas vs disk"
        targets = self.active()
        if not targets:
            self._add(cid, name, "SKIP", "seluruh brief terkunci")
            return
        problems: List[str] = []
        for b in targets:
            actions = self._action_table(b)
            files = self._files(b)
            if not actions:
                problems.append(
                    f"{b['name']} seksi 3: tabel aksi berkas "
                    "(`| CREATE \\| MODIFY \\| DELETE | <path> |`) tidak ada"
                )
                continue
            upstream_created = {
                p: o["nn"] for o in self.briefs if o["nn"] < b["nn"] and o["status"] != "BLOCKED"
                for p, (a, _) in self._action_table(o).items() if a == "CREATE"
            }
            upstream_deleted = {
                p: o["nn"] for o in self.briefs if o["nn"] < b["nn"] and o["status"] != "BLOCKED"
                for p, (a, _) in self._action_table(o).items() if a == "DELETE"
            }
            for f in files:
                if not inside_root(self.root, f):
                    problems.append(f"{b['name']}: `{f}` di luar root repo (path absolut atau `..`) — "
                                    "rantai hanya menyentuh berkas repo ini")
                    continue
                if f not in actions:
                    problems.append(f"{b['name']}: `{f}` tidak punya baris aksi di seksi 3")
                    continue
                act, anchor = actions[f]
                if f in upstream_deleted:
                    problems.append(
                        f"{b['name']}: `{f}` ditandai {act} tetapi sudah di-DELETE brief hulu "
                        f"`{upstream_deleted[f]}` — berkas itu tidak ada lagi saat unit ini berangkat"
                    )
                    continue
                if act == "DELETE":
                    if not ((self.root / f).is_file() or f in upstream_created):
                        problems.append(
                            f"{b['name']}: `{f}` ditandai DELETE tetapi tidak ada di disk "
                            "(dan tidak di-CREATE brief hulu)"
                        )
                    continue
                if act == "CREATE" and f in upstream_created:
                    problems.append(
                        f"{b['name']}: `{f}` ditandai CREATE tetapi sudah di-CREATE brief hulu "
                        f"`{upstream_created[f]}` — unit ini wajib MODIFY ber-Anchor"
                    )
                    continue
                exists = (self.root / f).exists() or (act == "MODIFY" and f in upstream_created)
                if act == "CREATE" and exists:
                    problems.append(
                        f"{b['name']}: `{f}` ditandai CREATE tetapi sudah ada di disk"
                    )
                if act == "MODIFY":
                    if not exists:
                        problems.append(
                            f"{b['name']}: `{f}` ditandai MODIFY tetapi belum ada di disk"
                        )
                    if anchor.strip("` ") in EMPTY_ANCHOR:
                        problems.append(
                            f"{b['name']}: `{f}` ditandai MODIFY tanpa kolom `Anchor` — "
                            "batas scope berhenti di nama berkas dan simbol lain di "
                            "dalamnya bebas disunting"
                        )
            for path in actions:
                if path not in files:
                    problems.append(
                        f"{b['name']}: baris aksi `{path}` tidak ada di `files_touched`"
                    )
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} ketidakcocokan",
                      "Samakan tabel aksi seksi 3 dengan `files_touched` dan keadaan "
                      "disk nyata; jalankan ulang Check 1 Rekonsiliasi.", problems)
        else:
            self._add(cid, name, "PASS", "aksi berkas cocok dengan keadaan disk")

    def _profile_file(self, name: str) -> Optional[str]:
        """Baca satu berkas profil modular, atau `None` bila ia tidak ada.

        Profil modular membuat tiap check membaca hanya berkas yang ia butuhkan;
        yang hilang divonis per berkas, bukan per profil, supaya pesannya menunjuk
        tepat ke yang perlu ditulis ulang.
        """
        path = self.profile_dir / name
        if not path.is_file():
            return None
        return path.read_text(encoding="utf-8")

    def _adapter_text(self, stack: str) -> Optional[str]:
        path = self.stacks_dir / f"{stack}.md"
        if not path.is_file():
            return None
        return path.read_text(encoding="utf-8")

    @staticmethod
    def _commands(text: str) -> Set[str]:
        """Perintah utuh: span ber-backtick dan baris polos berawalan runner paket."""
        runner = re.compile(r"^(?:pnpm|npm|yarn|npx|bun|bunx|node|svelte-kit|svelte-check|tsc|vitest|jest|expo|eslint)\b")
        found: Set[str] = set()
        for m in re.finditer(r"`([^`\n]+)`", text):
            cand = " ".join(m.group(1).split())
            if runner.match(cand):
                found.add(cand)
        for line in text.splitlines():
            cand = " ".join(line.strip().lstrip("-* ").split())
            if runner.match(cand) and "`" not in cand and "|" not in cand:
                found.add(cand)
        return found

    @staticmethod
    def _tools(text: str) -> Set[str]:
        return set(
            t.lower() for t in re.findall(
                r"\b(tsc|svelte-check|svelte-kit|eslint|prettier|vitest|jest|"
                r"vite|expo|metro|playwright|check|lint|test|build|typecheck)\b",
                text, re.IGNORECASE,
            )
        )

    def _check_v_verification(self) -> None:
        cid, name = "V", "Perintah verifikasi vs profil"
        targets = self.active()
        if not targets:
            self._add(cid, name, "SKIP", "seluruh brief terkunci")
            return
        baseline = self._profile_file("commands.md")
        if baseline is None:
            self._add(cid, name, "WARN",
                      "berkas profil `commands.md` tidak ditemukan",
                      "Jalankan `frontend:profile` lebih dulu; tanpa baseline, "
                      "perintah verifikasi tidak dapat divonis.")
            return
        stack = str(self.briefs[0]["fm"].get("stack", "")).strip()
        adapter = self._adapter_text(stack) or ""
        allowed_cmds = self._commands(baseline) | self._commands(read_section(adapter, "## Commands"))
        problems: List[str] = []
        for b in targets:
            cmds = b["fm"].get("verification", [])
            cmds = [c for c in cmds if isinstance(c, str)] if isinstance(cmds, list) else []
            if not cmds:
                problems.append(f"{b['name']}: `verification` kosong")
            for cmd in cmds:
                norm = " ".join(cmd.split())
                if norm in allowed_cmds:
                    continue
                if SHELL_META.search(cmd):
                    problems.append(
                        f"{b['name']}: perintah `{cmd}` membawa operator shell (`;` `&` `|` `$` backtick `<` `>`) — "
                        "perintah dijalankan lewat shell; operator hanya sah bila perintah sama persis "
                        "dengan perintah profil (12 J14)"
                    )
                elif not any(norm.startswith(c + " ") for c in allowed_cmds):
                    problems.append(
                        f"{b['name']}: perintah `{cmd}` bukan perintah `commands.md` profil atau "
                        "`## Commands` adapter (boleh ditambah argumen path/pola di belakangnya)"
                    )
            if stack in SVELTE_STACKS:
                joined = " ".join(cmds)
                if re.search(r"\btsc\b", joined) and "svelte-check" not in joined:
                    problems.append(
                        f"{b['name']}: repo Svelte memakai `tsc` tanpa `svelte-check` — "
                        "`tsc --noEmit` tidak memeriksa berkas `.svelte`, jadi verifikasi "
                        "penutupnya hijau semu"
                    )
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} perintah tidak sah",
                      "Salin perintah dari `commands.md` profil atau "
                      "`## Commands` adapter; dilarang mengetik dari ingatan stack lain.",
                      problems)
        else:
            self._add(cid, name, "PASS", "seluruh perintah verifikasi dikenali profil")

    def _check_k_naming(self) -> None:
        cid, name = "K", "Penamaan lintas stack"
        targets = self.active()
        if not targets:
            self._add(cid, name, "SKIP", "seluruh brief terkunci")
            return
        problems: List[str] = []
        for b in targets:
            stack = str(b["fm"].get("stack", "")).strip()
            if stack not in REACT_STACKS | SVELTE_STACKS:
                problems.append(
                    f"{b['name']}: `stack: {stack or '(kosong)'}` di luar adapter yang ada "
                    f"({sorted(REACT_STACKS | SVELTE_STACKS)})"
                )
                continue
            for f in self._files(b):
                if stack in REACT_STACKS:
                    if f.endswith(".svelte"):
                        problems.append(f"{b['name']}: berkas `.svelte` di stack `{stack}` → `{f}`")
                    if "/$lib/" in f or f.startswith("src/lib/features/"):
                        problems.append(
                            f"{b['name']}: letak khas SvelteKit di stack `{stack}` → `{f}`"
                        )
                else:
                    if f.endswith(".tsx"):
                        problems.append(f"{b['name']}: berkas `.tsx` di stack `{stack}` → `{f}`")
                    if REACT_HOOK_FILE.search("/" + f):
                        problems.append(
                            f"{b['name']}: penamaan hook React `use*.ts` di stack `{stack}` → `{f}`"
                        )
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} nama berkas silang stack",
                      "Ikuti `## Layer taxonomy` adapter `stack` brief; satu taskdir "
                      "hidup di bawah satu Stack ID.", problems)
        else:
            self._add(cid, name, "PASS", "penamaan berkas konsisten dengan stack")

    def _check_o_overlap(self) -> None:
        cid, name = "O", "Tumpang tindih berkas antar unit"
        owners: Dict[str, List[str]] = {}
        for b in self.briefs:
            if b["status"] == "BLOCKED":
                continue  # suntingannya sudah di-rollback; remedinya pemilik baru berkas itu
            for f in self._files(b):
                owners.setdefault(f, []).append(b["nn"])
        deps = {
            b["nn"]: set(str(d).strip() for d in b["fm"].get("depends_on", []) or [])
            for b in self.briefs
        }

        def connected(a: str, c: str) -> bool:
            seen: Set[str] = set()

            def reach(src: str, dst: str) -> bool:
                if src == dst:
                    return True
                if src in seen:
                    return False
                seen.add(src)
                return any(reach(d, dst) for d in deps.get(src, set()))

            return reach(a, c) or reach(c, a)

        problems: List[str] = []
        for f, nns in owners.items():
            if len(nns) < 2:
                continue
            for i in range(len(nns)):
                for j in range(i + 1, len(nns)):
                    if not connected(nns[i], nns[j]):
                        problems.append(
                            f"`{f}` disentuh unit {nns[i]} dan {nns[j]} yang tidak "
                            "terhubung `depends_on` — urutan suntingannya tidak tertentu"
                        )
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} tumpang tindih tak berurut",
                      "Hubungkan kedua unit lewat `depends_on`, atau pindahkan berkas "
                      "itu ke satu unit saja.", problems)
        else:
            self._add(cid, name, "PASS", "tumpang tindih berkas selalu berurut")

    def _check_e_contract(self) -> None:
        cid, name = "E", "Cakupan terhadap CONTRACT.md"
        if not self.contract_mode:
            self._add(cid, name, "SKIP", "mode non-KONTRAK (`--contract` tidak dipakai)")
            return
        contract = self.taskdir / "CONTRACT.md"
        if not contract.is_file():
            self._add(cid, name, "FAIL", "`CONTRACT.md` tidak ada di taskdir",
                      "Jalankan `frontend:contract` lebih dulu, atau lepas `--contract` "
                      "untuk lane MINOR.")
            return
        text = contract.read_text(encoding="utf-8")
        section = read_section(text, "## 1. Files Touched")
        declared: Set[str] = set()
        for line in section.splitlines():
            for m in re.finditer(r"`([^`]+\.[a-z]+)`", line):
                declared.add(m.group(1).strip())
            m = re.match(r"^\s*[-*]\s+([^\s`|]+\.[a-z]+)\s*$", line)
            if m:
                declared.add(m.group(1).strip())
        if not declared:
            self._add(cid, name, "FAIL",
                      "`# Execution ## 1. Files Touched` kosong atau tidak terbaca",
                      "Tulis daftar berkas kontrak sebagai butir ber-backtick di seksi itu.")
            return
        union: Set[str] = set()
        for b in self.carriers():
            union.update(self._files(b))
        stray = sorted(f for f in union if f not in declared and not TEST_FILE.search(f))
        unclaimed = sorted(declared - union)
        problems: List[str] = [f"`{f}` di `Files Touched` kontrak di luar root repo (path absolut atau `..`)"
                               for f in sorted(declared) if not inside_root(self.root, f)]
        if stray:
            problems.append(
                "berkas di `files_touched` tetapi di luar Files Touched kontrak: "
                + ", ".join(stray)
            )
        if unclaimed:
            problems.append(
                "berkas dijanjikan kontrak tetapi tidak diklaim brief `READY`/`DONE` mana pun "
                "(brief `BLOCKED` bukan pemikul): " + ", ".join(unclaimed)
            )
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} ketidakcocokan cakupan",
                      "Lengkapi `CONTRACT.md § Execution ## 1. Files Touched` lewat "
                      "`frontend:contract`, lalu tambahkan unit penampung dengan "
                      "`frontend:plan` mode APPEND.", problems)
        else:
            self._add(cid, name, "PASS",
                      f"{len(declared)} berkas kontrak tertutup union brief")

    def _drift_rows(self) -> List[Dict[str, str]]:
        """Baca baris Drift berstruktur profil beserta resep `deteksi`-nya."""
        section = self._profile_file("drift.md")
        if section is None:
            return []
        rows: List[Dict[str, str]] = []
        for line in section.splitlines():
            m = DRIFT_ROW.match(line)
            if m:
                g = m.groupdict()
                rows.append({
                    "warisan": (g["warisan"] or g["warisan2"] or "").strip(),
                    "modern": (g["modern"] or g["modern2"] or "").strip(),
                    "pola": (g["pola"] or g["pola2"] or "").strip(),
                    "glob": (g["glob"] or g["glob2"] or "").strip(),
                })
        return rows

    def _check_c_acceptance(self) -> None:
        cid, name = "C", "Cakupan Acceptance Criteria"
        if not self.contract_mode:
            self._add(cid, name, "SKIP", "mode non-KONTRAK (`--contract` tidak dipakai)")
            return
        contract = self.taskdir / "CONTRACT.md"
        if not contract.is_file():
            self._add(cid, name, "FAIL", "`CONTRACT.md` tidak ada di taskdir",
                      "Jalankan `frontend:contract` lebih dulu.")
            return
        rows, parse_problems = ac_rows(contract.read_text(encoding="utf-8"))
        declared: List[str] = [ac for ac, _ in rows]
        auto: Set[str] = {ac for ac, cells in rows if len(cells) > 1 and "test otomatis" in cells[1].lower()}
        if not declared:
            self._add(cid, name, "FAIL",
                      "`# Execution ## 5. Acceptance Criteria` kosong atau tidak terbaca",
                      "Tulis tabel `AC-{n} | Skenario | Cara verifikasi | Sumber` di seksi itu.")
            return
        expected = [f"AC-{i}" for i in range(1, len(declared) + 1)]
        problems: List[str] = list(parse_problems)
        if declared != expected:
            problems.append(
                f"penomoran AC {declared} bukan seri berurutan dari `AC-1` "
                f"(diharapkan {expected})"
            )
        claims: Dict[str, List[str]] = {}
        for b in self.carriers():
            covers = b["fm"].get("covers", [])
            covers = [str(c).strip() for c in covers] if isinstance(covers, list) else []
            for c in covers:
                claims.setdefault(c, []).append(b["nn"])
        for ghost in sorted(set(claims) - set(declared)):
            problems.append(
                f"brief unit {claims[ghost]} mengklaim `{ghost}` yang tidak ada di "
                "`CONTRACT.md`"
            )
        for ac in declared:
            if ac not in claims:
                problems.append(
                    f"`{ac}` tidak diklaim `covers:` brief `READY`/`DONE` mana pun — kriteria itu "
                    "tidak akan pernah dikerjakan (brief `BLOCKED` bukan pemikul)"
                )
                continue
            if ac in auto:
                landed = False
                for nn in claims[ac]:
                    brief = next(b for b in self.briefs if b["nn"] == nn)
                    tests = [f for f in self._files(brief) if TEST_FILE.search(f)
                             and f not in self._deleted(brief)]
                    if not tests:
                        continue
                    if brief["status"] == "READY":
                        # Unit belum dieksekusi (47 V1): test `CREATE` belum ada, dan test `MODIFY` sudah ada di
                        # disk tetapi belum memuat nomor AC — implementor yang menuliskannya. Nomor itu ditagih
                        # begitu brief `DONE` (validator ini dijalankan lagi oleh prasyarat `architect`).
                        landed = True
                        break
                    for t in tests:
                        path = self.root / t
                        if path.is_file() and re.search(
                            rf"\b{re.escape(ac)}\b", path.read_text(encoding="utf-8", errors="ignore")
                        ):
                            landed = True
                            break
                        if not path.is_file():
                            landed = True  # berkas test tidak lagi di disk; ditagih verifikasi penutup
                            break
                    if landed:
                        break
                if not landed:
                    problems.append(
                        f"`{ac}` bertanda `test otomatis` tetapi brief pengklaimnya "
                        f"{claims[ac]} tidak punya berkas test yang menyebut nomor itu"
                    )
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} cacat keterlacakan",
                      "Samakan `covers:` brief dengan tabel Acceptance Criteria kontrak; "
                      "AC tanpa pengklaim ditambahkan lewat `plan` mode APPEND, dan "
                      "rujukan hantu dihapus.", problems)
        else:
            self._add(cid, name, "PASS",
                      f"{len(declared)} AC seluruhnya diklaim brief")

    def _check_p_drift(self) -> None:
        cid, name = "P", "Pola Acuan vs Drift profil"
        targets = self.active()
        if not targets:
            self._add(cid, name, "SKIP", "seluruh brief terkunci")
            return
        rows = self._drift_rows()
        if not rows:
            self._add(cid, name, "SKIP",
                      "profil tidak memuat baris Drift ber-resep `deteksi`")
            return
        problems: List[str] = []
        for b in targets:
            haystack = "\n".join(
                read_section(b["body"], h) for h in REQUIRED_SECTIONS[2:4]
            )
            for row in rows:
                try:
                    pattern = re.compile(row["pola"])
                except re.error:
                    pattern = re.compile(re.escape(row["pola"]))
                for line in haystack.splitlines():
                    if pattern.search(line):
                        problems.append(
                            f"{b['name']}: seksi 3/4 memuat pola warisan "
                            f"`{row['warisan']}` \u2192 ganti dengan `{row['modern']}` "
                            f"(baris: {line.strip()[:70]})"
                        )
                        break
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} rujukan pola warisan",
                      "Ganti Pola Acuan di seksi 3 dan langkah di seksi 4 dengan pola "
                      "pengganti pada baris Drift yang sama; brief yang menunjuk preseden "
                      "menyesatkan membuat implementor menirunya dengan sah.", problems)
        else:
            self._add(cid, name, "PASS",
                      f"nol rujukan ke {len(rows)} pola warisan yang tercatat profil")

    def _check_g_fulfills(self) -> None:
        """Tiap `SC-{n}` akar dipikul minimal satu brief lewat `fulfills`; nol rujukan hantu.

        Dinilai atas **seluruh** brief, termasuk yang terkunci: janji akar yang
        sudah dipikul brief `DONE` tetap terpikul. Tanpa check ini rantai dapat
        tuntas — seluruh brief `DONE`, review hijau — tanpa satu pun unit yang
        pernah ditugasi memenuhi sebuah butir Success Criteria.
        """
        cid, name = "G", "Fulfills vs Success Criteria"
        task = self.taskdir / "TASK.md"
        sc = list(success_criteria(task))
        if not sc:
            self._add(cid, name, "FAIL", "`TASK.md` tanpa butir `SC-{n}` terbaca",
                      "Kunci akar lewat `frontend:task`; brief tanpa akar tidak punya ukuran selesai.")
            return
        claims: Dict[str, List[str]] = {}
        problems: List[str] = []
        for b in self.carriers():
            value = b["fm"].get("fulfills", [])
            value = [str(v).strip() for v in value] if isinstance(value, list) else []
            if not value and not b["locked"]:
                problems.append(f"{b['name']}: `fulfills` kosong — unit yang tidak memikul satu pun "
                                "`SC-{n}` adalah perluasan lingkup")
            for v in value:
                claims.setdefault(v, []).append(b["nn"])
        all_ids = set(sc_ids(task.read_text(encoding="utf-8"))) if task.is_file() else set()
        locked = {b["nn"] for b in self.briefs if b["locked"]}
        for ghost in sorted(set(claims) - set(sc)):
            owners = claims[ghost]
            if ghost in all_ids and all(nn in locked for nn in owners):
                continue  # SC digugurkan amandemen sesudah brief terkunci memikulnya — sah
            problems.append(f"brief unit {owners} mengklaim `{ghost}` yang tidak ada (atau sudah gugur) di `TASK.md`")
        for s_id in sc:
            if s_id not in claims:
                problems.append(f"`{s_id}` tidak dipikul brief `READY`/`DONE` mana pun — janji akar tidak akan "
                                "dikerjakan (brief `BLOCKED` bukan pemikul; remedinya yang memikul)")
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} cacat keterpikulan",
                      "Isi `fulfills:` tiap brief dengan `SC-{n}` yang dipikulnya; SC tanpa pemikul "
                      "ditambahkan unitnya, rujukan hantu dihapus.", problems)
        else:
            self._add(cid, name, "PASS", f"{len(sc)} SC seluruhnya dipikul brief")

    def _history(self) -> List[Dict[str, Any]]:
        """Kejadian `## Riwayat Rantai` `TASK.md` (Langkah 24); Riwayat rusak dibaca sebagai nol kejadian."""
        if self._events is None:
            self._events = task_history(self.root, self.taskdir_rel)[0]
        return self._events

    def _first_blocked(self, brief: Dict[str, Any]) -> int:
        """Nomor kejadian `reopen` tertua yang mencatat brief ini `BLOCKED` (field `berkas`), atau 0.

        Dibaca dari Riwayat, bukan dari subjek `unit <NN> BLOCKED` yang dapat diketik (12 J27, 24 K5). Brief
        `BLOCKED` belum tercatat selama hop BRIEF belum dibuka ulang sesudahnya.
        """
        for e in self._history():
            recorded = parse_berkas(e["fields"].get("berkas", "")) if e["kind"] == "reopen" else {}
            if recorded.get(brief["name"], ("", ""))[0] == "BLOCKED":
                return e["n"]
        return 0

    def _born_after(self, brief: Dict[str, Any], n: int) -> bool:
        """Brief lahir sesudah kejadian ke-`n`: namanya tidak tercatat di field `berkas` kejadian itu."""
        event = next((e for e in self._history() if e["n"] == n), None)
        return event is None or brief["name"] not in parse_berkas(event["fields"].get("berkas", ""))

    def _contract_reentries(self, since: int) -> int:
        """Re-entry kontrak sejak kejadian ke-`since`: reopen yang membuka CONTRACT, atau eskalasi dari HOTFIX_MINOR
        yang menambah hop CONTRACT (rute resmi remedi ketiga lane MINOR). Tanpa `since` → nol."""
        if not since:
            return 0
        return sum(1 for e in self._history() if e["n"] >= since and (
            (e["kind"] == "reopen" and "CONTRACT" in e["rows"])
            or (e["kind"] == "eskalasi" and e["fields"].get("lane", "").startswith("HOTFIX_MINOR →"))))

    def _check_m_remedies(self) -> None:
        """`remedies: "NN"` menunjuk brief `BLOCKED` bernomor lebih kecil; plafon 2 remedi per unit asal.

        Remedi atas remedi dihitung ke unit asal paling hulu: unit yang gagal
        tiga kali membuktikan cacatnya ada di kontrak, bukan di brief, dan brief
        keempat hanya menambah satu unit `BLOCKED` lagi. Plafon bertambah satu per
        re-entry kontrak: `reopen … CONTRACT`, atau eskalasi dari `HOTFIX_MINOR`
        (satu-satunya eskalasi yang menambah hop CONTRACT) — hanya yang terjadi sejak
        kejadian `reopen` pertama yang mencatat unit asal itu `BLOCKED` (12 J27, Riwayat 24 K5):
        reopen dini tidak menambah plafon.

        Brief `READY` yang lahir sesudah sebuah brief `BLOCKED` dan menyentuh berkasnya, selagi
        brief itu belum ter-remedi, wajib mendeklarasikan `remedies` — remedi yang tak dideklarasikan
        tidak terhitung plafon. Brief batch asli (lahir sebelum `BLOCKED`) tidak ditagih.
        """
        cid, name = "M", "Remedi & plafon per unit asal"
        by_nn = {b["nn"]: b for b in self.briefs}
        problems: List[str] = []
        origin_of: Dict[str, str] = {}
        for b in self.briefs:
            target = str(b["fm"].get("remedies", "") or "").strip()
            if not target:
                continue
            src = by_nn.get(target)
            if src is None:
                problems.append(f"{b['name']}: `remedies: {target}` menunjuk unit yang tidak ada")
                continue
            if target >= b["nn"]:
                problems.append(f"{b['name']}: `remedies: {target}` tidak lebih kecil dari `{b['nn']}`")
                continue
            if src["status"] != "BLOCKED":
                problems.append(f"{b['name']}: `remedies: {target}` menunjuk brief berstatus `{src['status']}`, "
                                "bukan `BLOCKED`")
                continue
            origin_of[b["nn"]] = origin_of.get(target, target)
        remedied = {str(b["fm"].get("remedies", "") or "").strip() for b in self.briefs}
        blocked_at = {b["nn"]: self._first_blocked(b) for b in self.briefs if b["status"] == "BLOCKED"}
        for b in self.briefs:
            if b["status"] != "READY" or str(b["fm"].get("remedies", "") or "").strip():
                continue
            for x in self.briefs:
                shared = sorted(set(self._files(b)) & set(self._files(x)))
                if x["status"] != "BLOCKED" or x["nn"] >= b["nn"] or x["nn"] in remedied or not shared:
                    continue
                if blocked_at[x["nn"]] and self._born_after(b, blocked_at[x["nn"]]):
                    problems.append(f"{b['name']}: menyentuh berkas brief `BLOCKED` {x['nn']} yang belum ter-remedi "
                                    f"({', '.join(shared)}) tanpa `remedies: \"{x['nn']}\"` — remedi tak "
                                    "dideklarasikan lolos dari plafon")
        counts: Dict[str, int] = {}
        for origin in origin_of.values():
            counts[origin] = counts.get(origin, 0) + 1
        for origin, n in sorted(counts.items()):
            members = [origin] + [nn for nn, o in origin_of.items() if o == origin]
            reentries = max([self._contract_reentries(blocked_at.get(m, 0)) for m in members] or [0])
            # Remedi ketiga dan seterusnya sah hanya sesudah kontrak dibuka ulang (satu per re-entry).
            if n > 2 + reentries:
                problems.append(f"unit asal `{origin}` punya {n} brief remedi — plafon {2 + reentries} "
                                f"(2 + {reentries} re-entry kontrak sesudah unit itu BLOCKED); eskalasi ke "
                                "Gate Contract (`chain.py reopen --row CONTRACT`) alih-alih remedi berikutnya")
        if problems:
            self._add(cid, name, "FAIL", f"{len(problems)} cacat remedi",
                      "Deklarasikan `remedies` pada brief yang mengambil alih unit `BLOCKED`; remedi ketiga atas "
                      "unit yang sama dilarang tanpa re-entry kontrak sesudah unit itu BLOCKED.", problems)
        elif counts:
            self._add(cid, name, "PASS", f"{sum(counts.values())} remedi atas {len(counts)} unit asal")
        else:
            self._add(cid, name, "SKIP", "tidak ada brief remedi")

    # ---------------------------------------------------------------- output

    def format_text(self) -> str:
        if self.fatal:
            return f"BRIEF VALIDATION: [FAIL] {self.fatal}"
        failed = [r for r in self.results if r["status"] == "FAIL"]
        passed = [r for r in self.results if r["status"] == "PASS"]
        warned = [r for r in self.results if r["status"] == "WARN"]
        skipped = [r for r in self.results if r["status"] == "SKIP"]
        label = "FAIL" if failed else ("PASS (WARN)" if warned else "PASS")
        mode = f"brief {self.brief_filter}" if self.brief_filter else "batch"
        locked = len([b for b in self.briefs if b["locked"]])
        lines = [
            f"BRIEF VALIDATION: {mode} [{label}] "
            f"({len(passed)} pass / {len(failed)} fail / {len(warned)} warn / "
            f"{len(skipped)} skip)",
            f"Taskdir: {self.taskdir_rel} — {len(self.briefs)} brief "
            f"({locked} terkunci, {len(self.briefs) - locked} aktif)",
        ]
        for r in self.results:
            lines.append(f"[{r['id']}] {r['name']:<34} : {r['status']} ({r['summary']})")
            for d in r["details"][:12]:
                lines.append(f"      - {d}")
            if len(r["details"]) > 12:
                lines.append(f"      - ... {len(r['details']) - 12} lagi")
            if r["status"] in ("FAIL", "WARN") and r["action"]:
                lines.append(f"    * Tindakan: {r['action']}")
        return "\n".join(lines)

    def to_json(self) -> str:
        failed = [r for r in self.results if r["status"] == "FAIL"]
        return json.dumps({
            "status": "FAIL" if (failed or self.fatal) else "PASS",
            "fatal": self.fatal,
            "taskdir": self.taskdir_rel,
            "mode": f"brief {self.brief_filter}" if self.brief_filter else "batch",
            "brief_count": len(self.briefs),
            "locked_count": len([b for b in self.briefs if b["locked"]]),
            "checks": self.results,
        }, indent=2)


def rules() -> List[Tuple[str, str]]:
    """Aturan yang paling sering dicari penulis brief dan profil, disusun dari konstanta di atas (47 V13)."""
    dirs = ", ".join(f"`{d}`" for d in TEST_REQUIRED_DIRS)
    return [
        ("S", "frontmatter wajib: " + ", ".join(f"`{f}`" for f in REQUIRED_FM_FIELDS)
              + f"; opsional `{MECHANICAL_FIELD}: true|false`"),
        ("S", "`status` sah: " + ", ".join(f"`{s}`" for s in sorted(VALID_STATUS))
              + "; field list (`[...]` atau butir `- `): " + ", ".join(f"`{f}`" for f in LIST_FIELDS)),
        ("S", "seksi wajib, urut, judul persis: " + " · ".join(f"`{h}`" for h in REQUIRED_SECTIONS)),
        ("L", f"kuota {MAX_FILES} berkas non-test per brief (`--max-files`); brief `{MECHANICAL_FIELD}: true`: "
              f"{MECHANICAL_MAX_FILES}; berkas test dan berkas `DELETE` tidak dihitung"),
        ("S", f"brief `{MECHANICAL_FIELD}: true` wajib memuat di seksi 4 satu baris `{MECHANICAL_FORMAT}`: satu "
              "substitusi yang sama di semua berkasnya, tanpa perubahan perilaku"),
        ("T", f"berkas non-test di {dirs} wajib punya test pendamping `<nama>.test.*`/`<nama>.spec.*` di "
              "`files_touched` brief yang sama; `x.svelte.ts` berpasangan dengan `x.test.ts` atau `x.svelte.test.ts`; "
              f"brief `{MECHANICAL_FIELD}: true`: hanya berkas `CREATE` yang ditagih"),
        ("R", "tabel aksi seksi 3 `| Aksi | Berkas | Anchor |`: aksi " + ", ".join(f"`{a}`" for a in FILE_ACTIONS)
              + "; `CREATE` belum ada di disk, `MODIFY`/`DELETE` sudah ada; `MODIFY` wajib ber-anchor ekspor top-level"),
        ("F", "seksi 4 dilarang menyuruh menjalankan typecheck/lint/test/build; Done Criteria yang menyebut perintah "
              f"terminal wajib diawali `{CLOSING_MARK}`"),
        ("V", "`verification` = salinan persis perintah `commands.md` profil atau `## Commands` adapter; operator "
              "shell (`;` `&` `|` `$` `<` `>`) hanya sah di salinan persis itu"),
        ("C", "`--contract`: tiap AC ber-cara-verifikasi `test otomatis` dipikul brief `READY`/`DONE` yang "
              "`files_touched`-nya memuat berkas test; nomor `AC-<n>` ditagih di isi test sesudah brief `DONE`"),
        ("P", f"baris `drift.md` profil: `{DRIFT_FORMAT}` (dua span `` `<pola>` @ `<glob>` `` juga sah); Pola Acuan "
              "brief yang jatuh di glob sebuah baris drift wajib menyebut bentuk modern-nya"),
        ("G", "tiap `SC-{n}` aktif `TASK.md` dipikul `fulfills` minimal satu brief `READY`/`DONE`"),
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Frontend Brief Validator")
    parser.add_argument("--rules", action="store_true",
                        help="cetak tabel aturan dari konstanta skrip lalu keluar (tanpa --taskdir)")
    parser.add_argument("--taskdir", default=None,
                        help="path taskdir relatif root repo, "
                             "misal frontenddev/docs/2509051200-order-export")
    parser.add_argument("--brief", default=None,
                        help="batasi predikat rencana ke satu unit (NN)")
    parser.add_argument("--contract", action="store_true",
                        help="aktifkan Check E & C terhadap CONTRACT.md (lane non-MINOR)")
    parser.add_argument("--max-files", type=int, default=MAX_FILES,
                        help="kuota berkas non-test per unit (default 5)")
    parser.add_argument("--profile-dir", default=None, dest="profile_dir",
                        help="direktori profil, default .claude/profile/frontenddev (lokasi lama .claude/profile hanya dibaca untuk MIGRATE)")
    parser.add_argument("--root", default=None, help="root repo target")
    parser.add_argument("--json", action="store_true", help="keluaran JSON")
    args = parser.parse_args()
    if args.rules:
        emit_rules("validate_briefs.py", rules(), args.json)
        sys.exit(0)
    if not args.taskdir:
        parser.error("--taskdir wajib (kecuali bersama --rules)")

    validator = BriefValidator(
        taskdir=args.taskdir,
        root=Path(args.root) if args.root else None,
        brief_filter=args.brief,
        contract_mode=args.contract,
        max_files_per_unit=args.max_files,
        profile_dir=args.profile_dir,
    )
    ok = validator.run_all()
    print(validator.to_json() if args.json else validator.format_text())
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    sys.exit(cli(main))
