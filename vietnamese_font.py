#!/usr/bin/env python3
"""Vietnamese bitmap font generator and patcher for Nikon D7000 v1.05 (b750105a.bin)."""

from __future__ import annotations

import pathlib
import struct
from PIL import Image, ImageDraw

BASE_VA = 0x40000
FONT_TABLE_OFF = 0x34E54C
WPTR_TABLE_OFF = 0x34F45C

# Page 2 (Latin Extended) and Page 3 (Cyrillic) descriptors in b750105a.bin
PAGE2_DESC_OFF = FONT_TABLE_OFF + 2 * 16   # 0x34E56C
PAGE3_DESC_OFF = FONT_TABLE_OFF + 3 * 16   # 0x34E57C
PAGE2_WPTR_OFF = WPTR_TABLE_OFF + 2 * 4    # 0x34F464
PAGE3_WPTR_OFF = WPTR_TABLE_OFF + 3 * 4    # 0x34F468

# 26 Vietnamese characters already present natively in Page 0x02
NATIVE_PAGE2_VI = {
    "À": (0x87, 0x02), "Á": (0x88, 0x02), "Â": (0x89, 0x02), "Ã": (0x8A, 0x02),
    "È": (0x8F, 0x02), "É": (0x90, 0x02), "Í": (0x91, 0x02),
    "Ó": (0x92, 0x02), "Õ": (0x93, 0x02), "Ú": (0x96, 0x02),
    "à": (0x99, 0x02), "á": (0x9A, 0x02), "â": (0x9B, 0x02), "ã": (0x9C, 0x02),
    "è": (0xA1, 0x02), "é": (0xA2, 0x02), "ê": (0xA3, 0x02),
    "ì": (0xA5, 0x02), "í": (0xA6, 0x02),
    "ò": (0xA9, 0x02), "ó": (0xAA, 0x02), "ô": (0xAB, 0x02), "õ": (0xAC, 0x02),
    "ù": (0xAF, 0x02), "ú": (0xB0, 0x02), "ý": (0xB2, 0x02),
}

# 47 new slots in Page 0x02 (0xD1..0xFF) + 61 new slots in Page 0x03 (0xBE..0xFA) = 108 glyphs
NEW_VI_CHARS = [
    # Lowercase (51 chars) -> Page 0x02 (0xD1..0xFF = 47) + first 4 of Page 0x03
    "ả", "ạ",
    "ă", "ằ", "ắ", "ẳ", "ẵ", "ặ",
    "ầ", "ấ", "ẩ", "ẫ", "ậ",
    "đ",
    "ẻ", "ẽ", "ẹ",
    "ề", "ế", "ể", "ễ", "ệ",
    "ỉ", "ĩ", "ị",
    "ỏ", "ọ",
    "ồ", "ố", "ổ", "ỗ", "ộ",
    "ơ", "ờ", "ớ", "ở", "ỡ", "ợ",
    "ủ", "ũ", "ụ",
    "ư", "ừ", "ứ", "ử", "ữ", "ự",
    # Page 0x03 starts here (0xBE..0xFA)
    "ỳ", "ỷ", "ỹ", "ỵ",
    # Uppercase (57 chars)
    "Ả", "Ạ",
    "Ă", "Ằ", "Ắ", "Ẳ", "Ẵ", "Ặ",
    "Ầ", "Ấ", "Ẩ", "Ẫ", "Ậ",
    "Đ",
    "Ẻ", "Ẽ", "Ẹ",
    "Ê", "Ề", "Ế", "Ể", "Ễ", "Ệ",
    "Ì", "Ỉ", "Ĩ", "Ị",
    "Ò", "Ỏ", "Ọ",
    "Ô", "Ồ", "Ố", "Ổ", "Ỗ", "Ộ",
    "Ơ", "Ờ", "Ớ", "Ở", "Ỡ", "Ợ",
    "Ù", "Ủ", "Ũ", "Ụ",
    "Ư", "Ừ", "Ứ", "Ử", "Ữ", "Ự",
    "Ỳ", "Ý", "Ỷ", "Ỹ", "Ỵ",
]

assert len(NEW_VI_CHARS) == 108

VI_CHAR_MAP: dict[str, tuple[int, int]] = dict(NATIVE_PAGE2_VI)
for _i, _ch in enumerate(NEW_VI_CHARS):
    if _i < 47:
        VI_CHAR_MAP[_ch] = (0xD1 + _i, 0x02)
    else:
        VI_CHAR_MAP[_ch] = (0xBE + (_i - 47), 0x03)


def encode_vi_text(text: str) -> bytes:
    """Encode a Vietnamese Unicode string into Nikon D7000 firmware bytes."""
    out = bytearray()
    for ch in text:
        if ch == "\n":
            out.append(0x0A)
        elif 0x20 <= ord(ch) <= 0x7E:
            out.append(ord(ch))
        elif ch in VI_CHAR_MAP:
            b0, b1 = VI_CHAR_MAP[ch]
            out.append(b0)
            out.append(b1)
        else:
            raise ValueError(f"Unsupported character {ch!r} (U+{ord(ch):04X}) in {text!r}")
    return bytes(out)


def _unpack_glyph(raw_bytes: bytes, w: int, h: int = 36) -> list[list[int]]:
    stride = (w + 7) // 8
    grid = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            byte_val = raw_bytes[y * stride + (x >> 3)]
            if (byte_val >> (7 - (x & 7))) & 1:
                grid[y][x] = 1
    return grid


def _pack_glyph(grid: list[list[int]], w: int, h: int = 36) -> bytes:
    stride = (w + 7) // 8
    out = bytearray(stride * h)
    for y in range(h):
        for x in range(w):
            if grid[y][x]:
                out[y * stride + (x >> 3)] |= 1 << (7 - (x & 7))
    return bytes(out)


def _read_page_glyphs(fw: bytes, page_idx: int, count: int) -> tuple[list[int], list[bytes]]:
    desc_off = FONT_TABLE_OFF + page_idx * 16
    _, h, _, _, _, _, _, flg = fw[desc_off : desc_off + 8]
    assert h == 36 and flg == 0x80
    ram_va, idx_va = struct.unpack(">II", fw[desc_off + 8 : desc_off + 16])
    wptr_va = struct.unpack(">I", fw[WPTR_TABLE_OFF + page_idx * 4 : WPTR_TABLE_OFF + page_idx * 4 + 4])[0]
    floc = ram_va - BASE_VA
    iloc = idx_va - BASE_VA
    wloc = wptr_va - BASE_VA

    widths = list(fw[wloc : wloc + count])
    offs = list(struct.unpack(f">{count}H", fw[iloc : iloc + count * 2]))
    glyphs: list[bytes] = []
    for i in range(count):
        stride = (widths[i] + 7) // 8
        start = floc + offs[i]
        end = start + stride * 36
        glyphs.append(fw[start:end])
    return widths, glyphs


def _read_ascii_glyphs(fw: bytes) -> list[tuple[int, list[list[int]]]]:
    desc_off = FONT_TABLE_OFF + 243 * 16
    ram_va, idx_va = struct.unpack(">II", fw[desc_off + 8 : desc_off + 16])
    floc = ram_va - BASE_VA
    iloc = idx_va - BASE_VA
    # 95 ASCII glyphs (0x20..0x7E); end of [243] is 0x4b8be4
    offs = list(struct.unpack(">95H", fw[iloc : iloc + 190])) + [0x4B8BE4 - floc]
    res = []
    for i in range(95):
        gb = fw[floc + offs[i] : floc + offs[i + 1]]
        st = len(gb) // 36
        w = st * 8
        res.append((w, _unpack_glyph(gb, w, 36)))
    return res


def _crop_rows(grid: list[list[int]], y0: int, y1: int) -> list[list[int]]:
    return [row[:] for row in grid[y0 : y1 + 1]]


def _resize_grid_y(rows: list[list[int]], new_h: int) -> list[list[int]]:
    src_h = len(rows)
    w = len(rows[0]) if rows else 0
    out = [[0] * w for _ in range(new_h)]
    for ny in range(new_h):
        sy = min(src_h - 1, int(round(ny * (src_h - 1) / max(1, new_h - 1))))
        out[ny] = rows[sy][:]
    return out


def _trim_x(rows: list[list[int]]) -> tuple[int, int, list[list[int]]]:
    h = len(rows)
    w = len(rows[0]) if h else 0
    xs = [x for y in range(h) for x in range(w) if rows[y][x]]
    if not xs:
        return 0, 0, [[]]
    x0, x1 = min(xs), max(xs)
    return x0, x1, [row[x0 : x1 + 1] for row in rows]


def _blit(dst: list[list[int]], src: list[list[int]], dx: int, dy: int) -> None:
    dh = len(dst)
    dw = len(dst[0]) if dh else 0
    for sy, row in enumerate(src):
        ty = dy + sy
        if 0 <= ty < dh:
            for sx, val in enumerate(row):
                tx = dx + sx
                if val and 0 <= tx < dw:
                    dst[ty][tx] = 1


def _pattern(lines: list[str]) -> list[list[int]]:
    return [[1 if c == "#" else 0 for c in line] for line in lines]


# Crisp 3px-stroke diacritic patterns matching Nikon D7000 font geometry
MARK_HOOK_FULL = _pattern([
    "..#####..",
    ".#######.",
    ".##...###",
    "......###",
    ".....###.",
    "....###..",
    "....##...",
])

MARK_HOOK_COMPACT = _pattern([
    ".####..",
    "######.",
    "....##.",
    "...##..",
    "..##...",
])

MARK_CIRCUMFLEX_COMPACT = _pattern([
    "...###...",
    "..#####..",
    ".###.###.",
    "###...###",
])

MARK_BREVE_COMPACT = _pattern([
    "##.....##",
    "###...###",
    ".#######.",
    "..#####..",
])

MARK_ACUTE_COMPACT = _pattern([
    "..####",
    ".####.",
    "####..",
    "###...",
])

MARK_GRAVE_COMPACT = _pattern([
    "####..",
    ".####.",
    "..####",
    "...###",
])

MARK_TILDE_COMPACT = _pattern([
    ".###..##.",
    "########.",
    "###..###.",
])

MARK_DOT = _pattern([
    ".##.",
    "####",
    "####",
    ".##.",
])

MARK_DOT_3H = _pattern([
    ".##.",
    "####",
    ".##.",
])

HORN_SMALL = _pattern([
    "...####",
    "..#####",
    ".####.#",
    "####...",
    "###....",
])

HORN_CAP = _pattern([
    "...####",
    "..#####",
    ".####.#",
    "####...",
    "###....",
    "##.....",
])


def build_vietnamese_glyphs(fw: bytes) -> dict[str, tuple[int, bytes]]:
    """Build all 108 new Vietnamese 36px glyphs matched to Nikon D7000 metrics."""
    w2, g2 = _read_page_glyphs(fw, 2, 81)
    ascii_g = _read_ascii_glyphs(fw)

    def p2_grid(b0: int) -> tuple[int, list[list[int]]]:
        idx = b0 - 0x80
        w = w2[idx]
        return w, _unpack_glyph(g2[idx], w, 36)

    # Extract native shortened uppercase bodies (y=9..33, height 25)
    _, g_A_ac = p2_grid(0x88)
    _, g_E_ac = p2_grid(0x90)
    _, g_I_ac = p2_grid(0x91)
    _, g_O_ac = p2_grid(0x92)
    _, g_U_ac = p2_grid(0x96)
    _, g_Y_full = ascii_g[ord("Y") - 0x20]
    _, g_D_full = ascii_g[ord("D") - 0x20]

    body_A = _crop_rows(g_A_ac, 9, 33)    # w=22, h=25
    body_E = _crop_rows(g_E_ac, 9, 33)    # w=17, h=25
    body_I = _crop_rows(g_I_ac, 9, 33)    # w=9,  h=25
    body_O = _crop_rows(g_O_ac, 9, 33)    # w=24, h=25
    body_U = _crop_rows(g_U_ac, 9, 33)    # w=22, h=25
    # Crop Y (x=0..18 -> pad to w=21) and resize y=2..33 (32px) -> 25px
    y_crop = [row[0:19] for row in g_Y_full[2:34]]
    y_padded = [[0] + r + [0] for r in y_crop]  # w=21
    body_Y = _resize_grid_y(y_padded, 25)

    # Extract native lowercase bodies (y=11..33, height 23; 'y' is y=12..34, height 23)
    _, g_a_ac = p2_grid(0x9A)
    _, g_e_ac = p2_grid(0xA2)
    _, g_i_ac = p2_grid(0xA6)
    _, g_o_ac = p2_grid(0xAA)
    _, g_u_ac = p2_grid(0xB0)
    _, g_y_ac = p2_grid(0xB2)
    _, g_d_full = ascii_g[ord("d") - 0x20]

    body_a = _crop_rows(g_a_ac, 11, 33)   # w=17, h=23
    body_e = _crop_rows(g_e_ac, 11, 33)   # w=17, h=23
    body_i = _crop_rows(g_i_ac, 11, 33)   # w=9,  h=23
    body_o = _crop_rows(g_o_ac, 11, 33)   # w=18, h=23
    body_u = _crop_rows(g_u_ac, 11, 33)   # w=18, h=23
    body_y = _crop_rows(g_y_ac, 12, 34)   # w=15, h=23

    # Native diacritics from Page 0x02 (trimmed horizontally)
    _, g_a_gr = p2_grid(0x99)
    _, g_a_cf = p2_grid(0x9B)
    _, g_a_tl = p2_grid(0x9C)
    _, g_g_br = p2_grid(0xBA)

    _, _, nat_grave = _trim_x(_crop_rows(g_a_gr, 4, 8))
    _, _, nat_acute = _trim_x(_crop_rows(g_a_ac, 4, 8))
    _, _, nat_circum = _trim_x(_crop_rows(g_a_cf, 4, 8))
    _, _, nat_tilde = _trim_x(_crop_rows(g_a_tl, 4, 8))
    _, _, nat_breve = _trim_x(_crop_rows(g_g_br, 5, 9))

    # Trimmed upper circumflex/breve/tilde/acute/grave (from uppercase native glyphs)
    _, g_A_gr = p2_grid(0x87)
    _, g_A_cf = p2_grid(0x89)
    _, g_A_tl = p2_grid(0x8A)
    _, _, nat_U_grave = _trim_x(_crop_rows(g_A_gr, 2, 6))
    _, _, nat_U_acute = _trim_x(_crop_rows(g_A_ac, 2, 6))
    _, _, nat_U_circum = _trim_x(_crop_rows(g_A_cf, 2, 6))
    _, _, nat_U_tilde = _trim_x(_crop_rows(g_A_tl, 2, 6))

    def ink_center_x(rows: list[list[int]]) -> int:
        xs = [x for r in rows for x, v in enumerate(r) if v]
        return (min(xs) + max(xs)) // 2 if xs else len(rows[0]) // 2

    def place_centered(dst: list[list[int]], mark: list[list[int]], cx: int, y: int, dx_shift: int = 0) -> None:
        mw = len(mark[0])
        dx = max(0, min(len(dst[0]) - mw, cx - mw // 2 + dx_shift))
        _blit(dst, mark, dx, y)

    # Build horn bodies
    def make_o_horn() -> tuple[int, list[list[int]]]:
        w = 21
        b = [row[:] + [0, 0, 0] for row in body_o]
        _blit(b, HORN_SMALL, 13, 0)
        return w, b

    def make_u_horn() -> tuple[int, list[list[int]]]:
        w = 21
        b = [row[:] + [0, 0, 0] for row in body_u]
        _blit(b, HORN_SMALL, 13, 0)
        return w, b

    def make_O_horn() -> tuple[int, list[list[int]]]:
        w = 27
        b = [row[:] + [0, 0, 0] for row in body_O]
        _blit(b, HORN_CAP, 19, 0)
        return w, b

    def make_U_horn() -> tuple[int, list[list[int]]]:
        w = 25
        b = [row[:] + [0, 0, 0] for row in body_U]
        _blit(b, HORN_CAP, 17, 0)
        return w, b

    w_oh, body_oh = make_o_horn()
    w_uh, body_uh = make_u_horn()
    w_Oh, body_Oh = make_O_horn()
    w_Uh, body_Uh = make_U_horn()

    LOWER_BASES = {
        "a": (17, body_a),
        "e": (17, body_e),
        "i": (9, body_i),
        "o": (18, body_o),
        "u": (18, body_u),
        "y": (15, body_y),
        "ơ": (w_oh, body_oh),
        "ư": (w_uh, body_uh),
    }

    UPPER_BASES = {
        "A": (22, body_A),
        "E": (17, body_E),
        "I": (9, body_I),
        "O": (24, body_O),
        "U": (22, body_U),
        "Y": (21, body_Y),
        "Ơ": (w_Oh, body_Oh),
        "Ư": (w_Uh, body_Uh),
    }

    def render_lower(base_key: str, base_mark: str | None, tone: str | None, dot: bool) -> tuple[int, bytes]:
        w, body = LOWER_BASES[base_key]
        grid = [[0] * w for _ in range(36)]
        # Optical center of base body (exclude horn protrusion on right)
        if base_key == "ơ":
            cx = ink_center_x(body_o)
        elif base_key == "ư":
            cx = ink_center_x(body_u)
        else:
            cx = ink_center_x(body)

        if base_key == "y":
            if dot:
                # Shift y up 3px (y=9..31), place 3px dot at y=33..35 under tail/center
                _blit(grid, body, 0, 9)
                place_centered(grid, MARK_DOT_3H, cx, 33)
            else:
                _blit(grid, body, 0, 12)
                if tone == "grave":
                    place_centered(grid, nat_grave, cx, 5)
                elif tone == "hook":
                    place_centered(grid, MARK_HOOK_FULL, cx, 3)
                elif tone == "tilde":
                    place_centered(grid, nat_tilde, cx, 5)
            return w, _pack_glyph(grid, w)

        if dot:
            if base_mark is None:
                if base_key == "i":
                    # Align 4x4 top dot flush with stem columns (y=2..5), 3px gap above stem (y=9..29) and below (y=33..35)
                    xs = [x for r in body for x, v in enumerate(r) if v]
                    x0, x1 = min(xs), max(xs)
                    for ty in range(2, 6):
                        for tx in range(x0, x1 + 1):
                            grid[ty][tx] = 1
                    ibody = _resize_grid_y(body, 21)
                    _blit(grid, ibody, 0, 9)
                    place_centered(grid, MARK_DOT_3H, cx, 33)
                else:
                    _blit(grid, body, 0, 8)
                    place_centered(grid, MARK_DOT_3H, cx, 33)
            else:
                # ậ, ặ, ệ, ộ: body y=8..30, base_mark y=2..5, dot y=33..35
                _blit(grid, body, 0, 8)
                bm = MARK_CIRCUMFLEX_COMPACT if base_mark == "circumflex" else MARK_BREVE_COMPACT
                place_centered(grid, bm, cx, 2)
                place_centered(grid, MARK_DOT_3H, cx, 33)
            return w, _pack_glyph(grid, w)

        # No dot below
        _blit(grid, body, 0, 11)
        if base_mark is None:
            if tone == "grave":
                place_centered(grid, nat_grave, cx, 4)
            elif tone == "acute":
                place_centered(grid, nat_acute, cx, 4)
            elif tone == "hook":
                place_centered(grid, MARK_HOOK_FULL, cx, 2)
            elif tone == "tilde":
                place_centered(grid, nat_tilde, cx, 4)
        else:
            bm = MARK_CIRCUMFLEX_COMPACT if base_mark == "circumflex" else MARK_BREVE_COMPACT
            bm_y = 5
            if tone is None:
                # ă: native breve at y=4..8
                place_centered(grid, nat_breve, cx, 4)
            else:
                place_centered(grid, bm, cx, bm_y)
                if tone == "grave":
                    place_centered(grid, MARK_GRAVE_COMPACT, cx, 0, dx_shift=-3)
                elif tone == "acute":
                    place_centered(grid, MARK_ACUTE_COMPACT, cx, 0, dx_shift=3)
                elif tone == "hook":
                    place_centered(grid, MARK_HOOK_COMPACT, cx, 0, dx_shift=3)
                elif tone == "tilde":
                    place_centered(grid, MARK_TILDE_COMPACT, cx, 1, dx_shift=2)
        return w, _pack_glyph(grid, w)

    def render_upper(base_key: str, base_mark: str | None, tone: str | None, dot: bool) -> tuple[int, bytes]:
        w, body = UPPER_BASES[base_key]
        grid = [[0] * w for _ in range(36)]
        if base_key == "Ơ":
            cx = ink_center_x(body_O)
        elif base_key == "Ư":
            cx = ink_center_x(body_U)
        else:
            cx = ink_center_x(body)

        if dot:
            # Compact uppercase body to 22-23px, leaving clean gap above y=33..35 dot
            if base_mark is None:
                cbody = _resize_grid_y(body, 22 if base_key == "I" else 23)
                _blit(grid, cbody, 0, 8)
                place_centered(grid, MARK_DOT_3H, cx, 33)
            else:
                # Ậ, Ặ, Ệ, Ộ: base_mark at y=1..4, body 23px at y=7..29, gap y=30..32, dot y=33..35
                cbody = _resize_grid_y(body, 23)
                _blit(grid, cbody, 0, 7)
                bm = MARK_CIRCUMFLEX_COMPACT if base_mark == "circumflex" else MARK_BREVE_COMPACT
                place_centered(grid, bm, cx, 1)
                place_centered(grid, MARK_DOT_3H, cx, 33)
            return w, _pack_glyph(grid, w)

        if base_mark is not None and tone is not None:
            # Double mark uppercase: resize body 25 -> 23px at y=11..33, base_mark at y=5..8, tone at y=0..3/4
            cbody = _resize_grid_y(body, 23)
            _blit(grid, cbody, 0, 11)
            bm = MARK_CIRCUMFLEX_COMPACT if base_mark == "circumflex" else MARK_BREVE_COMPACT
            place_centered(grid, bm, cx, 5)
            if tone == "grave":
                place_centered(grid, MARK_GRAVE_COMPACT, cx, 0, dx_shift=-3)
            elif tone == "acute":
                place_centered(grid, MARK_ACUTE_COMPACT, cx, 0, dx_shift=3)
            elif tone == "hook":
                place_centered(grid, MARK_HOOK_COMPACT, cx, 0, dx_shift=3)
            elif tone == "tilde":
                place_centered(grid, MARK_TILDE_COMPACT, cx, 1, dx_shift=2)
            return w, _pack_glyph(grid, w)

        # Single mark uppercase (body y=9..33)
        _blit(grid, body, 0, 9)
        if base_mark == "circumflex":
            place_centered(grid, nat_U_circum, cx, 2)
        elif base_mark == "breve":
            place_centered(grid, nat_breve, cx, 2)
        elif tone == "grave":
            place_centered(grid, nat_U_grave, cx, 2)
        elif tone == "acute":
            place_centered(grid, nat_U_acute, cx, 2)
        elif tone == "hook":
            if base_key == "I":
                place_centered(grid, MARK_HOOK_COMPACT, cx, 2)
            else:
                place_centered(grid, MARK_HOOK_FULL, cx, 1)
        elif tone == "tilde":
            if base_key == "I":
                place_centered(grid, MARK_TILDE_COMPACT, cx, 3)
            else:
                place_centered(grid, nat_U_tilde, cx, 2)
        return w, _pack_glyph(grid, w)

    def render_d_bar() -> tuple[int, bytes]:
        w = 17
        grid = [row[:w] for row in g_d_full]
        for y in (7, 8, 9):
            for x in range(8, 17):
                grid[y][x] = 1
        return w, _pack_glyph(grid, w)

    def render_D_bar() -> tuple[int, bytes]:
        w = 22
        grid = [row[:w] for row in g_D_full]
        for y in (16, 17, 18):
            for x in range(0, 10):
                grid[y][x] = 1
        return w, _pack_glyph(grid, w)

    SPECS: dict[str, tuple[bool, str, str | None, str | None, bool]] = {
        # Lowercase
        "ả": (False, "a", None, "hook", False),
        "ạ": (False, "a", None, None, True),
        "ă": (False, "a", "breve", None, False),
        "ằ": (False, "a", "breve", "grave", False),
        "ắ": (False, "a", "breve", "acute", False),
        "ẳ": (False, "a", "breve", "hook", False),
        "ẵ": (False, "a", "breve", "tilde", False),
        "ặ": (False, "a", "breve", None, True),
        "ầ": (False, "a", "circumflex", "grave", False),
        "ấ": (False, "a", "circumflex", "acute", False),
        "ẩ": (False, "a", "circumflex", "hook", False),
        "ẫ": (False, "a", "circumflex", "tilde", False),
        "ậ": (False, "a", "circumflex", None, True),
        "ẻ": (False, "e", None, "hook", False),
        "ẽ": (False, "e", None, "tilde", False),
        "ẹ": (False, "e", None, None, True),
        "ề": (False, "e", "circumflex", "grave", False),
        "ế": (False, "e", "circumflex", "acute", False),
        "ể": (False, "e", "circumflex", "hook", False),
        "ễ": (False, "e", "circumflex", "tilde", False),
        "ệ": (False, "e", "circumflex", None, True),
        "ỉ": (False, "i", None, "hook", False),
        "ĩ": (False, "i", None, "tilde", False),
        "ị": (False, "i", None, None, True),
        "ỏ": (False, "o", None, "hook", False),
        "ọ": (False, "o", None, None, True),
        "ồ": (False, "o", "circumflex", "grave", False),
        "ố": (False, "o", "circumflex", "acute", False),
        "ổ": (False, "o", "circumflex", "hook", False),
        "ỗ": (False, "o", "circumflex", "tilde", False),
        "ộ": (False, "o", "circumflex", None, True),
        "ơ": (False, "ơ", None, None, False),
        "ờ": (False, "ơ", None, "grave", False),
        "ớ": (False, "ơ", None, "acute", False),
        "ở": (False, "ơ", None, "hook", False),
        "ỡ": (False, "ơ", None, "tilde", False),
        "ợ": (False, "ơ", None, None, True),
        "ủ": (False, "u", None, "hook", False),
        "ũ": (False, "u", None, "tilde", False),
        "ụ": (False, "u", None, None, True),
        "ư": (False, "ư", None, None, False),
        "ừ": (False, "ư", None, "grave", False),
        "ứ": (False, "ư", None, "acute", False),
        "ử": (False, "ư", None, "hook", False),
        "ữ": (False, "ư", None, "tilde", False),
        "ự": (False, "ư", None, None, True),
        "ỳ": (False, "y", None, "grave", False),
        "ỷ": (False, "y", None, "hook", False),
        "ỹ": (False, "y", None, "tilde", False),
        "ỵ": (False, "y", None, None, True),
        # Uppercase
        "Ả": (True, "A", None, "hook", False),
        "Ạ": (True, "A", None, None, True),
        "Ă": (True, "A", "breve", None, False),
        "Ằ": (True, "A", "breve", "grave", False),
        "Ắ": (True, "A", "breve", "acute", False),
        "Ẳ": (True, "A", "breve", "hook", False),
        "Ẵ": (True, "A", "breve", "tilde", False),
        "Ặ": (True, "A", "breve", None, True),
        "Ầ": (True, "A", "circumflex", "grave", False),
        "Ấ": (True, "A", "circumflex", "acute", False),
        "Ẩ": (True, "A", "circumflex", "hook", False),
        "Ẫ": (True, "A", "circumflex", "tilde", False),
        "Ậ": (True, "A", "circumflex", None, True),
        "Ẻ": (True, "E", None, "hook", False),
        "Ẽ": (True, "E", None, "tilde", False),
        "Ẹ": (True, "E", None, None, True),
        "Ê": (True, "E", "circumflex", None, False),
        "Ề": (True, "E", "circumflex", "grave", False),
        "Ế": (True, "E", "circumflex", "acute", False),
        "Ể": (True, "E", "circumflex", "hook", False),
        "Ễ": (True, "E", "circumflex", "tilde", False),
        "Ệ": (True, "E", "circumflex", None, True),
        "Ì": (True, "I", None, "grave", False),
        "Ỉ": (True, "I", None, "hook", False),
        "Ĩ": (True, "I", None, "tilde", False),
        "Ị": (True, "I", None, None, True),
        "Ò": (True, "O", None, "grave", False),
        "Ỏ": (True, "O", None, "hook", False),
        "Ọ": (True, "O", None, None, True),
        "Ô": (True, "O", "circumflex", None, False),
        "Ồ": (True, "O", "circumflex", "grave", False),
        "Ố": (True, "O", "circumflex", "acute", False),
        "Ổ": (True, "O", "circumflex", "hook", False),
        "Ỗ": (True, "O", "circumflex", "tilde", False),
        "Ộ": (True, "O", "circumflex", None, True),
        "Ơ": (True, "Ơ", None, None, False),
        "Ờ": (True, "Ơ", None, "grave", False),
        "Ớ": (True, "Ơ", None, "acute", False),
        "Ở": (True, "Ơ", None, "hook", False),
        "Ỡ": (True, "Ơ", None, "tilde", False),
        "Ợ": (True, "Ơ", None, None, True),
        "Ù": (True, "U", None, "grave", False),
        "Ủ": (True, "U", None, "hook", False),
        "Ũ": (True, "U", None, "tilde", False),
        "Ụ": (True, "U", None, None, True),
        "Ư": (True, "Ư", None, None, False),
        "Ừ": (True, "Ư", None, "grave", False),
        "Ứ": (True, "Ư", None, "acute", False),
        "Ử": (True, "Ư", None, "hook", False),
        "Ữ": (True, "Ư", None, "tilde", False),
        "Ự": (True, "Ư", None, None, True),
        "Ỳ": (True, "Y", None, "grave", False),
        "Ý": (True, "Y", None, "acute", False),
        "Ỷ": (True, "Y", None, "hook", False),
        "Ỹ": (True, "Y", None, "tilde", False),
        "Ỵ": (True, "Y", None, None, True),
    }

    built: dict[str, tuple[int, bytes]] = {
        "đ": render_d_bar(),
        "Đ": render_D_bar(),
    }
    for ch, (is_upper, base_k, bm, tone, dot) in SPECS.items():
        built[ch] = render_upper(base_k, bm, tone, dot) if is_upper else render_lower(base_k, bm, tone, dot)
    assert set(built.keys()) == set(NEW_VI_CHARS)
    return built


def _pack_font_page(widths: list[int], glyphs: list[bytes]) -> tuple[bytes, bytes, bytes]:
    bmp_buf = bytearray()
    offs: list[int] = []
    for w, gb in zip(widths, glyphs):
        expected_len = ((w + 7) // 8) * 36
        if len(gb) != expected_len:
            raise ValueError(f"Glyph size mismatch: got {len(gb)}, expected {expected_len}")
        offs.append(len(bmp_buf))
        bmp_buf.extend(gb)
    if offs[-1] >= 0xFFFF or len(bmp_buf) >= 0x10000:
        raise ValueError(f"Font page bitmap exceeds 16-bit offset limit: {len(bmp_buf)} bytes")
    idx_buf = b"".join(struct.pack(">H", o) for o in offs)
    w_buf = bytes(widths)
    return bytes(bmp_buf), idx_buf, w_buf


def patch_fonts_in_firmware(fw_buf: bytearray, alloc_file_offset: int = 0x781000) -> int:
    """Append Vietnamese glyphs to Page 2 and Page 3 and relocate their tables into free flash."""
    orig_bytes = bytes(fw_buf)
    w2, g2 = _read_page_glyphs(orig_bytes, 2, 81)
    w3, g3 = _read_page_glyphs(orig_bytes, 3, 62)
    built = build_vietnamese_glyphs(orig_bytes)

    for ch in NEW_VI_CHARS[:47]:
        w, gb = built[ch]
        w2.append(w)
        g2.append(gb)
    for ch in NEW_VI_CHARS[47:]:
        w, gb = built[ch]
        w3.append(w)
        g3.append(gb)

    bmp2, idx2, wt2 = _pack_font_page(w2, g2)
    bmp3, idx3, wt3 = _pack_font_page(w3, g3)

    cur = (alloc_file_offset + 3) & ~3

    def alloc_write(blob: bytes) -> int:
        nonlocal cur
        cur = (cur + 3) & ~3
        if cur + len(blob) > len(fw_buf) - 2:
            raise ValueError("Not enough trailing flash space for font data")
        fw_buf[cur : cur + len(blob)] = blob
        va = cur + BASE_VA
        cur += len(blob)
        return va

    p2_ram_va = alloc_write(bmp2)
    p2_idx_va = alloc_write(idx2)
    p2_w_va = alloc_write(wt2)
    p3_ram_va = alloc_write(bmp3)
    p3_idx_va = alloc_write(idx3)
    p3_w_va = alloc_write(wt3)

    struct.pack_into(">II", fw_buf, PAGE2_DESC_OFF + 8, p2_ram_va, p2_idx_va)
    struct.pack_into(">I", fw_buf, PAGE2_WPTR_OFF, p2_w_va)
    struct.pack_into(">II", fw_buf, PAGE3_DESC_OFF + 8, p3_ram_va, p3_idx_va)
    struct.pack_into(">I", fw_buf, PAGE3_WPTR_OFF, p3_w_va)

    return (cur + 3) & ~3


def render_firmware_text(fw: bytes, encoded: bytes) -> Image.Image:
    """Render encoded Nikon firmware bytes using the firmware's own font tables."""
    # Load ASCII [243] + Pages 0..7
    ascii_g = _read_ascii_glyphs(fw)
    # Compute tight advance width for ASCII glyphs from ink bounds + 3px spacing (matches Nikon proportional layout)
    ascii_adv = []
    for w, grid in ascii_g:
        xs = [x for row in grid for x, v in enumerate(row) if v]
        adv = (max(xs) + 3) if xs else 10
        ascii_adv.append((adv, w, grid))

    page_cache: dict[int, tuple[list[int], list[bytes]]] = {}
    for p in (0, 1, 2, 3, 4, 5, 6, 7):
        desc_off = FONT_TABLE_OFF + p * 16
        ram_va, idx_va = struct.unpack(">II", fw[desc_off + 8 : desc_off + 16])
        wptr_va = struct.unpack(">I", fw[WPTR_TABLE_OFF + p * 4 : WPTR_TABLE_OFF + p * 4 + 4])[0]
        floc, iloc, wloc = ram_va - BASE_VA, idx_va - BASE_VA, wptr_va - BASE_VA
        # Read up to 128 widths/offsets safely
        widths = list(fw[wloc : wloc + 128])
        offs = list(struct.unpack(">128H", fw[iloc : iloc + 256]))
        page_cache[p] = (widths, offs, floc)  # type: ignore[assignment]

    lines = encoded.split(b"\x0a")
    line_h = 44
    # First measure width
    img = Image.new("RGB", (920, max(44, len(lines) * line_h + 12)), (18, 20, 24))
    px = img.load()

    y_cur = 6
    for line in lines:
        x_cur = 8
        i = 0
        while i < len(line):
            c = line[i]
            if c in (0x0E, 0x0F):
                i += 2
                continue
            if c < 0x20:
                i += 1
                continue
            if c < 0x80:
                adv, gw, grid = ascii_adv[c - 0x20]
                for gy in range(36):
                    for gx in range(gw):
                        if grid[gy][gx] and x_cur + gx < img.width and y_cur + gy < img.height:
                            px[x_cur + gx, y_cur + gy] = (242, 244, 248)
                x_cur += adv
                i += 1
            else:
                b0, b1 = c, line[i + 1] if i + 1 < len(line) else 0
                i += 2
                gidx = b0 & 0x7F
                if b1 in page_cache:
                    widths, offs, floc = page_cache[b1]  # type: ignore[misc]
                    gw = widths[gidx]
                    st = (gw + 7) // 8
                    gb = fw[floc + offs[gidx] : floc + offs[gidx] + st * 36]
                    grid = _unpack_glyph(gb, gw, 36)
                    for gy in range(36):
                        for gx in range(gw):
                            if grid[gy][gx] and x_cur + gx < img.width and y_cur + gy < img.height:
                                px[x_cur + gx, y_cur + gy] = (242, 244, 248)
                    x_cur += gw + 2
                else:
                    x_cur += 16
        y_cur += line_h
    return img


def generate_font_preview(fw: bytes, out_path: pathlib.Path) -> None:
    """Render all 134 Vietnamese accented glyphs + sample LCD menu lines to a PNG."""
    all_chars = sorted(VI_CHAR_MAP.keys(), key=lambda ch: (VI_CHAR_MAP[ch][1], VI_CHAR_MAP[ch][0]))
    cols = 15
    cell_w, cell_h = 54, 62
    rows = (len(all_chars) + cols - 1) // cols

    sample_lines = [
        "MENU PHÁT LẠI / MENU CHỤP ẢNH / MENU CÀI ĐẶT",
        "Ngôn ngữ (LANG): Tiếng Việt / Việt Nam",
        "Định dạng thẻ nhớ - Chất lượng ảnh - Cân bằng trắng",
        "Độ nhạy sáng ISO - Chống rung - Lấy nét tự động",
        "Khử nhiễu phơi sáng lâu - Điều chỉnh độ sáng LCD",
        "ẮT HẲN Ở ĐÂY: Ầ Ấ Ẩ Ẫ Ậ Ằ Ắ Ẳ Ẵ Ặ Ề Ế Ể Ễ Ệ Ồ Ố Ổ Ỗ Ộ Ờ Ớ Ở Ỡ Ợ Ừ Ứ Ử Ữ Ự Ỳ Ý Ỷ Ỹ Ỵ",
    ]
    sample_img = render_firmware_text(fw, encode_vi_text("\n".join(sample_lines)))

    total_w = max(cols * cell_w + 20, sample_img.width + 20)
    total_h = rows * cell_h + 24 + sample_img.height + 20
    canvas = Image.new("RGB", (total_w, total_h), (14, 16, 20))
    draw = ImageDraw.Draw(canvas)

    # Read patched Page 2 & Page 3 directly from fw
    w2, g2 = _read_page_glyphs(fw, 2, 128)
    w3, g3 = _read_page_glyphs(fw, 3, 123)

    for idx, ch in enumerate(all_chars):
        b0, b1 = VI_CHAR_MAP[ch]
        gi = b0 - 0x80
        gw = w2[gi] if b1 == 0x02 else w3[gi]
        gb = g2[gi] if b1 == 0x02 else g3[gi]
        grid = _unpack_glyph(gb, gw, 36)

        cx = 10 + (idx % cols) * cell_w
        cy = 10 + (idx // cols) * cell_h
        is_native = ch in NATIVE_PAGE2_VI
        border_col = (55, 95, 70) if is_native else (65, 80, 115)
        draw.rectangle([cx, cy, cx + cell_w - 4, cy + cell_h - 4], outline=border_col)

        gx_off = cx + (cell_w - 4 - gw) // 2
        gy_off = cy + 4
        px = canvas.load()
        col = (180, 245, 200) if is_native else (245, 245, 250)
        for gy in range(36):
            for gx in range(gw):
                if grid[gy][gx]:
                    px[gx_off + gx, gy_off + gy] = col

        draw.text((cx + 4, cy + 43), f"{b1:02X}:{b0:02X} w{gw}", fill=(165, 175, 195))

    canvas.paste(sample_img, (10, rows * cell_h + 20))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)


def main() -> int:
    root = pathlib.Path(__file__).resolve().parent
    fw_path = root / "D7000Update" / "unpacked" / "b750105a.bin"
    fw_buf = bytearray(fw_path.read_bytes())
    next_off = patch_fonts_in_firmware(fw_buf, 0x781000)
    out_png = root / "D7000Update" / "vietnamese" / "font_preview.png"
    generate_font_preview(bytes(fw_buf), out_png)
    print(f"Patched Page 2 (128 glyphs) & Page 3 (123 glyphs); next free flash offset = {hex(next_off)}")
    print(f"Saved preview -> {out_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
