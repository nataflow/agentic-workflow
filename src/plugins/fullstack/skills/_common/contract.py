#!/usr/bin/env python3
"""CLI siklus hidup kontrak BE+FE `fullstack:contract` (Langkah 44).

Tiap dir kontrak `.fullstack/kontrak/<YYMMDDhhmm>-<slug>/` di root multi-repo memuat satu `CONTRACT.md`: kondisi
sekarang berbukti `<repo>/<path>:<baris>`, cakupan AC induk bertag sisi, endpoint, galat, dan aturan. Tanpa git, tanpa
commit (44 F2). Segelnya dibaca repo anak lewat salinan di tiket turunan (44 F4, F6).

    python3 contract.py state   [--all] [--root <dir>] [--json]
    python3 contract.py new     --slug <slug> --title <judul> --ticket <TICKET.md> --be <repo> --fe <repo>
    python3 contract.py check   --kontrak <dir>
    python3 contract.py review  --kontrak <dir> --verdict PASS|BLOCKED --sidik <sidik>
    python3 contract.py approve --kontrak <dir>
    python3 contract.py reopen  --kontrak <dir>
    python3 contract.py cancel  --kontrak <dir>

- `new`     — alokasikan dir kontrak dari templat (DRAFT); tiket sumber wajib READY bersegel, `--be`/`--fe` wajib repo
              berprofil `VALID` dengan peran itu. Baris `## Cakupan AC` diisi dari AC tiket sumber, tag sisinya diisi model.
- `check`   — vonis mekanis; PASS mencetak `sidik` isi sekarang yang dikirim ke `contract-reviewer`.
- `review`  — catat vonis reviewer atas sidik yang ia gemakan; sidik yang bukan isi sekarang ditolak.
- `approve` — DRAFT + `check` PASS + review PASS atas sidik sekarang + tiket sumber masih READY → APPROVED bersegel.
              Dipanggil sesudah jawaban eksplisit user.
- `reopen`  — APPROVED/DRIFT → DRAFT; segel dan review dikosongkan. Tiket turunan menjadi basi (`delegate.py check`).
- `cancel`  — DRAFT/APPROVED/DRIFT → CANCELLED atas keputusan user.

Keluaran `--json` selalu JSON. Exit 0 = PASS, 1 = ditolak atau FAIL.

Standard library saja.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fullstack_lib as fl  # noqa: E402
import kontrak_lib as kl  # noqa: E402

PREFIX = "CONTRACT"
TEMPLATE = Path(__file__).resolve().parents[1] / "contract" / "templates" / "contract-template.md"
STATUSES = ("DRAFT", "APPROVED", "CANCELLED")
OPEN_STATES = ("DRAFT", "APPROVED", "DRIFT")
SECTIONS = ("Ringkasan", "Kondisi Sekarang", "Cakupan AC", "Endpoint", "Galat", "Aturan")
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
ENDPOINT_RE = re.compile(r"^### +(GET|POST|PUT|PATCH|DELETE) +(/\S*)\s*$")
SIFAT_RE = re.compile(r"^- \*\*Sifat\*\*: *(baru|berubah|tetap)\b", re.IGNORECASE)
STATUS_RE = re.compile(r"^- \*\*Status\*\*: *.*\b[1-5]\d\d\b")
FIELD_ROW_RE = re.compile(r"^\|.*\|\s*(wajib|opsional)\s*\|")   # huruf kecil: header `Wajib` bukan baris field
REVIEW_RE = re.compile(r"^(PASS|BLOCKED)@([0-9a-f]{16})$")
SIDIK_RE = re.compile(r"^[0-9a-f]{16}$")


# ------------------------------------------------------------------ dasar

def emit(as_json: bool, payload: Dict[str, Any], line: str) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False) if as_json else line)


def fail(as_json: bool, problems: List[str], **extra: Any) -> int:
    emit(as_json, {"status": "FAIL", "problems": problems, **extra}, f"{PREFIX} FAIL: " + "; ".join(problems))
    return 1


def now_stamp() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def root_problem(root: Path) -> str:
    if fl.inside_git(root):
        return "cwd ada di dalam repo git — jalankan dari root multi-repo (folder induk repo-repo)"
    return ""


def load(root: Path, value: str) -> Tuple[str, Optional[str], List[str]]:
    rel = kl.rel_dir(root, value, kl.KONTRAK_DIR, kl.CONTRACT_FILE)
    problem = kl.dir_problem(root, rel, kl.KONTRAK_DIR, kl.CONTRACT_FILE)
    if problem:
        return rel, None, [problem]
    text, problem = kl.read_doc(root / rel / kl.CONTRACT_FILE)
    return rel, text, [problem] if problem else []


def write(root: Path, rel: str, text: str) -> None:
    fl.write_atomic(root / rel / kl.CONTRACT_FILE, text)


# ------------------------------------------------------------------ keadaan

def classify(root: Path, rel: str) -> Dict[str, Any]:
    info: Dict[str, Any] = {"kontrak": rel, "path": f"{rel}/{kl.CONTRACT_FILE}", "state": "RUSAK", "title": "",
                            "note": "", "be": "", "fe": "", "ticket_source": "", "approvals": 0,
                            "approved_seal": "-"}
    text, problem = kl.read_doc(root / rel / kl.CONTRACT_FILE)
    if text is None:
        info["note"] = problem
        return info
    try:
        fm, body = kl.split_frontmatter(text)
    except kl.FrontmatterError as exc:
        info["note"] = str(exc)
        return info
    info.update(title=kl.h1_of(body), be=fm.get("be", ""), fe=fm.get("fe", ""),
                ticket_source=fm.get("ticket_source", ""), approvals=kl.int_field(fm, "approvals"),
                approved_seal=fm.get("approved_seal", "-") or "-")
    if fm.get("kind") != kl.CONTRACT_KIND:
        info["note"] = f"`kind: {fm.get('kind', '-')}` bukan `{kl.CONTRACT_KIND}`"
        return info
    status = fm.get("status", "")
    if status == "DRAFT":
        info["state"] = "DRAFT"
    elif status == "CANCELLED":
        info["state"] = "DIBATALKAN"
    elif status == "APPROVED":
        if kl.seal_matches(text, fm):
            info["state"] = "APPROVED"
        else:
            info["state"] = "DRIFT"
            info["note"] = ("isi berubah sesudah disetujui" if (fm.get("approved_seal") or "-") not in kl._NA
                            else "APPROVED tanpa `approved_seal`")
    else:
        info["note"] = f"status `{status or '-'}` bukan {' | '.join(STATUSES)}"
    return info


def cmd_state(root: Path, args: argparse.Namespace) -> int:
    rows = [classify(root, rel) for rel in kl.list_dirs(root, kl.KONTRAK_DIR)]
    rows = [r for r in rows if args.all or r["state"] != "DIBATALKAN"]
    lines = [f"{PREFIX} STATE: {len(rows)} kontrak di {kl.KONTRAK_DIR}/"]
    for r in rows:
        extra = f" · {r['note']}" if r["note"] else ""
        lines.append(f"- {r['kontrak']} · {r['state']} · {r['title'] or '-'} · BE {r['be'] or '-'} · "
                     f"FE {r['fe'] or '-'}{extra}")
    emit(args.json, {"status": "PASS", "kontrak": rows}, "\n".join(lines))
    return 0


# ------------------------------------------------------------------ new

def repo_problems(root: Path, be: str, fe: str) -> List[str]:
    """`--be`/`--fe` wajib repo di root dengan profil `VALID` berperan BE/FE."""
    result = fl.scan(root)
    idx = fl.repo_index(result)
    problems = []
    for peran, dir_ in (("BE", be), ("FE", fe)):
        dir_ = dir_.strip().strip("/")
        repo = idx.get(dir_)
        if repo is None:
            problems.append(fl.bukan_di_root(result, "repo", dir_ or "-"))
        elif peran not in fl.peran_valid(repo):
            problems.append(f"repo `{dir_}` tanpa profil {peran} `VALID` — "
                            f"{fl.arahan_profil(dir_, next((p for p in repo['profil'] if p['peran'] == peran), None))}")
    return problems


def ac_block(acs: Dict[int, str]) -> str:
    return "\n".join(f"- **AC-{n}** [<isi: BE | FE | BE+FE>]: {text}" for n, text in sorted(acs.items()))


def cmd_new(root: Path, args: argparse.Namespace) -> int:
    slug = args.slug.strip()
    if not kl.SLUG_RE.match(slug) or len(slug) > kl.SLUG_MAX:
        return fail(args.json, [f"slug `{slug}` wajib kebab-case huruf kecil, paling panjang {kl.SLUG_MAX} karakter"])
    title = " ".join(args.title.split())
    if not title or kl.PLACEHOLDER_RE.search(title):
        return fail(args.json, ["`--title` kosong atau berisi placeholder"])
    ticket = args.ticket.strip().replace("\\", "/").removeprefix("./")
    status, note = kl.source_verdict(root, ticket)
    problems = [] if status == "PASS" else [note]
    problems += repo_problems(root, args.be, args.fe)
    if problems:
        return fail(args.json, problems)
    acs = kl.source_acs(root, ticket)
    if not acs:
        return fail(args.json, [f"tiket sumber `{ticket}` tanpa baris `- **AC-{{n}}**: …`"])
    for rel in kl.list_dirs(root, kl.KONTRAK_DIR):
        m = kl.NAME_RE.match(rel.rpartition("/")[2])
        info = classify(root, rel)
        if m and m.group(1) == slug and info["state"] in OPEN_STATES:
            return fail(args.json, [f"kontrak ber-slug `{slug}` masih terbuka: {rel} ({info['state']}) — lanjutkan "
                                    f"kontrak itu, atau batalkan dulu lewat `contract.py cancel`"])
    if not TEMPLATE.is_file():
        return fail(args.json, ["templat `skills/contract/templates/contract-template.md` hilang — pasang ulang plugin"])
    created = fl.stamp()
    rel = f"{kl.KONTRAK_DIR}/{created}-{slug}"
    if (root / rel).exists():
        return fail(args.json, [f"`{rel}` sudah ada — tunggu satu menit atau pilih slug lain"])
    text = (kl.normalize_text(TEMPLATE.read_text(encoding="utf-8"))
            .replace("{{slug}}", slug).replace("{{created}}", created).replace("{{title}}", title)
            .replace("{{ticket}}", ticket).replace("{{be}}", args.be.strip().strip("/"))
            .replace("{{fe}}", args.fe.strip().strip("/")).replace("{{ac}}", ac_block(acs)))
    write(root, rel, text)
    emit(args.json, {"status": "PASS", "kontrak": rel, "path": f"{rel}/{kl.CONTRACT_FILE}", "acs": sorted(acs)},
         f"{PREFIX} NEW: {rel}/{kl.CONTRACT_FILE} (DRAFT) · {len(acs)} AC dari {ticket}")
    return 0


# ------------------------------------------------------------------ check

def endpoint_problems(root: Path, lines: List[Tuple[int, str]], be: str) -> Tuple[List[str], List[str]]:
    """Tiap `### METODE /path`: Sifat, Status ber-kode HTTP; `baru`/`berubah` bertabel field wajib/opsional,
    `tetap` berbukti di repo BE. → `(masalah, daftar endpoint)`."""
    problems: List[str] = []
    blocks: List[Tuple[str, List[str]]] = []
    for _, line in lines:
        m = ENDPOINT_RE.match(line)
        if m:
            blocks.append((f"{m.group(1)} {m.group(2)}", []))
        elif line.startswith("### "):
            problems.append(f"subjudul endpoint `{line.strip()[:60]}` wajib `### <{'|'.join(METHODS)}> /path`")
            blocks.append(("", []))
        elif blocks:
            blocks[-1][1].append(line)
        elif line.strip():
            problems.append(f"baris `{line.strip()[:50]}` di `## Endpoint` sebelum subjudul `### METODE /path`")
    names = [n for n, _ in blocks if n]
    if not blocks:
        problems.append("`## Endpoint` tanpa subjudul `### METODE /path` — kontrak tanpa endpoint bukan kontrak BE+FE")
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        problems.append("endpoint ganda: " + ", ".join(dup))
    for name, body in blocks:
        if not name:
            continue
        sifat = next((SIFAT_RE.match(l).group(1).lower() for l in body if SIFAT_RE.match(l)), "")
        if not sifat:
            problems.append(f"`{name}` tanpa `- **Sifat**: baru | berubah | tetap`")
        if not any(STATUS_RE.match(l) for l in body):
            problems.append(f"`{name}` tanpa `- **Status**: …` berisi kode HTTP")
        if sifat in ("baru", "berubah") and not any(FIELD_ROW_RE.match(l.strip()) for l in body):
            problems.append(f"`{name}` ({sifat}) tanpa baris tabel field berkolom `wajib`/`opsional`")
        if sifat == "tetap":
            bukti = kl.evidence_lines([(0, l) for l in body])
            if not any(p.startswith(be.rstrip("/") + "/") for p, _, _ in bukti):
                problems.append(f"`{name}` (tetap) tanpa bukti `{be}/<path>:<baris>` handler sekarang")
            problems += [p for p in (kl.evidence_problem(root, *b, repos=(be,)) for b in bukti) if p]
    return problems, names


def contract_problems(root: Path, rel: str, text: str) -> List[str]:
    try:
        fm, body = kl.split_frontmatter(text)
    except kl.FrontmatterError as exc:
        return [f"frontmatter: {exc}"]
    problems: List[str] = []
    m = kl.NAME_RE.match(rel.rpartition("/")[2])
    if fm.get("kind") != kl.CONTRACT_KIND:
        problems.append(f"frontmatter `kind` wajib `{kl.CONTRACT_KIND}`")
    if fm.get("status") not in STATUSES:
        problems.append(f"frontmatter `status` wajib {' | '.join(STATUSES)}")
    if m and fm.get("slug") != m.group(1):
        problems.append(f"frontmatter `slug` (`{fm.get('slug', '-')}`) tidak sama dengan nama dir (`{m.group(1)}`)")
    be, fe = (fm.get("be") or "").strip("/"), (fm.get("fe") or "").strip("/")
    if not be or not fe:
        problems.append("frontmatter `be` dan `fe` wajib berisi dir repo relatif root")
    else:
        problems += repo_problems(root, be, fe)
    src = (fm.get("ticket_source") or "").strip()
    status, note = kl.source_verdict(root, src)
    if status != "PASS":
        problems.append(f"tiket sumber: {note}")
    sec_problems, content = kl.structure_problems(body, SECTIONS)
    problems += sec_problems
    # Kondisi Sekarang: bukti di repo BE/FE kontrak.
    if "Kondisi Sekarang" in content and be and fe:
        bukti = kl.evidence_lines(content["Kondisi Sekarang"])
        if not bukti:
            problems.append("`## Kondisi Sekarang` tanpa bukti `<repo>/<path>:<baris>` berbacktick")
        problems += [p for p in (kl.evidence_problem(root, *b, repos=(be, fe)) for b in bukti) if p]
    # Cakupan AC: baris kanonik bertag, himpunan nomor = AC tiket sumber.
    if "Cakupan AC" in content:
        nums = []
        for _, line in content["Cakupan AC"]:
            mac = kl.KONTRAK_AC_RE.match(line)
            if mac:
                nums.append(int(mac.group(1)))
                if not line[mac.end():].strip():
                    problems.append(f"`AC-{mac.group(1)}` tanpa isi")
            elif kl.LIST_ITEM_RE.match(line):
                problems.append(f"butir cakupan tidak kanonik (`- **AC-{{n}}** [BE|FE|BE+FE]: …`): "
                                f"`{line.strip()[:60]}`")
        if len(nums) != len(set(nums)):
            problems.append("nomor AC ganda di `## Cakupan AC`")
        if status == "PASS":
            want = set(kl.source_acs(root, src))
            lost, ghost = sorted(want - set(nums)), sorted(set(nums) - want)
            if lost:
                problems.append("AC tiket sumber tanpa baris cakupan: " + ", ".join(f"AC-{n}" for n in lost))
            if ghost:
                problems.append("AC cakupan tanpa AC di tiket sumber: " + ", ".join(f"AC-{n}" for n in ghost))
        tags = set(kl.kontrak_acs(body).values())
        if nums and not any(t in kl.SISI["BE"] for t in tags):
            problems.append("tidak satu AC pun bertag `BE`/`BE+FE` — kerja satu repo tidak butuh kontrak fullstack")
        if nums and not any(t in kl.SISI["FE"] for t in tags):
            problems.append("tidak satu AC pun bertag `FE`/`BE+FE` — kerja satu repo tidak butuh kontrak fullstack")
    if "Endpoint" in content and be:
        problems += endpoint_problems(root, content["Endpoint"], be)[0]
    return problems


def cmd_check(root: Path, args: argparse.Namespace) -> int:
    rel, text, problems = load(root, args.kontrak)
    if not problems:
        problems = contract_problems(root, rel, text)
    if problems:
        return fail(args.json, problems, kontrak=rel)
    sidik = kl.ticket_seal(text)
    emit(args.json, {"status": "PASS", "kontrak": rel, "sidik": sidik},
         f"{PREFIX} CHECK PASS: {rel}/{kl.CONTRACT_FILE} · sidik {sidik}")
    return 0


# ------------------------------------------------------------------ review / approve / reopen / cancel

def cmd_review(root: Path, args: argparse.Namespace) -> int:
    rel, text, problems = load(root, args.kontrak)
    if problems:
        return fail(args.json, problems, kontrak=rel)
    info = classify(root, rel)
    if info["state"] != "DRAFT":
        return fail(args.json, [f"{rel} {info['state']} — vonis reviewer hanya untuk DRAFT"], kontrak=rel)
    sidik = args.sidik.strip().lower()
    if not SIDIK_RE.match(sidik):
        return fail(args.json, [f"`--sidik {args.sidik}` bukan sidik 16 heksadesimal dari `contract.py check`"])
    now = kl.ticket_seal(text)
    if sidik != now:
        return fail(args.json, [f"reviewer menilai sidik {sidik}, isi sekarang {now} — kontrak berubah sesudah "
                                f"dikirim; jalankan `check` lalu dispatch ulang"], kontrak=rel)
    fm, _ = kl.split_frontmatter(text)
    write(root, rel, kl.set_fields(text, review=f"{args.verdict}@{sidik}",
                                   review_rounds=kl.int_field(fm, "review_rounds") + 1))
    emit(args.json, {"status": "PASS", "kontrak": rel, "verdict": args.verdict, "sidik": sidik},
         f"{PREFIX} REVIEW: {rel} · {args.verdict} @ {sidik}")
    return 0


def cmd_approve(root: Path, args: argparse.Namespace) -> int:
    rel, text, problems = load(root, args.kontrak)
    if problems:
        return fail(args.json, problems, kontrak=rel)
    info = classify(root, rel)
    if info["state"] != "DRAFT":
        return fail(args.json, [f"{rel} {info['state']} — hanya DRAFT yang dapat disetujui"
                                + (" (buka ulang dulu lewat `contract.py reopen`)" if info["state"] == "DRIFT" else "")],
                    kontrak=rel)
    problems = contract_problems(root, rel, text)
    if problems:
        return fail(args.json, ["`check` belum PASS"] + problems, kontrak=rel)
    fm, _ = kl.split_frontmatter(text)
    seal = kl.ticket_seal(text)
    m = REVIEW_RE.match((fm.get("review") or "").strip())
    if not m or m.group(1) != "PASS" or m.group(2) != seal:
        got = fm.get("review") or "-"
        return fail(args.json, [f"vonis `contract-reviewer` PASS atas sidik {seal} belum dicatat (`review: {got}`) — "
                                f"dispatch reviewer lalu `contract.py review`"], kontrak=rel)
    norm = kl.ticket_seal_norm(text)
    new = kl.set_fields(text, status="APPROVED", approved_seal=seal, approved_seal_norm=norm, approved_at=now_stamp(),
                        approvals=kl.int_field(fm, "approvals") + 1)
    if kl.ticket_seal(new) != seal:
        return fail(args.json, ["segel berubah karena penulisan frontmatter — laporkan sebagai bug plugin"])
    write(root, rel, new)
    emit(args.json, {"status": "PASS", "kontrak": rel, "path": f"{rel}/{kl.CONTRACT_FILE}", "approved_seal": seal},
         f"{PREFIX} — APPROVED · {rel}/{kl.CONTRACT_FILE} · segel {seal}")
    return 0


def cmd_reopen(root: Path, args: argparse.Namespace) -> int:
    rel, text, problems = load(root, args.kontrak)
    if problems:
        return fail(args.json, problems, kontrak=rel)
    info = classify(root, rel)
    if info["state"] not in ("APPROVED", "DRIFT"):
        return fail(args.json, [f"{rel} {info['state']} — hanya APPROVED/DRIFT yang dapat dibuka ulang"], kontrak=rel)
    fm, _ = kl.split_frontmatter(text)
    write(root, rel, kl.set_fields(text, status="DRAFT", approved_seal="-", approved_seal_norm="-", approved_at="-",
                                   review="-", reopened=kl.int_field(fm, "reopened") + 1))
    warn = ("tiket turunan yang membawa segel lama menjadi basi — sesudah disetujui ulang, jalankan "
            "`delegate.py check` dan buka ulang tiket turunan lewat `ticket.py reopen` di repo masing-masing")
    emit(args.json, {"status": "PASS", "kontrak": rel, "warnings": [warn] if info["approvals"] else []},
         f"{PREFIX} REOPEN: {rel} → DRAFT" + (f"\n  PERINGATAN: {warn}" if info["approvals"] else ""))
    return 0


def cmd_cancel(root: Path, args: argparse.Namespace) -> int:
    rel, text, problems = load(root, args.kontrak)
    if problems:
        return fail(args.json, problems, kontrak=rel)
    info = classify(root, rel)
    if info["state"] not in OPEN_STATES:
        return fail(args.json, [f"{rel} {info['state']} — hanya DRAFT/APPROVED/DRIFT yang dapat dibatalkan"],
                    kontrak=rel)
    write(root, rel, kl.set_fields(text, status="CANCELLED", cancelled_at=now_stamp()))
    emit(args.json, {"status": "PASS", "kontrak": rel}, f"{PREFIX} CANCEL: {rel} → CANCELLED")
    return 0


# ------------------------------------------------------------------ CLI

def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("state")
    s.add_argument("--all", action="store_true", help="ikut tampilkan kontrak DIBATALKAN")
    subs = [s]
    s = sub.add_parser("new")
    s.add_argument("--slug", required=True)
    s.add_argument("--title", required=True)
    s.add_argument("--ticket", required=True, help="TICKET.md READY relatif root (analyst atau fullstack)")
    s.add_argument("--be", required=True, help="dir repo backend relatif root")
    s.add_argument("--fe", required=True, help="dir repo frontend relatif root")
    subs.append(s)
    for name in ("check", "approve", "reopen", "cancel"):
        s = sub.add_parser(name)
        s.add_argument("--kontrak", required=True)
        subs.append(s)
    s = sub.add_parser("review")
    s.add_argument("--kontrak", required=True)
    s.add_argument("--verdict", required=True, choices=("PASS", "BLOCKED"))
    s.add_argument("--sidik", required=True)
    subs.append(s)
    for s in subs:
        s.add_argument("--root", default=None, help="root multi-repo; default cwd")
        s.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.root or ".").resolve()
    problem = root_problem(root)
    if problem and args.cmd != "state":
        return fail(args.json, [problem])
    if problem:
        emit(args.json, {"status": "PASS", "kontrak": [], "note": problem}, f"{PREFIX} STATE: {problem}")
        return 0
    return {"state": cmd_state, "new": cmd_new, "check": cmd_check, "review": cmd_review, "approve": cmd_approve,
            "reopen": cmd_reopen, "cancel": cmd_cancel}[args.cmd](root, args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
