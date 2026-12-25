#!/usr/bin/env python3
"""Delegasi kontrak BE+FE ke tiket per repo `fullstack:delegate` (Langkah 44).

Kontrak `APPROVED` dipecah menjadi satu tiket cepat per repo lewat `backend:ticket`/`frontend:ticket` mode delegasi
(`ticket.py new --kontrak <CONTRACT.md> --induk-ac <n,…>`). Skrip ini tidak menulis apa pun ke repo anak: ia membaca
tiket turunan dari disk dan menagih keterpikulannya (44 F7).

    python3 delegate.py check  --kontrak <dir> [--root <dir>] [--json]
    python3 delegate.py status [--root <dir>] [--json]
    python3 delegate.py close  --kontrak <dir> [--root <dir>] [--json]

- `check`  — tiket turunan kontrak di repo BE dan FE: keadaan (DRAFT/READY/DRIFT/BASI/DIBATALKAN), AC induk yang
             dipikul, taskdir yang memakainya, dan `REPORT.md`-nya. PASS bila tiap AC bertag BE dipikul minimal satu
             tiket backend READY dan tiap AC bertag FE oleh tiket frontend READY, semuanya bersegel kontrak yang sama.
             FAIL mencetak AC yang belum dipikul beserta argumen `ticket.py new` untuk menutupnya.
- `status` — ringkasan semua kontrak terbuka: keadaan kontrak, cakupan per sisi, dan kemajuan taskdir.
- `close`  — tutup integrasi (44 F12): hanya bila `check` PASS dan tiap tiket READY punya taskdir ber-`REPORT.md`.
             Menulis `integrasi: SELESAI` dan `closed_at` di frontmatter kontrak (di luar segel); `contract.py sync`
             lalu menandai task induk `done`. Dipanggil sesudah user mengonfirmasi uji integrasi.

Keluaran `--json` selalu JSON. Exit 0 = PASS, 1 = FAIL.

Standard library saja.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fullstack_lib as fl  # noqa: E402
import kontrak_lib as kl  # noqa: E402
from contract import classify as classify_contract, load as load_contract, now_stamp, write  # noqa: E402

PREFIX = "DELEGATE"
SIDE_DIR = {"BE": "backenddev", "FE": "frontenddev"}
SIDE_SKILL = {"BE": "backend:ticket", "FE": "frontend:ticket"}
SIDE_GATE = {"BE": "backend:tech-lead", "FE": "frontend:lead"}


def emit(as_json: bool, payload: Dict[str, Any], line: str) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False) if as_json else line)


def fail(as_json: bool, problems: List[str], **extra: Any) -> int:
    emit(as_json, {"status": "FAIL", "problems": problems, **extra}, f"{PREFIX} FAIL: " + "; ".join(problems))
    return 1


# ------------------------------------------------------------------ tiket turunan

def copy_ok(copy_text: Optional[str], seal: str) -> bool:
    if copy_text is None:
        return False
    if kl.ticket_seal(copy_text) == seal:
        return True
    try:
        cfm, _ = kl.split_frontmatter(copy_text)
    except kl.FrontmatterError:
        return False
    norm = str(cfm.get("approved_seal_norm") or "-").strip()
    return (str(cfm.get("approved_seal") or "").strip() == seal and norm not in kl._NA
            and kl.ticket_seal_norm(copy_text) == norm)


def taskdirs_of(repo: Path, side: str, ticket_rel: str) -> List[Dict[str, Any]]:
    """Taskdir repo yang `ticket_source`-nya tiket ini, beserta ada tidaknya `REPORT.md` (rantai tuntas)."""
    docs = repo / SIDE_DIR[side] / "docs"
    out: List[Dict[str, Any]] = []
    if not docs.is_dir():
        return out
    for task in sorted(docs.glob("*/TASK.md")):
        text, _ = kl.read_doc(task)
        if text is None:
            continue
        try:
            fm, _ = kl.split_frontmatter(text)
        except kl.FrontmatterError:
            continue
        src = str(fm.get("ticket_source") or "").strip().removeprefix("./")
        if src == ticket_rel:
            out.append({"taskdir": task.parent.relative_to(repo).as_posix(),
                        "selesai": (task.parent / "REPORT.md").is_file()})
    return out


def children(root: Path, repo_dir: str, side: str, key: str, seal: str) -> List[Dict[str, Any]]:
    """Tiket turunan kontrak `key` di satu repo, dibaca dari `<prefix>/tickets/*/TICKET.md`."""
    repo = root / repo_dir
    base = repo / SIDE_DIR[side] / "tickets"
    rows: List[Dict[str, Any]] = []
    if not base.is_dir():
        return rows
    for d in sorted(p for p in base.iterdir() if p.is_dir() and kl.NAME_RE.match(p.name)):
        text, _ = kl.read_doc(d / kl.TICKET_FILE)
        if text is None:
            continue
        try:
            fm, body = kl.split_frontmatter(text)
        except kl.FrontmatterError:
            continue
        if str(fm.get("contract_key") or "").strip() != key:
            continue
        rel = f"{SIDE_DIR[side]}/tickets/{d.name}/{kl.TICKET_FILE}"
        induk, _ = kl.parse_nums(str(fm.get("induk_ac") or ""))
        status = fm.get("status") or "-"
        copy_text, _ = kl.read_doc(d / kl.CONTRACT_FILE)
        if status == "CANCELLED":
            state = "DIBATALKAN"
        elif str(fm.get("contract_seal") or "").strip() != seal:
            state = "BASI"
        elif not copy_ok(copy_text, seal):
            state = "DRIFT"
        elif status == "READY":
            state = "READY" if kl.seal_matches(text, fm) else "DRIFT"
        else:
            state = "DRAFT"
        rows.append({"sisi": side, "repo": repo_dir, "ticket": rel, "title": kl.h1_of(body), "state": state,
                     "induk_ac": induk, "taskdir": taskdirs_of(repo, side, rel)})
    return rows


def coverage(root: Path, rel: str) -> Dict[str, Any]:
    """Keadaan delegasi satu kontrak (tanpa vonis keluar)."""
    info = classify_contract(root, rel)
    out: Dict[str, Any] = {"kontrak": rel, "state": info["state"], "title": info["title"], "be": info["be"],
                           "fe": info["fe"], "tiket": [], "belum": {}, "perintah": {}, "selesai": False,
                           "integrasi": False}
    if info["state"] != "APPROVED":
        return out
    text, _ = kl.read_doc(root / rel / kl.CONTRACT_FILE)
    cfm, body = kl.split_frontmatter(text or "")
    out["integrasi"] = (cfm.get("integrasi") or "") == "SELESAI"
    seal = info["approved_seal"]
    path = (root / rel / kl.CONTRACT_FILE).resolve()
    tuntas = True
    for side, repo_dir in (("BE", info["be"]), ("FE", info["fe"])):
        rows = children(root, repo_dir, side, rel, seal)
        out["tiket"] += rows
        want = kl.acs_for(body, side)
        got = {n for r in rows if r["state"] == "READY" for n in r["induk_ac"]}
        lost = [n for n in want if n not in got]
        if lost:
            out["belum"][side] = lost
            out["perintah"][side] = {
                "cwd": str((root / repo_dir).resolve()), "skill": SIDE_SKILL[side],
                "argumen": f"--kontrak {path} --induk-ac {','.join(map(str, lost))}"}
        live = [r for r in rows if r["state"] == "READY"]
        if not live or not all(t["selesai"] for r in live for t in r["taskdir"]) or not all(r["taskdir"] for r in live):
            tuntas = False
    out["selesai"] = tuntas and not out["belum"]
    return out


# ------------------------------------------------------------------ CLI

def line_of(c: Dict[str, Any]) -> List[str]:
    lines = [f"- {c['kontrak']} · {c['state']} · {c['title'] or '-'}"]
    for r in c["tiket"]:
        task = ", ".join(f"{t['taskdir']}{' (REPORT)' if t['selesai'] else ''}" for t in r["taskdir"]) or "-"
        lines.append(f"  {r['sisi']} {r['repo']}/{r['ticket']} · {r['state']} · AC induk "
                     f"{','.join(map(str, r['induk_ac'])) or '-'} · taskdir {task}")
    for side, lost in c["belum"].items():
        cmd = c["perintah"][side]
        lines.append(f"  BELUM {side}: AC {', '.join(f'AC-{n}' for n in lost)} → `cd {cmd['cwd']}` lalu "
                     f"`{cmd['skill']}` mode delegasi `{cmd['argumen']}`")
    return lines


def cmd_check(root: Path, args: argparse.Namespace) -> int:
    rel, text, problems = load_contract(root, args.kontrak)
    if problems:
        return fail(args.json, problems, kontrak=rel)
    c = coverage(root, rel)
    if c["state"] != "APPROVED":
        return fail(args.json, [f"{rel} {c['state']} — hanya kontrak APPROVED yang didelegasikan"], **c)
    problems = []
    for side, lost in c["belum"].items():
        problems.append(f"AC bertag {side} belum dipikul tiket {SIDE_DIR[side]} READY: "
                        + ", ".join(f"AC-{n}" for n in lost))
    for r in c["tiket"]:
        if r["state"] in ("BASI", "DRIFT"):
            problems.append(f"{r['repo']}/{r['ticket']} {r['state']} — batalkan tiket itu (`ticket.py cancel` di "
                            f"repo-nya) lalu buat ulang dari kontrak sekarang lewat mode delegasi")
    if problems:
        emit(args.json, {"status": "FAIL", "problems": problems, **c},
             f"{PREFIX} FAIL: {rel}\n" + "\n".join(line_of(c)) + "\n" + "\n".join(f"  - {p}" for p in problems))
        return 1
    gates = ", ".join(f"{r['repo']} → `{SIDE_GATE[r['sisi']]}` ticket_source `{r['ticket']}`"
                      for r in c["tiket"] if r["state"] == "READY")
    # Kontrak tertutup tidak lagi diarahkan ke gerbang repo: kerjanya sudah selesai (lapangan 2612-25).
    tail = "INTEGRASI SELESAI: kontrak ditutup" if c["integrasi"] else f"Lanjut: {gates}"
    emit(args.json, {"status": "PASS", **c},
         f"{PREFIX} PASS: {rel} · semua AC dipikul\n" + "\n".join(line_of(c)) + f"\n  {tail}")
    return 0


def cmd_status(root: Path, args: argparse.Namespace) -> int:
    rows = [coverage(root, rel) for rel in kl.list_dirs(root, kl.KONTRAK_DIR)]
    rows = [r for r in rows if r["state"] != "DIBATALKAN"]
    lines = [f"{PREFIX} STATUS: {len(rows)} kontrak"]
    for c in rows:
        lines += line_of(c)
        if c["integrasi"]:
            lines.append("  INTEGRASI SELESAI: kontrak ditutup")
        elif c["selesai"]:
            lines.append("  SIAP UJI INTEGRASI: semua tiket turunan punya taskdir ber-REPORT — konfirmasi lalu `close`")
    emit(args.json, {"status": "PASS", "kontrak": rows}, "\n".join(lines))
    return 0


def cmd_close(root: Path, args: argparse.Namespace) -> int:
    rel, text, problems = load_contract(root, args.kontrak)
    if problems:
        return fail(args.json, problems, kontrak=rel)
    c = coverage(root, rel)
    if c["state"] != "APPROVED":
        return fail(args.json, [f"{rel} {c['state']} — hanya kontrak APPROVED yang ditutup"], kontrak=rel)
    fm, _ = kl.split_frontmatter(text)
    if (fm.get("integrasi") or "") == "SELESAI":
        return fail(args.json, [f"{rel} sudah ditutup ({fm.get('closed_at', '-')})"], kontrak=rel)
    problems = [f"AC bertag {side} belum dipikul tiket READY: {', '.join(f'AC-{n}' for n in lost)}"
                for side, lost in c["belum"].items()]
    problems += [f"{r['repo']}/{r['ticket']} {r['state']}" for r in c["tiket"] if r["state"] in ("BASI", "DRIFT")]
    for r in c["tiket"]:
        if r["state"] == "READY" and not r["taskdir"]:
            problems.append(f"{r['repo']}/{r['ticket']} belum dikerjakan (tanpa taskdir ber-ticket_source)")
        problems += [f"{r['repo']}/{t['taskdir']} belum ber-REPORT.md" for t in r["taskdir"]
                     if r["state"] == "READY" and not t["selesai"]]
    if problems:
        return fail(args.json, problems, kontrak=rel)
    write(root, rel, kl.set_fields(text, integrasi="SELESAI", closed_at=now_stamp()))
    emit(args.json, {"status": "PASS", "kontrak": rel},
         f"{PREFIX} CLOSE: {rel} · integrasi SELESAI · jalankan `contract.py sync --kontrak {rel} --push`")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s_check = sub.add_parser("check")
    s_check.add_argument("--kontrak", required=True)
    s_status = sub.add_parser("status")
    s_close = sub.add_parser("close")
    s_close.add_argument("--kontrak", required=True)
    for s in (s_check, s_status, s_close):
        s.add_argument("--root", default=None, help="root multi-repo; default cwd")
        s.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.root or ".").resolve()
    if fl.inside_git(root):
        problem = "cwd ada di dalam repo git — jalankan dari root multi-repo (folder induk repo-repo)"
        if args.cmd == "status":
            emit(args.json, {"status": "PASS", "kontrak": [], "note": problem}, f"{PREFIX} STATUS: {problem}")
            return 0
        return fail(args.json, [problem])
    return {"check": cmd_check, "status": cmd_status, "close": cmd_close}[args.cmd](root, args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
