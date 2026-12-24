"""Pustaka bersama kontrak BE+FE plugin `fullstack` (Langkah 44): segel, frontmatter, seksi, dan cakupan AC.

Kontrak `CONTRACT.md` hidup di `<root>/.fullstack/kontrak/<YYMMDDhhmm>-<slug>/`, tiket fullstack `TICKET.md` di
`<root>/.fullstack/tickets/<YYMMDDhhmm>-<slug>/`. Keduanya tanpa git dan tanpa commit (44 F2).

Segel memakai algoritma `ticket_seal`/`ticket_seal_norm` yang sama persis dengan `precondition_lib.py` plugin
backend dan frontend (44 F4): repo anak memverifikasi salinan kontrak dengan fungsi yang sudah dimilikinya. Test
`tests/fullstack/test_kontrak_44.py` menagih keluarannya sama; ubah bersamaan.

Standard library saja.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

KONTRAK_DIR = ".fullstack/kontrak"
TIKET_DIR = ".fullstack/tickets"
CONTRACT_FILE = "CONTRACT.md"
TICKET_FILE = "TICKET.md"
CONTRACT_KIND = "fullstack-contract"
TICKET_KIND = "fullstack-ticket"
NAME_RE = re.compile(r"^\d{10}-([a-z0-9]+(?:-[a-z0-9]+)*)$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SLUG_MAX = 48
PLACEHOLDER_RE = re.compile(r"<isi\b|\{\{(?:slug|created|title|request|ticket|be|fe)\}\}")
TICKET_AC_RE = re.compile(r"^- \*\*AC-(\d+)\*\*:")
KONTRAK_AC_RE = re.compile(r"^- \*\*AC-(\d+)\*\* \[(BE\+FE|BE|FE)\]:")
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
EVIDENCE_RE = re.compile(r"`([^`\s:]+):(\d+)(?:-(\d+))?`")
ANALYST_TICKET_RE = re.compile(r"analyst/tickets/\d{10}-([a-z0-9]+(?:-[a-z0-9]+)*)/TICKET\.md")
FS_TICKET_RE = re.compile(r"\.fullstack/tickets/\d{10}-([a-z0-9]+(?:-[a-z0-9]+)*)/TICKET\.md")
ELICIT_H2 = re.compile(r"^## +Catatan Elisitasi\s*$")
SISI = {"BE": ("BE", "BE+FE"), "FE": ("FE", "BE+FE")}
_NA = ("", "-")


# ------------------------------------------------------------------ teks & frontmatter

def normalize_text(text: str) -> str:
    return text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")


def read_doc(path: Path) -> Tuple[Optional[str], str]:
    """Isi berkas → `(teks, masalah)`; non-UTF-8 atau tak terbaca menjadi masalah, bukan traceback."""
    try:
        return normalize_text(path.read_bytes().decode("utf-8")), ""
    except UnicodeDecodeError as exc:
        return None, f"{path.name} bukan UTF-8 ({exc.reason} @ byte {exc.start})"
    except OSError as exc:
        return None, f"{path.name} tidak terbaca ({exc.strerror or exc})"


class FrontmatterError(ValueError):
    pass


_FM_KEY = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:(.*)$")


def split_frontmatter(text: str) -> Tuple[Dict[str, str], str]:
    """Frontmatter tingkat atas → `(fields, body)`; pagar rusak atau kunci ganda → `FrontmatterError`."""
    lines = normalize_text(text).split("\n")
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("baris pertama bukan pagar frontmatter `---`")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise FrontmatterError("pagar penutup frontmatter `---` tidak ditemukan")
    fields: Dict[str, str] = {}
    for raw in lines[1:end]:
        if not raw.strip() or raw[:1].isspace() or raw.lstrip().startswith("#"):
            continue
        m = _FM_KEY.match(raw)
        if not m:
            continue
        key, value = m.group(1), m.group(2).strip()
        if key in fields:
            raise FrontmatterError(f"kunci frontmatter `{key}` muncul lebih dari sekali")
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        fields[key] = value
    return fields, "\n".join(lines[end + 1:])


def set_fields(text: str, **fields: Any) -> str:
    """Tulis ulang kunci frontmatter tingkat atas (yang belum ada ditambahkan sebelum pagar penutup)."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("frontmatter tidak ada")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), -1)
    if end < 0:
        raise FrontmatterError("frontmatter tidak tertutup")
    pending = dict(fields)
    for i in range(1, end):
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:", lines[i])
        if m and m.group(1) in pending:
            lines[i] = f"{m.group(1)}: {pending.pop(m.group(1))}"
    lines[end:end] = [f"{k}: {v}" for k, v in pending.items()]
    return "\n".join(lines)


def int_field(fm: Dict[str, Any], key: str) -> int:
    value = str(fm.get(key, "0")).strip() or "0"
    return int(value) if value.isdigit() else 0


def iter_outside_fences(text: str):
    """`(nomor_baris, baris)` di luar blok kode berpagar ``` atau ~~~."""
    fence = ""
    for no, line in enumerate(normalize_text(text).split("\n"), start=1):
        m = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
        if m:
            tok = m.group(1)
            if not fence:
                fence = tok
                continue
            if tok[0] == fence[0] and len(tok) >= len(fence) and not line.strip()[len(tok):].strip():
                fence = ""
                continue
        if not fence:
            yield no, line


def h1_of(body: str) -> str:
    for _, line in iter_outside_fences(body):
        m = re.match(r"^# +(\S.*)$", line)
        if m:
            return m.group(1).strip()
    return ""


def sections_of(body: str) -> List[Tuple[str, List[Tuple[int, str]]]]:
    """`[(judul H2, [(nomor baris badan, baris), …]), …]` di luar fence, berurutan."""
    out: List[Tuple[str, List[Tuple[int, str]]]] = []
    for no, line in iter_outside_fences(body):
        if line.startswith("## "):
            out.append((line[3:].strip(), []))
        elif re.match(r"^# +\S", line):
            continue
        elif out:
            out[-1][1].append((no, line))
    return out


def structure_problems(body: str, wajib: Tuple[str, ...]) -> Tuple[List[str], Dict[str, List[Tuple[int, str]]]]:
    """H1 tunggal, placeholder, seksi H2 persis dan terisi → `(masalah, isi per seksi tanpa baris kosong)`."""
    problems: List[str] = []
    h1 = [l for _, l in iter_outside_fences(body) if re.match(r"^# +\S", l)]
    if len(h1) != 1:
        problems.append(f"dokumen wajib tepat satu H1 judul (ada {len(h1)})")
    holders = [no for no, l in enumerate(body.split("\n"), start=1) if PLACEHOLDER_RE.search(l)]
    if holders:
        problems.append("placeholder templat (`<isi: …>`) belum diganti di baris badan " + ", ".join(map(str, holders)))
    secs = sections_of(body)
    titles = [t for t, _ in secs]
    if titles != list(wajib):
        problems.append("seksi H2 wajib persis dan berurutan: " + " → ".join(wajib)
                        + f" (ada: {' → '.join(titles) or '-'})")
    content = {t: [(no, l) for no, l in lines if l.strip() and not l.strip().startswith("<!--")] for t, lines in secs}
    for title in wajib:
        if title in content and not content[title]:
            problems.append(f"`## {title}` kosong")
    return problems, content


# ------------------------------------------------------------------ segel (salinan precondition_lib)
# Salinan persis `precondition_lib.ticket_seal`/`ticket_seal_norm` backend dan frontend; ditagih sama oleh
# `tests/fullstack/test_kontrak_44.py`. Ubah bersamaan.
TICKET_SEAL_FIELDS = ("type", "priority", "domain_terms")


def ticket_seal(text: str) -> str:
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    head: List[str] = []
    body = lines
    if lines and lines[0].rstrip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].rstrip() == "---"), None)
        if end is not None:
            head = [l.rstrip() for l in lines[1:end]
                    if re.match(r"^(%s)\s*:" % "|".join(TICKET_SEAL_FIELDS), l)]
            body = lines[end + 1:]
    norm = "\n".join(l.rstrip() for l in body).strip("\n")
    return hashlib.sha256(("\n".join(head) + "\n\x00\n" + norm).encode("utf-8")).hexdigest()[:16]


_TICKET_MD_QUOTE = re.compile(r"^((?:[ \t]*>)+)")
_TICKET_MD_TABLE_SEP = re.compile(r"^:?-+:?$")
_TICKET_MD_BULLET = re.compile(r"^[-*+]\s+")
_TICKET_MD_SINGLE_STAR = re.compile(r"(?<!\*)\*(?!\*)")
_TICKET_MD_SPACES = re.compile(r"\s+")


def ticket_norm_md(text: str) -> str:
    out = []
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        m = _TICKET_MD_QUOTE.match(line)
        depth = m.group(1).count(">") if m else 0
        s = (line[m.end():] if m else line).strip()
        if not s:
            continue
        if s.startswith("|") and s.endswith("|") and len(s) > 1:
            cells = [c.strip() for c in s[1:-1].split("|")]
            if all(_TICKET_MD_TABLE_SEP.match(c) for c in cells if c):
                cells = ["---" for _ in cells]
            s = "| " + " | ".join(cells) + " |"
        s = _TICKET_MD_BULLET.sub("- ", s)
        s = _TICKET_MD_SINGLE_STAR.sub("_", s)
        s = _TICKET_MD_SPACES.sub(" ", s)
        out.append(">" * depth + (" " if depth else "") + s)
    return "\n".join(out)


def ticket_seal_norm(text: str) -> str:
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    head: List[str] = []
    body = lines
    if lines and lines[0].rstrip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].rstrip() == "---"), None)
        if end is not None:
            head = [_TICKET_MD_SPACES.sub(" ", l.strip()) for l in lines[1:end]
                    if re.match(r"^(%s)\s*:" % "|".join(TICKET_SEAL_FIELDS), l)]
            body = lines[end + 1:]
    norm = ticket_norm_md("\n".join(body))
    return hashlib.sha256(("\n".join(head) + "\n\x00\n" + norm).encode("utf-8")).hexdigest()[:16]


def seal_matches(text: str, fm: Dict[str, Any]) -> bool:
    """Isi sekarang cocok dengan `approved_seal` (atau `approved_seal_norm`, tahan format)."""
    seal = str(fm.get("approved_seal") or "-").strip()
    norm = str(fm.get("approved_seal_norm") or "-").strip()
    if seal in _NA:
        return False
    return ticket_seal(text) == seal or (norm not in _NA and ticket_seal_norm(text) == norm)


# ------------------------------------------------------------------ path & dir

def rel_dir(root: Path, value: str, base: str, filename: str) -> str:
    """Nilai `--kontrak`/`--ticketdir` (relatif, absolut di bawah root, atau path berkasnya) → dir relatif root."""
    rel = (value or "").strip().replace("\\", "/")
    rel = rel[2:] if rel.startswith("./") else rel
    rel = rel.rstrip("/")
    path = Path(rel)
    if path.is_absolute():
        try:
            rel = path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            return rel
    if rel.endswith("/" + filename):
        rel = rel[: -len(filename) - 1]
    if "/" not in rel and NAME_RE.match(rel):           # nama dir saja
        rel = f"{base}/{rel}"
    return rel


def dir_problem(root: Path, rel: str, base: str, filename: str) -> str:
    head, _, name = rel.rpartition("/")
    if head != base or not NAME_RE.match(name):
        return f"`{rel}` bukan direktori {base}/<YYMMDDhhmm>-<slug>"
    if not (root / rel / filename).is_file():
        return f"`{rel}/{filename}` tidak ada"
    return ""


def list_dirs(root: Path, base: str) -> List[str]:
    d = root / base
    if not d.is_dir():
        return []
    return sorted(f"{base}/{p.name}" for p in d.iterdir() if p.is_dir() and NAME_RE.match(p.name))


# ------------------------------------------------------------------ AC

def ticket_card(text: str) -> str:
    """Kartu tiket: badan sesudah frontmatter sampai sebelum `## Catatan Elisitasi`."""
    try:
        _, body = split_frontmatter(text)
    except FrontmatterError:
        body = normalize_text(text)
    lines = body.split("\n")
    stop = next((no - 1 for no, line in iter_outside_fences(body) if ELICIT_H2.match(line)), len(lines))
    return "\n".join(lines[:stop])


def ticket_ac_lines(text: str) -> Dict[int, str]:
    """`{n: isi}` baris kanonik `- **AC-{n}**: …` kartu tiket."""
    out: Dict[int, str] = {}
    for _, line in iter_outside_fences(ticket_card(text)):
        m = TICKET_AC_RE.match(line)
        if m:
            out.setdefault(int(m.group(1)), line[m.end():].strip())
    return out


def kontrak_acs(body: str) -> Dict[int, str]:
    """`{n: tag}` dari `## Cakupan AC` kontrak (`- **AC-{n}** [BE|FE|BE+FE]: …`)."""
    out: Dict[int, str] = {}
    for title, lines in sections_of(body):
        if title != "Cakupan AC":
            continue
        for _, line in lines:
            m = KONTRAK_AC_RE.match(line)
            if m:
                out.setdefault(int(m.group(1)), m.group(2))
    return out


def acs_for(body: str, sisi: str) -> List[int]:
    return sorted(n for n, tag in kontrak_acs(body).items() if tag in SISI[sisi])


def parse_nums(value: str) -> Tuple[List[int], str]:
    """`"1,3, 4"` → `([1, 3, 4], "")`; galat bila bukan daftar bilangan positif."""
    parts = [p.strip().removeprefix("AC-") for p in (value or "").split(",") if p.strip()]
    if not parts or not all(p.isdigit() and int(p) > 0 for p in parts):
        return [], f"`{value}` bukan daftar nomor AC (mis. `1,2,4`)"
    return sorted({int(p) for p in parts}), ""


# ------------------------------------------------------------------ tiket sumber

def source_verdict(root: Path, rel: str) -> Tuple[str, str]:
    """Tiket sumber kontrak: analyst (`READY` + `elicitation: CLOSED`) atau fullstack (`READY`), bersegel cocok.
    → `(status PASS|FAIL, ringkasan)`."""
    rel = (rel or "").strip()
    if not (ANALYST_TICKET_RE.fullmatch(rel) or FS_TICKET_RE.fullmatch(rel)):
        return "FAIL", (f"`{rel or '-'}` bukan tiket analyst (analyst/tickets/<YYMMDDhhmm>-<slug>/TICKET.md) maupun "
                        f"tiket fullstack ({TIKET_DIR}/<YYMMDDhhmm>-<slug>/TICKET.md)")
    text, problem = read_doc(root / rel)
    if text is None:
        return "FAIL", f"`{rel}`: {problem}" if (root / rel).exists() else f"`{rel}` tidak ada di root"
    try:
        fm, _ = split_frontmatter(text)
    except FrontmatterError as exc:
        return "FAIL", f"`{rel}`: {exc}"
    status = fm.get("status") or "-"
    if status != "READY":
        return "FAIL", f"tiket sumber `{rel}` berstatus `{status}` — wajib `READY`"
    if ANALYST_TICKET_RE.fullmatch(rel) and (fm.get("elicitation") or "-") != "CLOSED":
        return "FAIL", f"tiket analyst `{rel}` belum `elicitation: CLOSED`"
    if not seal_matches(text, fm):
        return "FAIL", f"isi `{rel}` berubah sesudah disetujui (atau READY tanpa segel) — DRIFT"
    return "PASS", f"{rel} READY bersegel"


def source_acs(root: Path, rel: str) -> Dict[int, str]:
    text, _ = read_doc(root / rel)
    return ticket_ac_lines(text) if text else {}


# ------------------------------------------------------------------ bukti lintas repo

def evidence_problem(root: Path, path: str, start: int, end: Optional[int], repos: Tuple[str, ...]) -> str:
    """Bukti `<repo>/<path>:<baris>` relatif root; repo wajib salah satu `repos`. Kosong = sah."""
    if path.startswith("/") or ".." in path.split("/"):
        return f"bukti `{path}:{start}` wajib relatif root multi-repo"
    if not any(path.startswith(r.rstrip("/") + "/") for r in repos if r):
        return f"bukti `{path}:{start}` di luar repo kontrak ({', '.join(r for r in repos if r)})"
    target = root / path
    if not target.is_file():
        return f"bukti `{path}:{start}`: berkas tidak ada"
    try:
        total = len(target.read_bytes().decode("utf-8", "replace").splitlines())
    except OSError as exc:
        return f"bukti `{path}:{start}`: berkas tak terbaca ({exc.strerror or exc})"
    last = end if end is not None else start
    if start < 1 or last < start:
        return f"bukti `{path}:{start}`: rentang baris tidak sah"
    if last > total:
        return f"bukti `{path}:{last}` melewati panjang berkas ({total} baris)"
    return ""


def evidence_lines(lines: List[Tuple[int, str]]) -> List[Tuple[str, int, Optional[int]]]:
    """Bukti berbacktick yang berbentuk path (punya `/` atau titik ekstensi); `host:port` dan sejenisnya dilewati."""
    out = []
    for _, line in lines:
        for p, a, b in EVIDENCE_RE.findall(line):
            if "/" in p or re.search(r"\.[A-Za-z0-9]+$", p):
                out.append((p, int(a), int(b) if b else None))
    return out
