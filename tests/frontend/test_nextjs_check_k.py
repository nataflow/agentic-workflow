"""Check K `validate_briefs.py` untuk stack `nextjs` (frontend 0.22.0): idiom React, bukan Svelte."""
import pytest

from conftest import PLUGINS, load_module

vb = load_module(PLUGINS / "frontend/skills/plan/scripts/validate_briefs.py", "vb_nextjs_k")


def check_k(tmp_path, stack, files):
    v = vb.BriefValidator("frontenddev/docs/2612150000-x", root=tmp_path)
    v.briefs = [{"name": "brief-01-unit.md", "nn": "01", "locked": False,
                 "fm": {"stack": stack, "files_touched": files}}]
    v._check_k_naming()
    return v.results[-1]


def test_nextjs_dikenal_check_k():
    assert "nextjs" in vb.REACT_STACKS


def test_nextjs_tsx_dan_hook_lolos(tmp_path):
    r = check_k(tmp_path, "nextjs", ["src/app/orders/[id]/page.tsx", "src/features/orders/hooks/useOrderDetailPage.ts",
                                     "src/features/orders/actions/cancel-order.action.ts"])
    assert r["status"] == "PASS", r


@pytest.mark.parametrize("berkas", ["src/features/orders/components/Order.svelte", "src/lib/features/orders/dto/order.dto.ts"])
def test_nextjs_idiom_svelte_ditolak(tmp_path, berkas):
    r = check_k(tmp_path, "nextjs", [berkas])
    assert r["status"] == "FAIL", r
