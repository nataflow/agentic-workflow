#!/usr/bin/env python3
"""Arsip taskdir — memindahkan taskdir pilihan user ke `frontenddev/docs/.arsip/` (47 V5).

Taskdir lama yang tidak akan dilanjutkan menumpuk di pemindaian `taskdir_state.py`: `RUSAK` warisan era git,
`DITUTUP`, dan rantai `TUNTAS`. Skrip ini memindahkannya atas keputusan user; `taskdir_state.py` tidak memindai
direktori berawalan titik, jadi yang diarsipkan tidak tampil lagi. Isi taskdir tidak diubah satu byte pun, dan
memindahkannya kembali ke `frontenddev/docs/` memulihkannya apa adanya.

Yang boleh diarsipkan: `TUNTAS`, `DITUTUP`, `RUSAK`, dan `AKAR` (akar yang tak pernah dikunci). Taskdir yang masih
berjalan ditolak — tutup dulu lewat `chain.py abandon` (atau `chain.py seal` bila sebenarnya selesai), supaya cermin
nataflow-nya tidak tertinggal berstatus berjalan. Sinkron nataflow dijalankan **sebelum** arsip: sesudah dipindah,
taskdir tidak lagi berada di path yang dibaca `sync_payload.py`.

- `--taskdir <nama atau path> [...]` — satu atau beberapa taskdir; semuanya dinilai dulu, baru dipindah (semua atau
  tidak sama sekali).
- `--answer "<jawaban user>"` — jawaban `AskUserQuestion` apa adanya; dicatat di `.arsip/arsip.log`.

Exit 0 = PASS, 1 = FAIL. Zero external dependencies (Python Standard Library only).
"""

import argparse
import datetime
import json
import shutil
import sys
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_common"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from precondition_lib import find_repo_root, git_ok, is_git_repo  # noqa: E402
from precondition_lib import cli  # noqa: E402
import taskdir_state  # noqa: E402

DOCS = taskdir_state.DOCS
ARCHIVE = ".arsip"
LOG = "arsip.log"
ARCHIVABLE = ("TUNTAS", "DITUTUP", "RUSAK", "AKAR")


def plan(root: Path, names: List[str]) -> List[Dict[str, str]]:
    """Satu baris per taskdir yang diminta: `state`, tujuan, dan `problem` (kosong bila boleh dipindah)."""
    rows, seen = [], set()
    for raw in names:
        name = raw.strip().rstrip("/")
        name = name[len(DOCS) + 1:] if name.startswith(DOCS + "/") else name
        row = {"taskdir": f"{DOCS}/{name}", "state": "", "dest": f"{DOCS}/{ARCHIVE}/{name}", "problem": ""}
        rows.append(row)
        src, dest = root / DOCS / name, root / DOCS / ARCHIVE / name
        if not name or "/" in name or name.startswith(".") or name in (".", ".."):
            row["problem"] = f"`{raw}` bukan nama satu taskdir langsung di bawah `{DOCS}/`"
        elif name in seen:
            row["problem"] = "disebut dua kali"
        elif src.is_symlink() or not src.is_dir():
            row["problem"] = "direktori tidak ada"
        elif dest.exists():
            row["problem"] = f"`{row['dest']}` sudah ada — arsip tidak pernah menimpa"
        else:
            row["state"] = taskdir_state.classify(root, row["taskdir"])["state"]
            if row["state"] not in ARCHIVABLE:
                row["problem"] = (f"masih berjalan (`{row['state']}`) — tutup dulu lewat `chain.py abandon --reason …` "
                                  "(atau `chain.py seal --answer …` bila sebenarnya selesai), sinkronkan, lalu arsipkan")
        seen.add(name)
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Arsip taskdir frontend ke frontenddev/docs/.arsip/")
    parser.add_argument("--taskdir", nargs="+", required=True, help="nama atau path taskdir; boleh lebih dari satu")
    parser.add_argument("--answer", required=True, help="jawaban user apa adanya dari AskUserQuestion")
    parser.add_argument("--root", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    root = (Path(args.root) if args.root else find_repo_root()).resolve()
    answer = " ".join(args.answer.split())
    error, rows = "", []
    if not answer:
        error = "`--answer` kosong — arsip hanya atas jawaban eksplisit user"
    elif not is_git_repo(root):
        error = f"`{root}` bukan repo git — keadaan taskdir tidak dapat dinilai"
    elif not git_ok(root, "check-ignore", "-q", f"{DOCS}/{ARCHIVE}/x")[0]:
        error = (f"`{DOCS}/{ARCHIVE}/` tidak diabaikan git — penanda `{DOCS}/.gitignore` belum ada; jalankan "
                 "`docs_git.py ensure --plugin frontend` lebih dulu")
    else:
        rows = plan(root, args.taskdir)
        bad = [f"{r['taskdir']}: {r['problem']}" for r in rows if r["problem"]]
        error = "; ".join(bad)
    if error:
        print(json.dumps({"status": "FAIL", "error": error, "taskdirs": rows}, ensure_ascii=False, indent=2)
              if args.json else f"ARSIP: [FAIL] {error}\nTidak ada yang dipindah.")
        return 1
    home = root / DOCS / ARCHIVE
    home.mkdir(parents=True, exist_ok=True)
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with (home / LOG).open("a", encoding="utf-8") as log:
        for r in rows:
            shutil.move(str(root / r["taskdir"]), str(root / r["dest"]))
            log.write(f"{now} · {Path(r['taskdir']).name} · {r['state']} · jawaban: {answer}\n")
    if args.json:
        print(json.dumps({"status": "PASS", "taskdirs": rows}, ensure_ascii=False, indent=2))
    else:
        print(f"ARSIP: [PASS] {len(rows)} taskdir dipindah ke {DOCS}/{ARCHIVE}/")
        print("\n".join(f"- {Path(r['taskdir']).name} ({r['state']})" for r in rows))
    return 0


if __name__ == "__main__":
    sys.exit(cli(main))
