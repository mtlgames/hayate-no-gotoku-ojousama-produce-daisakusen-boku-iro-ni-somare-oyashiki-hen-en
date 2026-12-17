"""gfx.py with the credits roll's real map -> tile bank pairing (run it instead of tools/gfx.py for the credits group):

  python -X utf8 tools/gfx_credits.py import --group credits

The Bg/end_bg3*.NSCR maps do not draw with the NCGR of the same name. Each map was matched to the bank it draws with
by rendering it against every end_bg3 bank and comparing with the retail credits roll captured in
work/qa/credits_roll (frames 2 s apart): all pairs below reproduce a roll screen pixel for pixel (a few pages
the roll never shows were paired by tile budget and a clean render). tools/gfx.py itself only knows four of these
aliases, and four of them (b_l, d2_r, e_l, and the own-bank guess for d_l..n_l) are wrong there, so `tools/gfx.py import`
rejects the credits PNGs until CREDITS_ALIASES / CREDITS_FOREIGN are merged into gfx.borrowed_bank / gfx.FOREIGN_MAPS.
This file patches them in at run time; build.py needs the same patch (see the report).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx  # noqa: E402

# map NSCR with no NCGR of its own -> the bank whose tiles it draws with
CREDITS_ALIASES = {
    "end_bg3a2_l": "end_bg3a_l", "end_bg3b_l": "end_bg3a_l", "end_bg3d2_r": "end_bg3b2_r", "end_bg3e_l": "end_bg3d_l",
    "end_bg3l_r": "end_bg3d_r", "end_bg3m_r": "end_bg3e_r", "end_bg3n_r": "end_bg3j_l",
    "end_bg3p_l": "end_bg3j_l", "end_bg3p_r": "end_bg3f_r", "end_bg3q_l": "end_bg3k_l", "end_bg3q_r": "end_bg3f_r",
    "end_bg3r_l": "end_bg3k_l", "end_bg3r_r": "end_bg3g_r", "end_bg3s_l": "end_bg3l_l", "end_bg3s_r": "end_bg3g_r",
    "end_bg3t_l": "end_bg3l_l", "end_bg3t_r": "end_bg3h_r", "end_bg3u_l": "end_bg3m_l", "end_bg3u_r": "end_bg3h_r",
    "end_bg3v_l": "end_bg3m_l", "end_bg3v_r": "end_bg3i_r", "end_bg3w_l": "end_bg3n_l", "end_bg3w_r": "end_bg3k_r",
}
# maps that have an NCGR of their own but draw with another bank (their own "m" view is garbage)
CREDITS_FOREIGN = {
    "Bg/end_bg3d_l": "Bg/end_bg3c_l", "Bg/end_bg3d_r": "Bg/end_bg3a_r", "Bg/end_bg3e_r": "Bg/end_bg3a_r",
    "Bg/end_bg3f_l": "Bg/end_bg3d_l", "Bg/end_bg3g_l": "Bg/end_bg3f_l", "Bg/end_bg3g_r": "Bg/end_bg3c_r",
    "Bg/end_bg3h_l": "Bg/end_bg3c_r", "Bg/end_bg3h_r": "Bg/end_bg3c_r", "Bg/end_bg3i_l": "Bg/end_bg3g_l",
    "Bg/end_bg3i_r": "Bg/end_bg3j_r", "Bg/end_bg3j_l": "Bg/end_bg3g_l", "Bg/end_bg3j_r": "Bg/end_bg3d_r",
    "Bg/end_bg3k_l": "Bg/end_bg3h_l", "Bg/end_bg3l_l": "Bg/end_bg3h_l", "Bg/end_bg3m_l": "Bg/end_bg3i_l",
    "Bg/end_bg3n_l": "Bg/end_bg3i_l",
}


def fix_palettes(files, group, images):
    """A map entry has one palette per 8x8 cell. Lettering the cell wasn't drawn in (u_r has blank cells on palette 10)
    must use the cell's palette or the import refuses it: repaint inked pixels with the cell's retail palette."""
    out = gfx.OUT / group
    for vfull, img in images.items():
        key, vid = gfx.split_id(vfull)
        retail = gfx.View(files, key, vid).image().load()
        px = img.load()
        W, H = img.size
        for by in range(0, H, 8):
            for bx in range(0, W, 8):
                pals = {retail[x, y] >> 4 for y in range(by, by + 8) for x in range(bx, bx + 8) if retail[x, y] & 15}
                if len(pals) != 1:
                    continue
                pal = pals.pop()
                for y in range(by, by + 8):
                    for x in range(bx, bx + 8):
                        v = px[x, y]
                        if v & 15 and v >> 4 != pal:
                            px[x, y] = pal * 16 + (v & 15)
        img.save(out / gfx.png_name(vfull))


def patch():
    orig_render = gfx.render

    def render(files, group, out_dir=None):
        images = orig_render(files, group, out_dir)
        if group == "credits":
            fix_palettes(files, group, images)
        return images

    gfx.render = render

    # The roll's `pixel` rows are drawn with the game's own glyphs: Silkscreen had to be condensed to fit the longer
    # names, which drops one-pixel strokes. latin9 fits every row unscaled.
    orig_mask = gfx.text_mask

    def text_mask(text, spec, xscale=1.0, track=None):
        if spec == "pixel":
            return orig_mask(text, "latin9")
        return orig_mask(text, spec, xscale, track)

    gfx.text_mask = text_mask
    orig = gfx.borrowed_bank

    def borrowed_bank(map_key):
        name = map_key.split("/")[-1]
        if name in CREDITS_ALIASES:
            return "Bg/" + CREDITS_ALIASES[name]
        return orig(map_key)

    gfx.borrowed_bank = borrowed_bank
    gfx.FOREIGN_MAPS.update(CREDITS_FOREIGN)


if __name__ == "__main__":
    patch()
    gfx.main()
