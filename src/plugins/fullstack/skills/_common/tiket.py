#!/usr/bin/env python3
"""CLI siklus hidup tiket fullstack `fullstack:ticket` (Langkah 44).

Tiket teknis yang sudah jelas dan menyentuh satu repo backend dan satu repo frontend sekaligus. Tiap ticketdir
`.fullstack/tickets/<YYMMDDhhmm>-<slug>/` di root multi-repo memuat satu `TICKET.md`: permintaan, kondisi sekarang
berbukti `<repo>/<path>:<baris>`, perubahan, dan `AC-{n}`. Tanpa git, tanpa commit. Tiket READY menjadi
`ticket_source` `fullstack:contract`; elisitasi bisnis tetap milik `analyst:intake` (44 F3).

    python3 tiket.py state   [--all] [--root <dir>] [--json]
    python3 tiket.py new     --slug <slug> --title <judul> --request <teks|-> --be <repo> --fe <repo>
    python3 tiket.py check   --ticketdir <dir>
    python3 tiket.py approve --ticketdir <dir>
    python3 tiket.py reopen  --ticketdir <dir>
    python3 tiket.py cancel  --ticketdir <dir>

Segel `approved_seal`/`approved_seal_norm` sama dengan tiket analyst dan tiket cepat repo (44 F4). Keluaran `--json`
selalu JSON. Exit 0 = PASS, 1 = ditolak atau FAIL.

Standard library saja.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fullstack_lib as fl  # noqa: E402
import kontrak_lib as kl  # noqa: E402
from contract import repo_problems  # noqa: E402

PREFIX = "TICKET"
TEMPLATE = Path(__file__).resolve().parents[1] / "ticket" / "templates" / "ticket-template.md"
STATUSES = ("DRAFT", "READY", "CANCELLED")
OPEN_STATES = ("DRAFT", "READY", "DRIFT")
SECTIONS = ("Permintaan", "Kondisi Sekarang", "Perubahan", "Acceptance Criteria")
AC_MAX = 8


def emit(as_json: bool, payload: Dict[str, Any], line: str) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False) if as_json else line)


def fail(as_json: bool, problems: List[str], **extra: Any) -> int:
    emit(as_json, {"status": "FAIL", "problems": problems, **extra}, f"{PREFIX} FAIL: " + "; ".join(problems))
    return 1


def now_stamp() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def load(root: Path, value: str) -> Tuple[str, Optional[str], List[str]]:
    rel = kl.rel_dir(root, value, kl.TIKET_DIR, kl.TICKET_FILE)
    problem = kl.dir_problem(root, rel, kl.TIKET_DIR, kl.TICKET_FILE)
    if problem:
        return rel, None, [problem]
    text, problem = kl.read_doc(root / rel / kl.TICKET_FILE)
    return rel, text, [problem] if problem else []


def write(root: Path, rel: str, text: str) -> None:
    fl.write_atomic(root / rel / kl.TICKET_FILE, text)


def classify(root: Path, rel: str) -> Dict[str, Any]:
    info: Dict[str, Any] = {"ticketdir": rel, "ticket": f"{rel}/{kl.TICKET_FILE}", "state": "RUSAK", "title": "",
                            "note": "", "be": "", "fe": "", "approvals": 0}
    text, problem = kl.read_doc(root / rel / kl.TICKET_FILE)
    if text is None:
        info["note"] = problem
        return info
    try:
        fm, body = kl.split_frontmatter(text)
    except kl.FrontmatterError as exc:
        info["note"] = str(exc)
        return info
    info.update(title=kl.h1_of(body), be=fm.get("be", ""), fe=fm.get("fe", ""),
                approvals=kl.int_field(fm, "approvals"))
    if fm.get("kind") != kl.TICKET_KIND:
        info["note"] = f"`kind: {fm.get('kind', '-')}` bukan `{kl.TICKET_KIND}`"
        return info
    status = fm.get("status", "")
    if status == "DRAFT":
        info["state"] = "DRAFT"
    elif status == "CANCELLED":
        info["state"] = "DIBATALKAN"
    elif status == "READY":
        info["state"] = "READY" if kl.seal_matches(text, fm) else "DRIFT"
        if info["state"] == "DRIFT":
            info["note"] = "isi berubah sesudah disetujui"
    else:
        info["note"] = f"status `{status or '-'}` bukan {' | '.join(STATUSES)}"
    return info


def kontrak_users(root: Path) -> Dict[str, List[str]]:
    """`ticket → [dir kontrak]` dari `ticket_source` kontrak di `.fullstack/kontrak/`."""
    out: Dict[str, List[str]] = {}
    for rel in kl.list_dirs(root, kl.KONTRAK_DIR):
        text, _ = kl.read_doc(root / rel / kl.CONTRACT_FILE)
        try:
            fm, _ = kl.split_frontmatter(text or "")
        except kl.FrontmatterError:
            continue
        src = str(fm.get("ticket_source") or "").strip()
        if src:
            out.setdefault(src, []).append(rel)
    return out


def cmd_state(root: Path, args: argparse.Namespace) -> int:
    users = kontrak_users(root)
    rows = []
    for rel in kl.list_dirs(root, kl.TIKET_DIR):
        info = classify(root, rel)
        if info["state"] == "DIBATALKAN" and not args.all:
            continue
        info["kontrak"] = users.get(info["ticket"], [])
        rows.append(info)
    lines = [f"{PREFIX} STATE: {len(rows)} tiket di {kl.TIKET_DIR}/"]
    for r in rows:
        extra = f" · {r['note']}" if r["note"] else ""
        used = f" · kontrak {', '.join(r['kontrak'])}" if r["kontrak"] else ""
        lines.append(f"- {r['ticketdir']} · {r['state']} · {r['title'] or '-'}{extra}{used}")
    emit(args.json, {"status": "PASS", "tickets": rows}, "\n".join(lines))
    return 0


def quote(request: str) -> str:
    lines = kl.normalize_text(request).strip("\n").split("\n")
    return "\n".join(f"> {l}".rstrip() for l in lines)


def cmd_new(root: Path, args: argparse.Namespace) -> int:
    slug = args.slug.strip()
    if not kl.SLUG_RE.match(slug) or len(slug) > kl.SLUG_MAX:
        return fail(args.json, [f"slug `{slug}` wajib kebab-case huruf kecil, paling panjang {kl.SLUG_MAX} karakter"])
    title = " ".join(args.title.split())
    if not title or kl.PLACEHOLDER_RE.search(title):
        return fail(args.json, ["`--title` kosong atau berisi placeholder"])
    request = sys.stdin.read() if args.request == "-" else args.request
    if not request.strip():
        return fail(args.json, ["`--request` kosong — salin permintaan asli user apa adanya"])
    be, fe = args.be.strip().strip("/"), args.fe.strip().strip("/")
    problems = repo_problems(root, be, fe)
    if problems:
        return fail(args.json, problems)
    for rel in kl.list_dirs(root, kl.TIKET_DIR):
        m = kl.NAME_RE.match(rel.rpartition("/")[2])
        info = classify(root, rel)
        if m and m.group(1) == slug and info["state"] in OPEN_STATES:
            return fail(args.json, [f"tiket ber-slug `{slug}` masih terbuka: {rel} ({info['state']}) — lanjutkan "
                                    f"tiket itu, atau batalkan dulu lewat `tiket.py cancel`"])
    if not TEMPLATE.is_file():
        return fail(args.json, ["templat `skills/ticket/templates/ticket-template.md` hilang — pasang ulang plugin"])
    created = fl.stamp()
    rel = f"{kl.TIKET_DIR}/{created}-{slug}"
    if (root / rel).exists():
        return fail(args.json, [f"`{rel}` sudah ada — tunggu satu menit atau pilih slug lain"])
    text = (kl.normalize_text(TEMPLATE.read_text(encoding="utf-8"))
            .replace("{{slug}}", slug).replace("{{created}}", created).replace("{{title}}", title)
            .replace("{{be}}", be).replace("{{fe}}", fe).replace("{{request}}", quote(request)))
    write(root, rel, text)
    emit(args.json, {"status": "PASS", "ticketdir": rel, "ticket": f"{rel}/{kl.TICKET_FILE}"},
         f"{PREFIX} NEW: {rel}/{kl.TICKET_FILE} (DRAFT)")
    return 0


def card_problems(root: Path, rel: str, text: str) -> List[str]:
    try:
        fm, body = kl.split_frontmatter(text)
    except kl.FrontmatterError as exc:
        return [f"frontmatter: {exc}"]
    problems: List[str] = []
    m = kl.NAME_RE.match(rel.rpartition("/")[2])
    if fm.get("kind") != kl.TICKET_KIND:
        problems.append(f"frontmatter `kind` wajib `{kl.TICKET_KIND}`")
    if fm.get("status") not in STATUSES:
        problems.append(f"frontmatter `status` wajib {' | '.join(STATUSES)}")
    if m and fm.get("slug") != m.group(1):
        problems.append(f"frontmatter `slug` (`{fm.get('slug', '-')}`) tidak sama dengan nama ticketdir (`{m.group(1)}`)")
    be, fe = (fm.get("be") or "").strip("/"), (fm.get("fe") or "").strip("/")
    problems += repo_problems(root, be, fe) if be and fe else ["frontmatter `be` dan `fe` wajib terisi"]
    sec_problems, content = kl.structure_problems(body, SECTIONS)
    problems += sec_problems
    if "Kondisi Sekarang" in content and be and fe:
        bukti = kl.evidence_lines(content["Kondisi Sekarang"])
        if not bukti:
            problems.append("`## Kondisi Sekarang` tanpa bukti `<repo>/<path>:<baris>` berbacktick")
        problems += [p for p in (kl.evidence_problem(root, *b, repos=(be, fe)) for b in bukti) if p]
        if bukti and not any(p.startswith(be + "/") for p, _, _ in bukti):
            problems.append(f"`## Kondisi Sekarang` tanpa bukti di repo BE `{be}`")
        if bukti and not any(p.startswith(fe + "/") for p, _, _ in bukti):
            problems.append(f"`## Kondisi Sekarang` tanpa bukti di repo FE `{fe}`")
    ac_lines = content.get("Acceptance Criteria", [])
    numbers = []
    for _, line in ac_lines:
        mac = kl.TICKET_AC_RE.match(line)
        if mac:
            numbers.append(int(mac.group(1)))
            if not line[mac.end():].strip():
                problems.append(f"`AC-{mac.group(1)}` tanpa isi")
        elif kl.LIST_ITEM_RE.match(line):
            problems.append(f"butir AC tidak kanonik (`- **AC-{{n}}**: …`): `{line.strip()[:60]}`")
    if "Acceptance Criteria" in content:
        if not numbers:
            problems.append("`## Acceptance Criteria` tanpa baris `- **AC-{n}**: …`")
        elif numbers != list(range(1, len(numbers) + 1)):
            problems.append(f"penomoran AC wajib 1..n berurutan (ada: {', '.join(map(str, numbers))})")
        if len(numbers) > AC_MAX:
            problems.append(f"{len(numbers)} AC melewati batas {AC_MAX} — pecah tiketnya, atau `analyst:intake`")
    ac_section = {no for no, _ in ac_lines}
    strays = [no for no, l in kl.iter_outside_fences(body) if kl.TICKET_AC_RE.match(l) and no not in ac_section]
    if strays:
        problems.append("baris `- **AC-{n}**:` di luar `## Acceptance Criteria` (baris badan "
                        + ", ".join(map(str, strays)) + ")")
    return problems


def cmd_check(root: Path, args: argparse.Namespace) -> int:
    rel, text, problems = load(root, args.ticketdir)
    if not problems:
        problems = card_problems(root, rel, text)
    if problems:
        return fail(args.json, problems, ticketdir=rel)
    emit(args.json, {"status": "PASS", "ticketdir": rel}, f"{PREFIX} CHECK PASS: {rel}/{kl.TICKET_FILE}")
    return 0


def cmd_approve(root: Path, args: argparse.Namespace) -> int:
    rel, text, problems = load(root, args.ticketdir)
    if problems:
        return fail(args.json, problems, ticketdir=rel)
    info = classify(root, rel)
    if info["state"] != "DRAFT":
        return fail(args.json, [f"{rel} {info['state']} — hanya DRAFT yang dapat disetujui"
                                + (" (buka ulang dulu lewat `tiket.py reopen`)" if info["state"] == "DRIFT" else "")],
                    ticketdir=rel)
    problems = card_problems(root, rel, text)
    if problems:
        return fail(args.json, ["`check` belum PASS"] + problems, ticketdir=rel)
    fm, _ = kl.split_frontmatter(text)
    seal, norm = kl.ticket_seal(text), kl.ticket_seal_norm(text)
    new = kl.set_fields(text, status="READY", approved_seal=seal, approved_seal_norm=norm, approved_at=now_stamp(),
                        approvals=kl.int_field(fm, "approvals") + 1)
    if kl.ticket_seal(new) != seal:
        return fail(args.json, ["segel berubah karena penulisan frontmatter — laporkan sebagai bug plugin"])
    write(root, rel, new)
    emit(args.json, {"status": "PASS", "ticketdir": rel, "ticket": f"{rel}/{kl.TICKET_FILE}", "approved_seal": seal},
         f"{PREFIX} — READY · {rel}/{kl.TICKET_FILE} · segel {seal}")
    return 0


def cmd_reopen(root: Path, args: argparse.Namespace) -> int:
    rel, text, problems = load(root, args.ticketdir)
    if problems:
        return fail(args.json, problems, ticketdir=rel)
    info = classify(root, rel)
    if info["state"] not in ("READY", "DRIFT"):
        return fail(args.json, [f"{rel} {info['state']} — hanya READY/DRIFT yang dapat dibuka ulang"], ticketdir=rel)
    fm, _ = kl.split_frontmatter(text)
    write(root, rel, kl.set_fields(text, status="DRAFT", approved_seal="-", approved_seal_norm="-", approved_at="-",
                                   reopened=kl.int_field(fm, "reopened") + 1))
    users = kontrak_users(root).get(f"{rel}/{kl.TICKET_FILE}", [])
    warn = [f"dipakai kontrak {', '.join(users)} — kontrak itu gagal `check` sampai tiket disetujui ulang"] if users else []
    emit(args.json, {"status": "PASS", "ticketdir": rel, "warnings": warn},
         f"{PREFIX} REOPEN: {rel} → DRAFT" + "".join(f"\n  PERINGATAN: {w}" for w in warn))
    return 0


def cmd_cancel(root: Path, args: argparse.Namespace) -> int:
    rel, text, problems = load(root, args.ticketdir)
    if problems:
        return fail(args.json, problems, ticketdir=rel)
    info = classify(root, rel)
    if info["state"] not in OPEN_STATES:
        return fail(args.json, [f"{rel} {info['state']} — hanya DRAFT/READY/DRIFT yang dapat dibatalkan"],
                    ticketdir=rel)
    write(root, rel, kl.set_fields(text, status="CANCELLED", cancelled_at=now_stamp()))
    emit(args.json, {"status": "PASS", "ticketdir": rel}, f"{PREFIX} CANCEL: {rel} → CANCELLED")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("state")
    s.add_argument("--all", action="store_true", help="ikut tampilkan tiket DIBATALKAN")
    subs = [s]
    s = sub.add_parser("new")
    s.add_argument("--slug", required=True)
    s.add_argument("--title", required=True)
    s.add_argument("--request", required=True, help="permintaan asli user apa adanya, atau `-` untuk stdin")
    s.add_argument("--be", required=True, help="dir repo backend relatif root")
    s.add_argument("--fe", required=True, help="dir repo frontend relatif root")
    subs.append(s)
    for name in ("check", "approve", "reopen", "cancel"):
        s = sub.add_parser(name)
        s.add_argument("--ticketdir", required=True)
        subs.append(s)
    for s in subs:
        s.add_argument("--root", default=None, help="root multi-repo; default cwd")
        s.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.root or ".").resolve()
    if fl.inside_git(root):
        problem = "cwd ada di dalam repo git — tiket fullstack ditulis dari root multi-repo (folder induk repo-repo)"
        if args.cmd == "state":
            emit(args.json, {"status": "PASS", "tickets": [], "note": problem}, f"{PREFIX} STATE: {problem}")
            return 0
        return fail(args.json, [problem])
    return {"state": cmd_state, "new": cmd_new, "check": cmd_check, "approve": cmd_approve, "reopen": cmd_reopen,
            "cancel": cmd_cancel}[args.cmd](root, args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
