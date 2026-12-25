#!/usr/bin/env python3
"""Baris `.prettierignore` untuk dokumen taskdir — dipanggil `frontend:profile` Phase 5 (47 V6).

Penanda `frontenddev/docs/.gitignore` hanya dibaca git; Prettier membaca `.gitignore` dan `.prettierignore` di
direktori kerjanya saja. Tanpa baris ini `prettier --check .` (biasanya bagian `lint`) ikut memeriksa dokumen
taskdir, dan verifikasi penutup merah oleh berkas yang bukan kode.

Vonis satu kata di baris pertama:

- `TIDAK_DIPAKAI` — repo tidak memakai Prettier; tidak ada yang ditulis.
- `ADA`           — `.prettierignore` sudah menutup `frontenddev/docs/` (atau seluruh `frontenddev/`).
- `PERLU`         — belum ada, dan `--write` tidak dipakai.
- `DITULIS`       — `--write`: baris `/frontenddev/docs/` ditambahkan di akhir `.prettierignore` akar repo (berkas
                    dibuat bila belum ada). Pemanggil men-stage berkas itu bersama commit profil.

Exit 0 untuk keempatnya. Zero external dependencies (Python Standard Library only).
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_common"))
from precondition_lib import (  # noqa: E402
    PRETTIER_DOCS_LINE,
    PRETTIER_IGNORE,
    find_repo_root,
    newline_of,
    prettier_ignores_docs,
    uses_prettier,
)
from precondition_lib import cli  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Baris .prettierignore untuk frontenddev/docs/")
    parser.add_argument("--write", action="store_true", help="tambahkan barisnya bila belum ada")
    parser.add_argument("--root", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    root = (Path(args.root) if args.root else find_repo_root()).resolve()
    path = root / PRETTIER_IGNORE
    if not uses_prettier(root):
        verdict = "TIDAK_DIPAKAI"
    elif prettier_ignores_docs(root):
        verdict = "ADA"
    elif not args.write:
        verdict = "PERLU"
    else:
        # Byte apa adanya: isi lama (termasuk gaya akhir barisnya) tidak ditulis ulang, hanya ditambah satu baris.
        data = path.read_bytes() if path.is_file() else b""
        newline = newline_of(path).encode()
        if data and not data.endswith((b"\n", b"\r")):
            data += newline
        path.write_bytes(data + PRETTIER_DOCS_LINE.encode() + newline)
        verdict = "DITULIS"
    detail = {"TIDAK_DIPAKAI": "repo tidak memakai Prettier",
              "ADA": f"`{PRETTIER_IGNORE}` sudah menutup dokumen taskdir",
              "PERLU": f"`{PRETTIER_IGNORE}` belum memuat `{PRETTIER_DOCS_LINE}` (jalankan dengan `--write`)",
              "DITULIS": f"`{PRETTIER_DOCS_LINE}` ditambahkan ke `{PRETTIER_IGNORE}` — stage bersama commit profil"}[verdict]
    print(json.dumps({"status": verdict, "file": PRETTIER_IGNORE, "line": PRETTIER_DOCS_LINE, "detail": detail},
                     ensure_ascii=False, indent=2) if args.json else f"PRETTIER IGNORE: {verdict} — {detail}")
    return 0


if __name__ == "__main__":
    sys.exit(cli(main))
