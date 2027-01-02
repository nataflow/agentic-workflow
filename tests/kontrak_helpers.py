"""Helper test Langkah 44: root multi-repo `wms/{api,frontend}`, tiket analyst READY, kontrak BE+FE, tiket turunan."""
import json
from pathlib import Path

from conftest import PLUGINS, load_module, run_script
from fullstack_helpers import FS_COMMON, repo, run

CONTRACT = FS_COMMON / "contract.py"
DELEGATE = FS_COMMON / "delegate.py"
KL = load_module(FS_COMMON / "kontrak_lib.py", "kontrak_lib_44")
TICKET = {"BE": PLUGINS / "backend" / "skills" / "ticket" / "scripts" / "ticket.py",
          "FE": PLUGINS / "frontend" / "skills" / "ticket" / "scripts" / "ticket.py"}
REPO = {"BE": "wms/api", "FE": "wms/frontend"}

BE_FILES = {"internal/order/handler.go": "package order\n\nfunc List() {}\n\nfunc Get() {}\n",
            "internal/http/router.go": "package http\n\n// r.Get(\"/api/v1/orders\")\n"}
FE_FILES = {"src/lib/api/orders.ts": "export async function fetchOrders() {\n  return [];\n}\n"}


def make_ws(tmp_path: Path) -> Path:
    root = tmp_path / "root"
    repo(root, "wms/api", be="go", files=BE_FILES)
    repo(root, "wms/frontend", fe="sveltekit", source_root="src", files=FE_FILES)
    return root


def analyst_ticket(root: Path, slug: str = "filter-order", acs=("Pengguna memfilter order per status",
                                                                  "Filter tersimpan di URL")) -> str:
    rel = f"analyst/tickets/2612240900-{slug}/TICKET.md"
    lines = "\n".join(f"- **AC-{i}**: {t}" for i, t in enumerate(acs, 1))
    text = ("---\ntype: FEATURE\nstatus: READY\nelicitation: CLOSED\napproved_seal: SEAL\n---\n\n"
            f"# Filter order\n\n## Acceptance Criteria\n\n{lines}\n\n## Catatan Elisitasi\n\n- x\n")
    text = text.replace("SEAL", KL.ticket_seal(text))
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8")
    return rel


def new(ws, ticket, **kw):
    args = ["new", "--slug", kw.get("slug", "filter-order"), "--title", "Filter order per status", "--ticket", ticket,
            "--be", kw.get("be", "wms/api"), "--fe", kw.get("fe", "wms/frontend")]
    return run(CONTRACT, ws, *args)


FILLED = {
    "## Ringkasan\n\n<isi: 2–4 kalimat: kemampuan yang dibuka kontrak ini bagi pengguna, dan pembagian kerja BE/FE.>":
        "## Ringkasan\n\nBE menambah filter status di daftar order; FE menampilkan pilihan filter.",
    "<isi: fakta kode sekarang di kedua repo, tiap butir berbukti `<repo>/<path>:<baris>` dari balikan explorer.>":
        "- Handler daftar order: `wms/api/internal/order/handler.go:3`\n"
        "- Service FE: `wms/frontend/src/lib/api/orders.ts:1-3`",
    "### <isi: METODE /path>": "### GET /api/v1/orders",
    "- **Sifat**: <isi: baru | berubah | tetap>": "- **Sifat**: berubah",
    "- **Status**: <isi: 200 OK; 400 validasi; 404 tidak ditemukan>": "- **Status**: 200 OK; 400 status tak dikenal",
    "| <isi: nama> | <isi: tipe> | <isi: wajib atau opsional> | <isi: arti, contoh, batas> |":
        "| status | string (query) | opsional | `open`, `done` |",
    "<isi: bentuk envelope galat dan kode/pesan yang ditangani FE.>":
        "Envelope `{success,data,error,message}`; 400 → FE menampilkan pesan.",
    "<isi: transisi status, permission, dan validasi lintas-field yang disepakati; tulis `tidak ada` bila memang tidak ada.>":
        "tidak ada",
    "[<isi: BE | FE | BE+FE>]: Pengguna": "[BE+FE]: Pengguna",
    "[<isi: BE | FE | BE+FE>]: Filter": "[FE]: Filter",
}


def fill(ws, rel, extra=None):
    path = ws / rel / "CONTRACT.md"
    text = path.read_text(encoding="utf-8")
    for old, new_ in {**FILLED, **(extra or {})}.items():
        assert old in text, old
        text = text.replace(old, new_)
    path.write_text(text, encoding="utf-8")
    return path


def drafted(ws):
    ticket = analyst_ticket(ws)
    proc, out = new(ws, ticket)
    assert proc.returncode == 0, proc.stdout
    fill(ws, out["kontrak"])
    return out["kontrak"]


def sidik(ws, rel):
    return run(CONTRACT, ws, "check", "--kontrak", rel)[1]["sidik"]


def approved(ws):
    rel = drafted(ws)
    run(CONTRACT, ws, "review", "--kontrak", rel, "--verdict", "PASS", "--sidik", sidik(ws, rel))
    proc, out = run(CONTRACT, ws, "approve", "--kontrak", rel)
    assert proc.returncode == 0, out
    return rel


# ── tiket turunan (mode delegasi `ticket.py new --kontrak`) ───────────────────

CARD = {
    "BE": {
        "<isi: 1–3 kalimat, maksimum 300 karakter: yang berubah, yang tetap, dan dampaknya; bukan pengulangan judul>":
            "Daftar order bisa difilter menurut status.",
        "- <isi: satu fakta kode sekarang per butir, berbukti `path:baris` relatif root repo>":
            "- Handler daftar order di `internal/order/handler.go:3`",
        "- <isi: perubahan yang diminta, menyebut simbol dan berkas sasaran; bukan langkah implementasi>":
            "- `List` menerima query `status` sesuai kontrak",
        "- **AC-1**: <isi: hasil yang bisa diverifikasi dari luar, mis. response, status, data tersimpan>":
            "- **AC-1**: GET /api/v1/orders?status=open hanya mengembalikan order open",
        "<isi: aditif | mengubah | menghapus | tidak ada> — <isi: siapa terdampak; catatan lintas repo bila ada>":
            "aditif — sesuai kontrak fullstack",
    },
    "FE": {
        "<isi: 1–3 kalimat, maksimum 300 karakter: yang berubah, yang tetap, dan dampaknya; bukan pengulangan judul>":
            "Layar order punya pilihan filter status.",
        "- <isi: satu fakta kode sekarang per butir, berbukti `path:baris` relatif root repo>":
            "- Service order di `src/lib/api/orders.ts:1`",
        "- <isi: perubahan yang diminta, menyebut simbol dan berkas sasaran; bukan langkah implementasi>":
            "- `fetchOrders` mengirim `status`; layar order punya pilihan filter",
        "- **AC-1**: <isi: hasil yang bisa diverifikasi dari luar, mis. teks atau state di layar, rute, request terkirim>":
            "- **AC-1**: memilih filter mengirim `status`\n- **AC-2**: filter tersimpan di URL",
        "<isi: tidak ada | tersedia | menunggu backend> — <isi: endpoint dan field yang dipakai atau ditunggu; dari mana "
        "ketersediaannya diketahui>":
            "menunggu backend — `GET /api/v1/orders?status` menurut kontrak fullstack",
    },
}


def tk(ws, side, *args):
    proc = run_script(TICKET[side], *args, "--json", cwd=ws / REPO[side])
    assert "Traceback" not in proc.stderr, proc.stderr
    return proc.returncode, json.loads(proc.stdout)


def child(ws, side, kontrak, induk, approve=True, slug="filter-order"):
    """Tiket turunan sisi `side`; `approve` → READY. Mengembalikan ticketdir relatif repo."""
    code, out = tk(ws, side, "new", "--slug", slug, "--title", f"Filter order {side}", "--request", "kontrak",
                   "--kontrak", str(ws / kontrak / "CONTRACT.md"), "--induk-ac", induk)
    assert code == 0, out
    td = out["ticketdir"]
    path = ws / REPO[side] / td / "TICKET.md"
    text = path.read_text(encoding="utf-8")
    for old, new_ in CARD[side].items():
        assert old in text, old
        text = text.replace(old, new_)
    path.write_text(text, encoding="utf-8")
    if approve:
        code, out = tk(ws, side, "approve", "--ticketdir", td)
        assert code == 0, out
    return td
