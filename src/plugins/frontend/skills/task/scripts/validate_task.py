#!/usr/bin/env python3
"""TASK.md Self-test Validator.

Memvonis butir mekanis Self-test Akar (`templates/task-template.md` bagian 2):
1 struktur & frontmatter (termasuk pasangan `lane`/`sections`), 2 penomoran
`SC-{n}`, 3 alat ukur sah, 4 bukti `file:baris`, 6 Out of Scope bersuara,
7 nol placeholder & temuan terpikul, 9 ledger `## Chain` sesuai jadwal sections.
Butir 5 (ambang terukur) dan 8 (kecukupan akar) menuntut penilaian dan tetap
milik model.

Zero external dependencies (Python Standard Library only). Satu impor
intra-plugin: `skills/_common/precondition_lib.py`, di-bootstrap relatif
terhadap berkas ini.
"""

import argparse
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_common"))
# Path absolut dicetak apa adanya: variabel root plugin tidak tersedia di shell tool Bash.
CHAIN_PY = Path(__file__).resolve().parents[2] / "_common" / "chain.py"
from precondition_lib import (  # noqa: E402
    UNDECODABLE_ACTION,
    undecodable,
    FrontmatterError,
    emit_rules,
    expected_rows,
    find_repo_root,
    inside_root,
    fenced_mask,
    format_report,
    lane_sections_problem,
    normalize_taskdir,
    outside_fences,
    parse_sections,
    read_chain,
    report_json,
    find_placeholders,
    split_frontmatter,
    ticket_carry_problems,
)
from precondition_lib import cli  # noqa: E402

HEADINGS = ("## Description", "## Success Criteria", "## Out of Scope", "## Chain")
# `## Riwayat Rantai` ditulis `chain.py` sesudah akar dikunci (Langkah 24); sah hanya di ujung, sesudah `## Chain`.
HISTORY_HEADING = "## Riwayat Rantai"
SC_LINE = re.compile(r"^- \[[ xX]\] \*\*SC-(\d+)\*\*:(.*)$")
# Alat ukur beserta objeknya (12 J38): `— verifikasi: test` saja tidak menunjuk apa pun yang dapat dijalankan.
MEASURE = re.compile(r"— verifikasi:\s*(?:(?:tests?|diff|typecheck|lint|build)\b\s*\S|qa\s+manual\s*:\s*\S)",
                     re.IGNORECASE)
SC_TOKEN = re.compile(r"\bSC-\d+\b")
FORBIDDEN_MEASURE = re.compile(r"review manual|dinilai layak|terlihat bagus", re.IGNORECASE)
DOWNSTREAM_DOCS = re.compile(r"\b(FLOW|UI|CONTRACT)\.md\b")
FILE_REF = re.compile(r"`([\w@./+-]+\.[A-Za-z0-9]+):(\d+)(?:-\d+)?`")
OOS_LINE = re.compile(r"^- .+ — .+$")
GUGUR = re.compile(r"—\s*gugur:")  # sama dengan precondition_lib.success_criteria
MAX_ACTIVE_SC = 7


class TaskValidator:
    def __init__(self, taskdir: str, root: Optional[Path] = None, amend: bool = False):
        self.amend = amend
        self.root = (root or find_repo_root()).resolve()
        self.taskdir_rel = normalize_taskdir(taskdir)
        self.path = self.root / self.taskdir_rel / "TASK.md"
        self.results: List[Dict[str, Any]] = []

    def _add(self, cid: int, name: str, ok: bool, summary: str, action: str = "") -> None:
        self.results.append({"id": cid, "name": name, "status": "PASS" if ok else "FAIL",
                             "summary": summary, "action": "" if ok else action})

    def run_all(self) -> bool:
        if not self.path.is_file():
            self._add(1, "TASK.md terbaca", False, f"`{self.path}` tidak ada",
                      "Tulis TASK.md lebih dulu (Phase 4 butir 2).")
            return False
        text = self.path.read_text(encoding="utf-8")
        try:
            self.fm, self.body = split_frontmatter(text, strict=True)
        except FrontmatterError as exc:            # pagar tak lengkap, kunci ganda (12 J31)
            self._add(1, "Struktur & frontmatter", False, f"frontmatter: {exc}",
                      "Tulis frontmatter persis bagian 1 template; tiap kunci tepat sekali.")
            return False
        self.sections = self._split_sections()
        self._check_1_structure()
        self._check_2_numbering()
        self._check_3_measure()
        self._check_4_evidence()
        self._check_6_out_of_scope()
        self._check_7_placeholder_findings(text)
        self._check_9_chain(text)
        return all(r["status"] == "PASS" for r in self.results)

    def _split_sections(self) -> Dict[str, List[str]]:
        sections: Dict[str, List[str]] = {}
        current = None
        lines = self.body.splitlines()
        for line, fenced in zip(lines, fenced_mask(lines)):
            if line.startswith("## ") and not fenced:
                current = line.strip()
                sections[current] = []
            elif current:
                sections[current].append(line)
        return sections

    def _sc_lines(self) -> List[re.Match]:
        lines = self.sections.get("## Success Criteria", [])
        return [m for m in (SC_LINE.match(l.strip()) for l in lines) if m]

    def _sc_malformed(self) -> List[str]:
        """Baris `## Success Criteria` yang menyebut `SC-{n}` tetapi tidak berpola butir SC (12 J25).

        Pembaca hilir (`validate_doc`, `validate_briefs`, `validate_review`) hanya mengenal pola itu; baris
        lain hilang diam-diam dari rantai.
        """
        lines = self.sections.get("## Success Criteria", [])
        return [l.strip() for l, fenced in zip(lines, fenced_mask(lines))
                if not fenced and SC_TOKEN.search(l) and not SC_LINE.match(l.strip())]

    def _check_1_structure(self) -> None:
        errors = []
        if self.fm.get("status") != "ACTIVE":
            errors.append(f"status `{self.fm.get('status', '')}` bukan ACTIVE")
        problem = lane_sections_problem(str(self.fm.get("lane", "")),
                                        parse_sections(self.fm.get("sections", "")))
        if problem:
            errors.append(problem)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(self.fm.get("created", ""))):
            errors.append("created bukan YYYY-MM-DD")
        code = outside_fences(self.body.splitlines())
        h1 = [l for l in code if l.startswith("# ")]
        if len(h1) != 1:
            errors.append(f"{len(h1)} H1, wajib tepat satu")
        h2 = [l.strip() for l in code if l.startswith("## ")]
        if tuple(h2) not in (HEADINGS, HEADINGS + (HISTORY_HEADING,)):
            errors.append(f"heading {h2} bukan {list(HEADINGS)} (+ `{HISTORY_HEADING}` tulisan `chain.py`)")
        self._add(1, "Struktur & frontmatter", not errors, "; ".join(errors) or "lolos",
                  "Ikuti bagian 1 template persis.")

    def _check_2_numbering(self) -> None:
        lines = self._sc_lines()
        nums = [int(m.group(1)) for m in lines]
        dropped = [f"SC-{m.group(1)}" for m in lines if GUGUR.search(m.group(2))]
        active = len(nums) - len(dropped)
        errors = []
        if nums != list(range(1, len(nums) + 1)):
            errors.append(f"SC {nums} tidak berurutan dari SC-1")
        if not 1 <= active <= MAX_ACTIVE_SC:
            errors.append(f"{active} SC aktif, sah 1–{MAX_ACTIVE_SC}")
        if dropped and not self.amend:
            errors.append(f"SC gugur {dropped} hanya sah pada amandemen akar (`--amend`)")
        malformed = self._sc_malformed()
        if malformed:
            errors.append("baris SC tak berpola `- [ ] **SC-{n}**: …` (hilang dari rantai): "
                          + " | ".join(m[:60] for m in malformed[:3]))
        summary = "; ".join(errors) or (f"SC {nums}" + (f" ({active} aktif, gugur: {', '.join(dropped)})"
                                                         if dropped else ""))
        self._add(2, "Penomoran SC-{n}", not errors, summary if nums else "nol butir SC",
                  f"Nomori berurutan dari SC-1 tanpa lompatan atau ganda; 1–{MAX_ACTIVE_SC} SC aktif "
                  "(SC gugur `~~…~~ — gugur:` tetap bernomor dan tidak dihitung).")

    def _check_3_measure(self) -> None:
        bad = []
        for m in self._sc_lines():
            rest = m.group(2)
            _, _, measure = rest.partition("— verifikasi:")
            if (not MEASURE.search(rest) or FORBIDDEN_MEASURE.search(rest)
                    or DOWNSTREAM_DOCS.search(measure)):
                bad.append(f"SC-{m.group(1)}")
        self._add(3, "Alat ukur sah", not bad and bool(self._sc_lines()),
                  f"gagal: {', '.join(bad)}" if bad else "lolos",
                  "Pakai `— verifikasi:` + test | diff | typecheck | lint | build | QA manual:, "
                  "tanpa menunjuk FLOW/UI/CONTRACT.")

    def _check_4_evidence(self) -> None:
        desc = "\n".join(self.sections.get("## Description", []))
        refs = FILE_REF.findall(desc)
        dangling = []
        for path, line in refs:
            f = self.root / path
            if not inside_root(self.root, path):
                dangling.append(f"{path}:{line} (di luar root repo)")
                continue
            if not f.is_file():
                dangling.append(f"{path}:{line} (berkas tidak ada)")
                continue
            try:
                count = len(f.read_text(encoding="utf-8", errors="replace").splitlines())
            except OSError:
                count = 0
            if not 1 <= int(line) <= count:
                dangling.append(f"{path}:{line} (di luar {count} baris)")
        ok = bool(refs) and not dangling
        summary = ("nol rujukan `file:baris`" if not refs
                   else f"menggantung: {', '.join(dangling)}" if dangling
                   else f"{len(refs)} rujukan valid")
        self._add(4, "Bukti berpaut kode", ok, summary,
                  "Sebut minimal satu `path:baris` relatif root repo yang benar-benar ada.")

    def _check_6_out_of_scope(self) -> None:
        items = [l.strip() for l in self.sections.get("## Out of Scope", []) if l.strip().startswith("- ")]
        bad = [i for i in items if not OOS_LINE.match(i)]
        ok = bool(items) and not bad
        self._add(6, "Out of Scope bersuara", ok,
                  "kosong" if not items else (f"{len(bad)} butir tanpa alasan" if bad else f"{len(items)} butir"),
                  "Tulis minimal satu `- <yang tidak dikerjakan> — <alasan>`.")

    def _check_7_placeholder_findings(self, text: str) -> None:
        errors = []
        head = text.split("\n## Chain", 1)[0]
        hits = sorted({h for line in head.splitlines() for h in find_placeholders(line)})
        if hits:
            errors.append("placeholder: " + ", ".join(hits[:5]))
        source = self.fm.get("finding_source")
        findings = self.fm.get("findings")
        if isinstance(findings, str):
            findings = [findings] if findings else []
        if source or findings:
            if not source or not findings:
                errors.append("finding_source dan findings wajib hadir berpasangan")
            for fid in findings or []:
                owners = [m for m in self._sc_lines() if re.search(rf"\b{re.escape(fid)}\b", m.group(2))]
                if len(owners) != 1:
                    errors.append(f"{fid} dipikul {len(owners)} butir, wajib tepat satu")
                elif "Status: FIXED" not in owners[0].group(2):
                    errors.append(f"SC pemikul {fid} tanpa `> Status: FIXED`")
        ticket = self.fm.get("ticket_source")
        if ticket:
            carried = "\n".join(m.group(2) for m in self._sc_lines() if not GUGUR.search(m.group(2)))
            errors += ticket_carry_problems(self.root, ticket, carried,
                                            "\n".join(self.sections.get("## Out of Scope", [])))
        self._add(7, "Nol placeholder & temuan terpikul", not errors,
                  "; ".join(errors) or "lolos",
                  "Hapus sisa placeholder; tiap ID temuan dipikul tepat satu SC ber-`> Status: FIXED`; "
                  "tiap `AC-{n}` tiket muncul sebagai `TAC-{n}` di SC aktif atau `## Out of Scope`.")

    def _check_9_chain(self, text: str) -> None:
        entries = read_chain(text)
        expected = expected_rows(parse_sections(self.fm.get("sections", "")))
        present = [e["row"] for e in entries]
        errors = []
        if present != expected:
            errors.append(f"baris ledger {present} ≠ jadwal sections {expected}")
        ticked = [e["row"] for e in entries if e["mark"] != " "]
        if ticked and not self.amend:
            errors.append(f"akar baru tidak boleh bercentang: {ticked}")
        self._add(9, "Ledger ## Chain", not errors, "; ".join(errors) or f"{len(present)} hop `[ ]`",
                  f"Tulis ledger lewat `python3 {CHAIN_PY} init --taskdir <taskdir>`; "
                  "dilarang mengetik baris ledger dengan tangan.")

    def format_text(self) -> str:
        return format_report("TASK.md", self.results, kind="TASK VALIDATION")

    def to_json(self) -> str:
        return report_json(self.results, root=str(self.root), taskdir=self.taskdir_rel)


SC_FORMAT = "- [ ] **SC-{n}**: <hasil terukur> — verifikasi: <alat ukur>"
MEASURE_TOOLS = ("test <objek>", "diff <objek>", "typecheck <objek>", "lint <objek>", "build <objek>",
                 "QA manual: <langkah>")


def rules() -> List[Tuple[str, str]]:
    """Aturan akar yang paling sering dicari penulis `TASK.md`, dari konstanta skrip ini (47 V13)."""
    return [
        ("1", "heading wajib, urut: " + " · ".join(f"`{h}`" for h in HEADINGS)
              + f"; `{HISTORY_HEADING}` hanya ditulis `chain.py`, sesudah `## Chain`"),
        ("2", f"butir SC: `{SC_FORMAT}`, bernomor urut dari `SC-1` tanpa lompatan, 1–{MAX_ACTIVE_SC} butir aktif; "
              "butir gugur (`~~…~~ — gugur: <alasan>`) hanya sah pada amandemen akar, tetap bernomor, tidak dihitung"),
        ("3", "alat ukur beserta objeknya: " + " | ".join(f"`{t}`" for t in MEASURE_TOOLS)
              + "; dilarang `review manual`, `dinilai layak`, `terlihat bagus`, dan menunjuk "
                "`FLOW.md`/`UI.md`/`CONTRACT.md` (dokumen hilir belum ada)"),
        ("4", "`## Description` menyebut minimal satu `path:baris` relatif root repo yang benar-benar ada"),
        ("6", "butir `## Out of Scope`: `- <hal> — <alasan atau pemiliknya>`, minimal satu"),
        ("7", "akar dari temuan (`finding_source` + `findings`, wajib berpasangan): tiap ID temuan disebut tepat satu "
              "butir SC yang memuat `> Status: FIXED`. Satu butir SC boleh memikul beberapa ID temuan yang diperbaiki "
              f"sebagai satu paket kerja, jadi {MAX_ACTIVE_SC} butir aktif bukan batas jumlah temuan"),
        ("7", "akar dari tiket (`ticket_source`): tiap `AC-{n}` tiket muncul sebagai `TAC-{n}` di SC aktif atau "
              "`## Out of Scope`"),
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="TASK.md self-test validator")
    parser.add_argument("--rules", action="store_true",
                        help="cetak tabel aturan dari konstanta skrip lalu keluar (tanpa --taskdir)")
    parser.add_argument("--taskdir", default=None, help="path taskdir relatif root repo")
    parser.add_argument("--root", default=None, help="root repo target")
    parser.add_argument("--amend", action="store_true",
                        help="amandemen akar oleh lead: ledger boleh bercentang")
    parser.add_argument("--json", action="store_true", help="keluaran JSON")
    args = parser.parse_args()
    if args.rules:
        emit_rules("validate_task.py", rules(), args.json)
        sys.exit(0)
    if not args.taskdir:
        parser.error("--taskdir wajib (kecuali bersama --rules)")

    v = TaskValidator(args.taskdir, Path(args.root) if args.root else None, args.amend)
    try:
        ok = v.run_all()
    except UnicodeDecodeError as exc:
        ok = False
        v._add(1, "TASK.md terbaca", False, undecodable(v.path.parent, exc), UNDECODABLE_ACTION)
    print(v.to_json() if args.json else v.format_text())
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    sys.exit(cli(main))
