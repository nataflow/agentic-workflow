#!/usr/bin/env python3
"""Arch Review Precondition Validator (Langkah 45).

`frontend:arch-review` menilai bentuk repo (batas modul, struktur, penamaan, tanggung jawab, kesederhanaan), bukan
baris kode sebuah diff — itu `frontend:review`. Read-only atas `src/`; `--write` menerbitkan laporan ke
`frontenddev/reviews/` (ter-commit) sehingga dapat menjadi `finding_source`, dan hanya itu yang menuntut tree bersih.

Zero external dependencies (Python Standard Library only). Satu impor intra-plugin:
`skills/_common/precondition_lib.py`, di-bootstrap relatif terhadap berkas ini.
"""

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_common"))
from precondition_lib import (  # noqa: E402
    check_adapter,
    check_plugin_files,
    check_profile,
    check_worktree,
    cli,
    find_repo_root,
    format_report,
    is_git_repo,
    probe_writable,
    profile_dir_for,
    report_json,
)

SCALES = ("small", "medium", "large")
PROFILE_REQUIRED = ("index.json", "structure.md", "invariants.md", "layer-adoption.md", "drift.md")
PLUGIN_FILES = ("references/structure-dimensions.md", "templates/arch-template.md", "scripts/measure_structure.py",
                "../contract/references/layer-patterns.md", "../review/scripts/validate_audit.py")


class PreconditionChecker:
    def __init__(self, path: str = "", scale: str = "", write: bool = False, root: Optional[Path] = None,
                 profile_dir: Optional[str] = None):
        self.root = (root or find_repo_root()).resolve()
        self.path = path.strip()
        self.scale = scale.strip().lower()
        self.write = write
        self.profile_dir = profile_dir_for(self.root, profile_dir)
        self.skill_dir = Path(__file__).resolve().parents[1]
        self.results: List[Dict[str, Any]] = []
        self.stack = ""

    def _add(self, cid: int, name: str, status: str, summary: str, action: str = "") -> None:
        self.results.append({"id": cid, "name": name, "status": status, "summary": summary, "action": action})

    def run_all(self) -> bool:
        self._check_1_scope()
        self.stack = check_profile(self._add, 2, self.profile_dir, PROFILE_REQUIRED)
        check_adapter(self._add, 3, self.stack)
        check_plugin_files(self._add, 4, self.skill_dir, PLUGIN_FILES)
        ok = self.scale in ("",) + SCALES
        self._add(5, "Skala sah", "PASS" if ok else "FAIL",
                  f"`{self.scale}`" if self.scale else "diusulkan skrip, dikonfirmasi user",
                  "" if ok else f"Pakai salah satu dari {SCALES}, atau kosongkan.")
        if self.write:
            ok, detail = probe_writable(self.root / "frontenddev" / "reviews")
            self._add(6, "frontenddev/reviews dapat ditulis", "PASS" if ok else "FAIL", detail,
                      "" if ok else "Periksa izin tulis direktori kerja.")
            check_worktree(self._add, 7, self.root)
        return not any(r["status"] == "FAIL" for r in self.results)

    def _check_1_scope(self) -> None:
        name = "Source root yang diukur"
        if not is_git_repo(self.root):
            self._add(1, name, "FAIL", f"`{self.root}` bukan repo git", "Jalankan dari dalam repo frontend.")
            return
        if not self.path:
            self._add(1, name, "PASS", "`source_root` profil")
            return
        full = (self.root / self.path).resolve()
        if full != self.root and self.root not in full.parents:
            self._add(1, name, "FAIL", f"path `{self.path}` berada di luar repo `{self.root}`",
                      "Sebut source root di dalam repo ini, mis. `apps/web/src`.")
        elif not full.is_dir():
            self._add(1, name, "FAIL", f"path `{self.path}` bukan direktori yang ada",
                      "Struktur dinilai per source root; satu berkas atau diff dinilai `frontend:review`.")
        else:
            self._add(1, name, "PASS", f"`{full.relative_to(self.root).as_posix()}`")

    def format_text(self) -> str:
        return format_report("arch-review", self.results,
                             {"skala": self.scale or "-", "tulis": "ya" if self.write else "tidak"})

    def to_json(self) -> str:
        return report_json(self.results, root=str(self.root), path=self.path, scale=self.scale, write=self.write,
                           stack=self.stack)


def main() -> None:
    parser = argparse.ArgumentParser(description="Arch Review Preconditions Checker")
    parser.add_argument("--path", default="", help="source root yang diukur (default: `source_root` profil)")
    parser.add_argument("--scale", default="", help="small | medium | large")
    parser.add_argument("--write", action="store_true", help="terbitkan ke frontenddev/reviews/")
    parser.add_argument("--profile-dir", default=None, dest="profile_dir")
    parser.add_argument("--root", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    checker = PreconditionChecker(args.path, args.scale, args.write, Path(args.root) if args.root else None,
                                  args.profile_dir)
    ok = checker.run_all()
    print(checker.to_json() if args.json else checker.format_text())
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    sys.exit(cli(main))
