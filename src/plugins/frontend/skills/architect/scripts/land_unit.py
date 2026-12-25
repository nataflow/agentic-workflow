#!/usr/bin/env python3
"""Pendaratan satu unit — urutan mekanis `architect` Phase 2 sesudah balikan implementor (47 V11).

Urutannya sama di setiap unit dan tidak memuat satu pun keputusan model, jadi dijalankan skrip, bukan diketik
ulang: scope → anchor → format → scope → status `DONE` → `git rm`/`git add` → commit unit → fase berikutnya.
Aturannya tetap milik `references/execution-protocol.md` bagian 3; skrip ini pelaksananya.

- `--check` — tanpa mengubah apa pun: vonis scope (`verify_scope.py --worktree`) dan, per berkas `MODIFY`, hunk
  `git diff -U0` disandingkan dengan `Anchor` brief. Dipakai sebelum memutuskan baris matriks bukti disk.
- tanpa `--check` — mendaratkan unit. Berhenti **sebelum** mengubah apa pun bila: brief bukan `READY`/`DONE`,
  unit sudah punya commit, index memuat perubahan di luar unit, scope `FAIL`, berkas `CREATE` belum ada, tree unit
  bersih, atau ada hunk di luar anchor (lihat `--anchor-ok`).

Vonis anchor per berkas `MODIFY`:
- `COCOK`   — tiap hunk menyebut salah satu simbol anchor, di header (`@@ … @@ <konteks>`) atau di baris yang berubah.
- `KOSONG`  — hunk tanpa konteks header (impor di kepala berkas, atau repo tanpa diff driver TypeScript/Svelte) dan
              baris berubahnya tidak menyebut anchor: `WARN`, isi hunk diperiksa main loop.
- `LAIN`    — header menyebut deklarasi lain: kandidat pelanggaran scope tingkat simbol. Pendaratan berhenti; sesudah
              main loop membuka hunk itu dan menilainya sah (funcname git menunjuk deklarasi *sebelumnya*, jadi simbol
              baru yang ditambahkan di bawah sebuah fungsi terbaca sebagai fungsi itu), ulangi dengan
              `--anchor-ok "<alasan>"`. Alasan itu dicetak supaya masuk `## Triase`.

Formatter (`format` di `commands.md` profil) dijalankan atas berkas `CREATE` dan `MODIFY` unit saja. Exit ≠ 0 →
unit didaratkan tanpa format. Berkas di luar unit yang ikut tersentuh formatter dipulihkan (`git restore`) lalu scope
diuji ulang. Commit gagal → status brief dikembalikan dan index unit dilepas.

Yang **tidak** dilakukan skrip: menulis `report-<NN>.md`, menandai `BLOCKED`, rollback, dan gerbang kompilasi —
semuanya tetap keputusan main loop menurut matriks.

Exit 0 = PASS, 1 = berhenti (lihat pesan), 2 = argumen salah. Zero external dependencies.
"""

import argparse
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_common"))
from precondition_lib import (  # noqa: E402
    TASKDIR_PATTERN,
    brief_actions,
    done_landed,
    files_by_action,
    find_repo_root,
    format_command,
    git,
    git_ok,
    inside_root,
    is_git_repo,
    normalize_taskdir,
    profile_dir_for,
    read_status,
    set_frontmatter_field,
    split_frontmatter,
    taskdir_slug,
    write_keep_newline,
)
from precondition_lib import cli  # noqa: E402

COMMON = Path(__file__).resolve().parents[2] / "_common"
PRECHECK = Path(__file__).resolve().parent / "check_preconditions.py"
COMMIT_TYPES = ("feat", "fix", "refactor", "perf", "style", "test", "chore")
HUNK = re.compile(r"^@@ [^@]* @@ ?(.*)$")
SYMBOL = re.compile(r"[A-Za-z_$][\w$]*")
# Kata yang muncul di sel Anchor tetapi bukan simbol: keterangan seperti "(ekspor default)".
ANCHOR_NOISE = {"ekspor", "default", "export", "dan", "baru", "top", "level", "blok", "seluruh", "berkas"}


class Stop(Exception):
    """Pendaratan berhenti; pesan menjadi vonis `FAIL`."""


def anchor_symbols(cell: str) -> List[str]:
    """Simbol dari sel Anchor: isi backtick bila ada, selain itu tiap identifier di luar kata keterangan."""
    ticks = re.findall(r"`([^`]+)`", cell)
    source = " ".join(ticks) if ticks else cell
    return [s for s in SYMBOL.findall(source) if s.lower() not in ANCHOR_NOISE]


def hunks(root: Path, path: str) -> List[Dict[str, Any]]:
    """Hunk `git diff -U0 HEAD -- <path>`: konteks header dan baris yang berubah."""
    out: List[Dict[str, Any]] = []
    for line in git(root, "diff", "-U0", "HEAD", "--", path).splitlines():
        m = HUNK.match(line)
        if m:
            out.append({"context": m.group(1).strip(), "lines": []})
        elif out and line[:1] in "+-" and not line.startswith(("+++", "---")):
            out[-1]["lines"].append(line[1:])
    return out


def anchor_report(root: Path, modify: List[str], actions: Dict[str, Tuple[str, str]]) -> List[Dict[str, Any]]:
    rows = []
    for path in modify:
        symbols = anchor_symbols(actions[path][1])
        row: Dict[str, Any] = {"file": path, "anchor": symbols, "hunks": 0, "empty": 0, "other": []}
        for h in hunks(root, path):
            row["hunks"] += 1
            words = set(SYMBOL.findall(h["context"])) | {w for l in h["lines"] for w in SYMBOL.findall(l)}
            if any(s in words for s in symbols):
                continue
            if h["context"]:
                row["other"].append(h["context"][:80])
            else:
                row["empty"] += 1
        row["verdict"] = "LAIN" if row["other"] else "KOSONG" if row["empty"] else "COCOK"
        rows.append(row)
    return rows


def scope(root: Path, brief_rel: str) -> Tuple[int, str]:
    proc = subprocess.run([sys.executable, str(COMMON / "verify_scope.py"), "--brief", brief_rel, "--worktree"],
                          cwd=str(root), capture_output=True, text=True)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def changed(root: Path) -> List[str]:
    """Path berubah di worktree maupun index, terhadap `HEAD` (termasuk berkas baru yang belum ter-track)."""
    out = git(root, "status", "--porcelain", "-uall", "-z")
    paths, parts, i = [], out.split("\0"), 0
    while i < len(parts):
        entry = parts[i]
        if len(entry) > 3:
            paths.append(entry[3:])
            if entry[0] in "RC" or entry[1] in "RC":   # rename/copy: path asal menyusul sebagai entri sendiri
                i += 1
        i += 1
    return paths


class Lander:
    def __init__(self, root: Path, taskdir: str, nn: str, profile_dir: str = ""):
        self.root = root
        self.taskdir_rel = normalize_taskdir(taskdir)
        self.nn = nn
        if not TASKDIR_PATTERN.match(self.taskdir_rel):
            raise Stop(f"taskdir `{self.taskdir_rel}` tidak berpola `frontenddev/docs/<YYMMDDhhmm>-<slug>`")
        found = sorted((root / self.taskdir_rel).glob(f"brief-{nn}-*.md"))
        if len(found) != 1:
            raise Stop(f"brief unit `{nn}` di `{self.taskdir_rel}`: {len(found)} berkas (wajib tepat satu)")
        self.brief = found[0]
        self.brief_rel = f"{self.taskdir_rel}/{self.brief.name}"
        self.text = self.brief.read_text(encoding="utf-8")
        try:
            fm, body = split_frontmatter(self.text, strict=True)
        except ValueError as exc:
            raise Stop(f"{self.brief.name}: frontmatter tak terurai — {exc}")
        self.status = str(fm.get("status", "")).strip()
        files = fm.get("files_touched", [])
        files = [f for f in files if isinstance(f, str)] if isinstance(files, list) else []
        self.actions = brief_actions(body)
        groups = files_by_action(files, self.actions)
        if groups.get("?"):
            raise Stop(f"{self.brief.name}: berkas tanpa baris aksi di seksi 3 → {', '.join(groups['?'])}")
        bad = [f for f in files if not inside_root(root, f)]
        if bad:
            raise Stop(f"{self.brief.name}: path di luar root repo → {', '.join(bad)}")
        self.create, self.modify, self.delete = groups["CREATE"], groups["MODIFY"], groups["DELETE"]
        self.unit_files = files
        self.unit_name = re.sub(r"^brief-\d{2}-|\.md$", "", self.brief.name).replace("-", " ")
        self.slug = taskdir_slug(self.taskdir_rel)
        self.profile_dir = profile_dir_for(root, profile_dir or None)
        self.notes: List[str] = []

    # ------------------------------------------------------------ pemeriksaan tanpa mutasi

    def inspect(self) -> Dict[str, Any]:
        code, out = scope(self.root, self.brief_rel)
        dirty = [p for p in changed(self.root) if p in self.unit_files]
        return {"scope": {"verdict": "PASS" if code == 0 else "FAIL" if code == 1 else "ERROR", "detail": out},
                "changed": dirty, "anchors": anchor_report(self.root, [f for f in self.modify if f in dirty],
                                                           self.actions)}

    def guard(self, anchor_ok: str) -> Dict[str, Any]:
        """Semua syarat pendaratan; `Stop` sebelum satu byte pun berubah."""
        if self.status not in ("READY", "DONE"):
            raise Stop(f"brief `{self.brief.name}` ber-status `{self.status}` — hanya `READY` (atau `DONE` fase "
                       "`TERPUTUS`) yang didaratkan")
        landed = done_landed(self.root, self.brief_rel)
        if landed:
            raise Stop(f"unit {self.nn} sudah mendarat di commit {landed} — tidak ada yang dikerjakan")
        staged = [p for p in git(self.root, "diff", "--cached", "--name-only").splitlines()
                  if p and p not in self.unit_files]
        if staged:
            raise Stop("index memuat perubahan di luar unit: " + ", ".join(staged[:5])
                       + " — commit unit hanya boleh membawa berkas unit; lepas dulu (`git restore --staged`)")
        report = self.inspect()
        if report["scope"]["verdict"] != "PASS":
            raise Stop(f"scope tidak lolos — ikuti matriks bukti disk (execution-protocol bagian 3):\n"
                       f"{report['scope']['detail']}")
        missing = [f for f in self.create if not (self.root / f).is_file()]
        if missing:
            raise Stop("berkas `CREATE` belum ada di disk: " + ", ".join(missing)
                       + " — implementor belum menuntaskan unit; laporan `DONE` tidak jujur")
        if not report["changed"] and not any((self.root / f).exists() for f in self.delete):
            raise Stop("tree unit bersih — tidak ada yang didaratkan (fase `TERPUTUS`: kembalikan status brief ke "
                       "`READY` lalu dispatch ulang)")
        other = [r for r in report["anchors"] if r["verdict"] == "LAIN"]
        if other and not anchor_ok:
            lines = [f"- {r['file']}: anchor {r['anchor'] or '(kosong)'} · hunk di konteks lain: {' | '.join(r['other'])}"
                     for r in other]
            raise Stop("hunk di luar `Anchor` (kandidat pelanggaran scope tingkat simbol):\n" + "\n".join(lines)
                       + "\nBuka hunk itu. Pelanggaran → matriks bukti disk (tandai `BLOCKED`). Sah → ulangi dengan "
                         "`--anchor-ok \"<alasan>\"`.")
        if other:
            self.notes.append(f"anchor diterima manual ({len(other)} berkas): {anchor_ok}")
        empty = [r["file"] for r in report["anchors"] if r["verdict"] == "KOSONG"]
        if empty:
            self.notes.append("hunk tanpa konteks header (periksa isi hunk; rekomendasi profil: diff driver): "
                              + ", ".join(empty))
        return report

    # ------------------------------------------------------------ mutasi

    def run_format(self) -> str:
        fmt = format_command(self.profile_dir)
        targets = [f for f in self.create + self.modify if (self.root / f).is_file()]
        if not fmt or not targets:
            return "-"
        try:
            proc = subprocess.run(shlex.split(fmt) + targets, cwd=str(self.root), capture_output=True, text=True)
            code, tail = proc.returncode, (proc.stdout + proc.stderr).strip()[-300:]
        except (OSError, ValueError) as exc:
            code, tail = 127, str(exc)
        if code != 0:
            self.notes.append(f"formatter exit {code} — unit didaratkan tanpa format: {tail}")
            return f"GAGAL (exit {code})"
        scode, sout = scope(self.root, self.brief_rel)
        if scode == 0:
            return "OK"
        stray = [p for p in changed(self.root) if p not in self.unit_files]
        tracked = [p for p in stray if git_ok(self.root, "ls-files", "--error-unmatch", "--", p)[0]]
        if tracked:
            git_ok(self.root, "restore", "--", *tracked)
        scode, sout = scope(self.root, self.brief_rel)
        if scode != 0:
            raise Stop("formatter meninggalkan berkas di luar unit yang tidak dapat dipulihkan otomatis:\n" + sout)
        self.notes.append("formatter menyentuh berkas di luar unit, dipulihkan: " + ", ".join(tracked)
                          + " — baris `format` profil perlu dikoreksi (`frontend:profile` REFRESH)")
        return "OK (melebar, dipulihkan)"

    def land(self, commit_type: str, anchor_ok: str) -> Dict[str, Any]:
        report = self.guard(anchor_ok)
        fmt = self.run_format()
        original = self.text
        if self.status == "READY":
            write_keep_newline(self.brief, set_frontmatter_field(original, "status", "DONE"))
        staged: List[str] = []
        try:
            doomed = [f for f in self.delete if (self.root / f).exists()]
            if doomed:
                ok, out = git_ok(self.root, "rm", "-q", "--", *doomed)
                if not ok:
                    raise Stop(f"`git rm` gagal: {out.strip()[-300:]}")
                staged += doomed
            keep = [f for f in self.create + self.modify if (self.root / f).is_file()]
            if keep:
                ok, out = git_ok(self.root, "add", "--", *keep)
                if not ok:
                    raise Stop(f"`git add` gagal: {out.strip()[-300:]}")
                staged += keep
            subject = f"{commit_type}({self.slug}): implement unit {self.nn} - {self.unit_name}"
            ok, out = git_ok(self.root, "commit", "-q", "-m", subject)
            if not ok:
                raise Stop(f"`git commit` gagal — status brief dikembalikan, index unit dilepas:\n{out.strip()[-400:]}")
        except Stop:
            if self.status == "READY":
                write_keep_newline(self.brief, original)
            if staged:
                git_ok(self.root, "reset", "-q", "--", *staged)
            raise
        sha = git(self.root, "rev-parse", "--short=7", "HEAD").strip()
        return {"commit": sha, "subject": subject, "files": len(staged), "format": fmt,
                "anchors": report["anchors"], "next": self.next_phase()}

    def next_phase(self) -> Dict[str, str]:
        proc = subprocess.run([sys.executable, str(PRECHECK), "--taskdir", self.taskdir_rel, "--json"],
                              cwd=str(self.root), capture_output=True, text=True)
        try:
            data = json.loads(proc.stdout)
        except ValueError:
            return {"phase": "?", "next_unit": "?", "typecheck_per_brief": "?"}
        return {"phase": str(data.get("phase") or "-"), "next_unit": str(data.get("next_unit") or "-"),
                "typecheck_per_brief": str(data.get("typecheck_per_brief") or "-")}


def anchor_lines(rows: List[Dict[str, Any]]) -> List[str]:
    out = []
    for r in rows:
        extra = f" · konteks lain: {' | '.join(r['other'])}" if r["other"] else ""
        out.append(f"- {r['file']} · anchor {', '.join(r['anchor']) or '(kosong)'} · {r['hunks']} hunk · "
                   f"{r['verdict']}{extra}")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Pendaratan satu unit frontend (scope, format, status, commit)")
    parser.add_argument("--taskdir", required=True)
    parser.add_argument("--brief", required=True, help="nomor unit dua digit (NN)")
    parser.add_argument("--check", action="store_true", help="periksa scope dan anchor saja, tanpa mengubah apa pun")
    parser.add_argument("--type", default="feat", choices=COMMIT_TYPES, dest="commit_type",
                        help="tipe conventional commit unit (default feat)")
    parser.add_argument("--anchor-ok", default="", dest="anchor_ok",
                        help="alasan main loop menerima hunk berkonteks lain sesudah membukanya")
    parser.add_argument("--profile-dir", default=None, dest="profile_dir")
    parser.add_argument("--root", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    root = (Path(args.root) if args.root else find_repo_root()).resolve()
    result: Dict[str, Any] = {"unit": args.brief, "notes": []}
    lander = None
    try:
        if not re.fullmatch(r"\d{2}", args.brief):
            raise Stop(f"`--brief {args.brief}` bukan nomor unit dua digit")
        if not is_git_repo(root):
            raise Stop(f"`{root}` bukan repo git")
        lander = Lander(root, args.taskdir, args.brief, args.profile_dir or "")
        if args.check:
            result.update(lander.inspect())
            bad = result["scope"]["verdict"] != "PASS" or any(r["verdict"] == "LAIN" for r in result["anchors"])
            result["status"] = "FAIL" if bad else "PASS"
        else:
            result.update(lander.land(args.commit_type, " ".join(args.anchor_ok.split())))
            result["status"] = "PASS"
    except Stop as exc:
        result.update(status="FAIL", error=str(exc))
    result["notes"] = lander.notes if lander else []
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["status"] == "PASS" else 1
    if result["status"] == "FAIL" and "error" in result:
        print(f"LAND UNIT: [FAIL] unit {args.brief} — {result['error']}\nTidak ada commit yang dibuat.")
        return 1
    if args.check:
        print(f"LAND CHECK: [{result['status']}] unit {args.brief} · scope {result['scope']['verdict']} · "
              f"{len(result['changed'])} berkas unit berubah")
        print(result["scope"]["detail"])
        print("\n".join(anchor_lines(result["anchors"])) or "- (tidak ada berkas MODIFY yang berubah)")
        return 0 if result["status"] == "PASS" else 1
    nxt = result["next"]
    print(f"LAND UNIT: [PASS] unit {args.brief} → {result['commit']} · {result['files']} berkas · "
          f"format {result['format']} · `{result['subject']}`")
    print("\n".join(anchor_lines(result["anchors"]) + [f"- catatan: {n}" for n in result["notes"]]))
    print(f"Terselesaikan: fase={nxt['phase']}; unit_berikutnya={nxt['next_unit']}; "
          f"typecheck_per_brief={nxt['typecheck_per_brief']}")
    return 0


if __name__ == "__main__":
    sys.exit(cli(main))
