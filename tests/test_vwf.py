"""VWF hook bytes, call sites and glyph sheet."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import vwf  # noqa: E402


def test_hook_matches_source():
    keystone = pytest.importorskip("keystone")
    ks = keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM)
    ref = vwf.REGION_REF
    enc, _ = ks.asm(vwf.HOOK_ASM, ref)
    assert bytes(enc) == vwf.HOOK
    enc, _ = ks.asm(vwf.CONTEST_ASM.replace("PEN", hex(ref + vwf.PEN_REL)), ref + vwf.CONTEST_REL)
    assert bytes(enc) == vwf.CONTEST
    enc, _ = ks.asm(vwf.NAME_ASM, ref + vwf.NAME_REL)
    assert bytes(enc) == vwf.NAME


def test_region_retargets_to_any_base():
    keystone = pytest.importorskip("keystone")
    ks = keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM)
    base = 0x02150C40
    region = vwf.region(base)
    assert len(region) == vwf.REGION_SIZE
    enc, _ = ks.asm(vwf.HOOK_ASM, base)
    assert region[:len(vwf.HOOK)] == bytes(enc)
    enc, _ = ks.asm(vwf.CONTEST_ASM.replace("PEN", hex(base + vwf.PEN_REL)), base + vwf.CONTEST_REL)
    assert region[vwf.CONTEST_REL:vwf.CONTEST_REL + len(vwf.CONTEST)] == bytes(enc)
    enc, _ = ks.asm(vwf.NAME_ASM, base + vwf.NAME_REL)
    assert region[vwf.NAME_REL:vwf.NAME_REL + len(vwf.NAME)] == bytes(enc)


def test_site_patches_branch_to_hooks():
    base = 0x02150C40
    patches = vwf.head_patches(base)
    assert len(patches) == 5
    for off, want, new, _ in patches:
        site = 0x02000000 + off
        dest = {vwf.NAME_SITE: base + vwf.NAME_REL}.get(
            site, base + vwf.CONTEST_REL if site in vwf.CONTEST_SITES else base)
        assert vwf.bl_target(site, new) == dest
        if site in vwf.CONTEST_SITES:
            assert vwf.bl_target(site, want) == 0x02028ECC  # the original call: the wrapper the hook calls


def test_glyph_sheet():
    glyphs = vwf.load()
    adv = vwf.advances()
    assert all(2 <= a <= 6 for a in adv.values())
    for code, rows in glyphs.items():
        assert all(set(r) <= {"#", "."} for r in rows), hex(code)
