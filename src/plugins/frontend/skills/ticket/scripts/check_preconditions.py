#!/usr/bin/env python3
"""Ticket Precondition Validator (Langkah 43).

Prasyarat `frontend:ticket` sebelum Fase 1: repo git, profil frontend sah (penelusuran dipandu profil), templat kartu
ada di plugin, `frontenddev/tickets/` dapat ditulis, dan tidak ada tiket yang ter-track (tiket tidak pernah di-commit,
43 T2). Tidak menuntut tree bersih, branch kerja, atau taskdir: membuat tiket tidak mengubah kode.

Zero external dependencies (Python Standard Library only). Satu impor intra-plugin:
`skills/_common/precondition_lib.py`, di-bootstrap relatif terhadap berkas ini.
"""

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_common"))
from precondition_lib import (  # noqa: E402
    FE_TICKETS_DIR,
    check_plugin_files,
    check_profile,
    cli,
    find_repo_root,
    format_report,
    git,
    is_git_repo,
    probe_writable,
    profile_dir_for,
    report_json,
)

PROFILE_REQUIRED = ("index.json", "surface-map.md", "structure.md")
PLUGIN_FILES = ("templates/ticket-template.md", "scripts/ticket.py")


class PreconditionChecker:
    def __init__(self, root: Optional[Path] = None):
        self.root = (root or find_repo_root()).resolve()
        self.skill_dir = Path(__file__).resolve().parents[1]
        self.results: List[Dict[str, Any]] = []

    def _add(self, cid: int, name: str, status: str, summary: str, action: str = "") -> None:
        self.results.append({"id": cid, "name": name, "status": status, "summary": summary, "action": action})

    def run_all(self) -> bool:
        if is_git_repo(self.root):
            self._add(1, "Repo git", "PASS", "repo git terdeteksi")
        else:
            self._add(1, "Repo git", "FAIL", f"{self.root} bukan repo git",
                      "Jalankan `frontend:ticket` dari dalam repo frontend (bukan root multi-repo).")
        check_profile(self._add, 2, profile_dir_for(self.root), PROFILE_REQUIRED)
        check_plugin_files(self._add, 3, self.skill_dir, PLUGIN_FILES)
        writable, where = probe_writable(self.root / FE_TICKETS_DIR)
        if writable:
            self._add(4, "Folder tiket", "PASS", f"`{FE_TICKETS_DIR}/` dapat ditulis")
        else:
            self._add(4, "Folder tiket", "FAIL", where, f"Pulihkan izin tulis `{FE_TICKETS_DIR}/` atau induknya.")
        tracked = git(self.root, "ls-files", "--", FE_TICKETS_DIR).splitlines()
        if tracked:
            self._add(5, "Tiket tidak ter-track", "FAIL",
                      f"{len(tracked)} berkas di bawah `{FE_TICKETS_DIR}/` ter-track",
                      f"Tiket tidak pernah di-commit (Langkah 43): tanyakan user apakah `git rm -r --cached "
                      f"{FE_TICKETS_DIR}` boleh dijalankan; jangan dijalankan tanpa izin.")
        else:
            self._add(5, "Tiket tidak ter-track", "PASS", "tidak ada tiket ter-track")
        return not any(r["status"] == "FAIL" for r in self.results)


def main() -> int:
    ap = argparse.ArgumentParser(description="Prasyarat frontend:ticket")
    ap.add_argument("--root", default=None, help="root repo; default root git dari cwd")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    checker = PreconditionChecker(Path(args.root) if args.root else None)
    passed = checker.run_all()
    print(report_json(checker.results) if args.json else format_report("ticket", checker.results))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(cli(main))
