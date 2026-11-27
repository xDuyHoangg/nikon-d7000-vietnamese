#!/usr/bin/env python3
"""Build hardened Nikon D7000 v1.05 Vietnamese firmwares (VI_SAFE and VI_MOD)."""

from __future__ import annotations

import json
import pathlib
import struct
from PIL import Image, ImageDraw

from extract_strings import (
    PTR_COUNT,
    count_logical_lines,
    detokenize_to_nikon_bytes,
    find_language_tables,
)
from unpack_nikon import EXPECTED_FW_HEADER, crc16_ccitt, decrypt_nikon_firmware
from vietnamese_font import (
    BASE_VA,
    FONT_TABLE_OFF,
    PAGE2_DESC_OFF,
    PAGE2_WPTR_OFF,
    PAGE3_DESC_OFF,
    PAGE3_WPTR_OFF,
    WPTR_TABLE_OFF,
    _read_page_glyphs,
    encode_vi_text,
    generate_font_preview,
    patch_fonts_in_firmware,
    render_firmware_text,
)

# 5 byte-verified NikonPatch mods for D7000 v1.05 (checked against original bytes & FR80 preambles before patching)
LIVEVIEW_PREAMBLE = bytes.fromhex("9f808f84c4458810")
VERIFIED_MODS: list[tuple[str, int, bytes, bytes]] = [
    ("Unlimited Video Recording (1/2)", 0x741FE, bytes([0xE4, 0x03]), bytes([0xE0, 0x03])),
    ("Unlimited Video Recording (2/2)", 0x74D28, bytes([0xE2, 0x0B]), bytes([0xE0, 0x0B])),
    (
        "1080p24 HQ 36Mbps / NQ 22Mbps (1/2)",
        0x73B84,
        bytes([0x9F, 0x81, 0x01, 0x4F, 0xB1, 0x80, 0x9F, 0x80, 0x01, 0x12, 0xA8, 0x80]),
        bytes([0x9F, 0x81, 0x02, 0x06, 0xCC, 0x80, 0x9F, 0x80, 0x01, 0xC9, 0xC3, 0x80]),
    ),
    (
        "1080p24 HQ 36Mbps / NQ 22Mbps (2/2)",
        0x73B98,
        bytes([0x9F, 0x81, 0x00, 0xB7, 0x1B, 0x00, 0x9F, 0x80, 0x00, 0x98, 0x96, 0x80]),
        bytes([0x9F, 0x81, 0x01, 0x4F, 0xB1, 0x80, 0x9F, 0x80, 0x01, 0x12, 0xA8, 0x80]),
    ),
    ("Disable Nikon Star Eater (1/2)", 0xC882A, bytes([0xED, 0x12]), bytes([0xE0, 0x12])),
    ("Disable Nikon Star Eater (2/2)", 0xC8A96, bytes([0xED, 0x12]), bytes([0xE0, 0x12])),
    ("Liveview No Display Auto Off (1/3)", 0x195F2A, bytes([0xE2, 0x16]), bytes([0xE1, 0x16])),
    ("Liveview No Display Auto Off (2/3)", 0x198A10, bytes([0xE2, 0x0F]), bytes([0xE1, 0x0F])),
    ("Liveview No Display Auto Off (3/3)", 0x198D18, bytes([0xE3, 0x14]), bytes([0xE0, 0x14])),
    (
        "HDMI Output 720p FullScreen (1/2)",
        0x1E7888,
        bytes([0x00, 0x00, 0x5A, 0xA4, 0x00, 0x0E, 0x3D, 0x52, 0x00, 0x15, 0x45, 0x52]),
        bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0x0E, 0x10, 0x00, 0x00, 0x15, 0x18, 0x00]),
    ),
    (
        "HDMI Output 720p FullScreen (2/2)",
        0x1E7894,
        bytes([0x05, 0x00, 0x02, 0x80, 0x03, 0xB8, 0x02, 0x7A, 0x01, 0xDC, 0x02, 0x7A]),
        bytes([0x05, 0x00, 0x02, 0x80, 0x05, 0x00, 0x02, 0xD0, 0x02, 0x80, 0x02, 0xD0]),
    ),
]


def pack_firmware_bin(a_bytes: bytes, b_bytes: bytes) -> bytes:
    """Pack a750010400.bin and b750105a.bin into a Nikon XOR-encrypted .bin container."""
    header_len = 0x70
    total_len = header_len + len(a_bytes) + 2 + len(b_bytes) + 2 + 0x10
    buf = bytearray(total_len)
    buf[0:0x20] = EXPECTED_FW_HEADER
    struct.pack_into(">II", buf, 0x20, 2, header_len)

    off = header_len
    for idx, (name, payload) in enumerate([("a750010400.bin", a_bytes), ("b750105a.bin", b_bytes)]):
        ebase = 0x30 + idx * 0x20
        nb = name.encode("ascii")
        buf[ebase : ebase + len(nb)] = nb
        struct.pack_into(">II", buf, ebase + 16, off, len(payload) + 2)
        buf[off : off + len(payload)] = payload
        off += len(payload)
        struct.pack_into(">H", buf, off, crc16_ccitt(payload, init=0x0000))
        off += 2

    struct.pack_into(">H", buf, off, crc16_ccitt(buf[:off], init=0xCD18))
    return bytes(decrypt_nikon_firmware(bytes(buf)))


def build_lang20_pool(extracted: dict, translations: dict[str, str]) -> tuple[bytes, list[int]]:
    """Build packed string pool (Seg 3, 2, 1, 0) and relative pointer offsets for Lang 20."""
    slots = extracted["slots"]
    seg_chunks: dict[int, list[bytes]] = {0: [], 1: [], 2: [], 3: []}

    for sl in slots:
        si = sl["seg"]
        en_tok = sl["text"]
        if si in (0, 2):
            vi_tok = translations[en_tok]
            body = detokenize_to_nikon_bytes(vi_tok)
            lc = count_logical_lines(body)
            seg_chunks[si].append(bytes([lc]) + body)
        elif si == 1:
            body = detokenize_to_nikon_bytes(en_tok)
            seg_chunks[si].append(bytes([sl["line_count"]]) + body)
        else:
            vi_tok = translations[en_tok]
            seg_chunks[si].append(detokenize_to_nikon_bytes(vi_tok))

    # Physical order in Nikon firmware: Seg 3, Seg 2, Seg 1, Seg 0
    pool = bytearray()
    seg_rel_ptrs: dict[int, list[int]] = {}
    for si in (3, 2, 1, 0):
        ptrs: list[int] = []
        for item in seg_chunks[si]:
            ptrs.append(len(pool))
            pool.extend(item)
        ptrs.append(len(pool))
        seg_rel_ptrs[si] = ptrs

    # Pointer table order: Seg 0 (479), Seg 1 (320), Seg 2 (30), Seg 3 (2055) == 2884
    all_rel_ptrs = seg_rel_ptrs[0] + seg_rel_ptrs[1] + seg_rel_ptrs[2] + seg_rel_ptrs[3]
    assert len(all_rel_ptrs) == PTR_COUNT
    return bytes(pool), all_rel_ptrs


def apply_verified_mods(fw_buf: bytearray) -> None:
    """Apply the 5 byte-verified NikonPatch patches, failing hard on any mismatch."""
    for label, off, expected_orig, replacement in VERIFIED_MODS:
        if off in (0x195F2A, 0x198A10, 0x198D18):
            preamble = bytes(fw_buf[off - len(LIVEVIEW_PREAMBLE) : off])
            if preamble != LIVEVIEW_PREAMBLE:
                raise ValueError(
                    f"{label} @ {hex(off)}: preamble mismatch {preamble.hex(' ')} != {LIVEVIEW_PREAMBLE.hex(' ')}"
                )
        actual = bytes(fw_buf[off : off + len(expected_orig)])
        if actual != expected_orig:
            raise ValueError(
                f"{label} @ {hex(off)}: expected {expected_orig.hex(' ')}, got {actual.hex(' ')}"
            )
        if len(replacement) != len(expected_orig):
            raise ValueError(f"{label}: replacement length mismatch")
        fw_buf[off : off + len(replacement)] = replacement


def render_menu_preview(fw_bytes: bytes, extracted: dict, out_path: pathlib.Path) -> None:
    """Render showcase menus and dialogs directly from patched b750105a_vi_safe.bin."""
    langs = find_language_tables(fw_bytes)
    vi_lang = langs[20]
    en_lang = langs[2]
    m_base = 829

    # Map English text -> first (seg, seg_idx)
    first_slot: dict[tuple[int, str], int] = {}
    for sl in extracted["slots"]:
        key = (sl["seg"], sl["text"])
        if key not in first_slot:
            first_slot[key] = sl["seg_idx"]

    def get_menu(lang: dict, en_text: str) -> bytes:
        idx = first_slot[(3, en_text)]
        p = lang["ptrs"]
        return fw_bytes[p[m_base + idx] - BASE_VA : p[m_base + idx + 1] - BASE_VA]

    def get_seg0(lang: dict, en_text: str) -> bytes:
        idx = first_slot[(0, en_text)]
        p = lang["ptrs"]
        return fw_bytes[p[idx] - BASE_VA + 1 : p[idx + 1] - BASE_VA]

    preview_blocks = [
        ("D7000 v1.05 Vietnamese Firmware Preview (rendered from b750105a_vi_safe.bin)", None),
        ("Main Menus (Lang 20 - Seg 3)", b"\n".join([
            get_menu(vi_lang, "PLAYBACK MENU"),
            get_menu(vi_lang, "SHOOTING MENU"),
            get_menu(vi_lang, "CUSTOM SETTING MENU"),
            get_menu(vi_lang, "SETUP MENU"),
            get_menu(vi_lang, "RETOUCH MENU"),
            get_menu(vi_lang, "MY MENU"),
        ])),
        ("Setup & Shooting Items (Lang 20 - Seg 3)", b"\n".join([
            get_menu(vi_lang, "Format memory card"),
            get_menu(vi_lang, "Language(LANG)") + b": " + get_menu(vi_lang, "Indonesia"),
            get_menu(vi_lang, "Image quality") + b" / " + get_menu(vi_lang, "White balance"),
            get_menu(vi_lang, "ISO sensitivity") + b" / " + get_menu(vi_lang, "Long exp. NR"),
            get_menu(vi_lang, "Firmware version") + b" / " + get_menu(vi_lang, "Clean image sensor"),
        ])),
        ("Dialogs & Prompts (Lang 20 - Seg 0)", b"\n".join([
            get_seg0(vi_lang, "Formatting memory card."),
            get_seg0(vi_lang, "Formatting complete."),
            get_seg0(vi_lang, "Update completed.\nTurn camera off."),
        ])),
        ("Language Picker in English Menu (Lang 2)", b"\n".join([
            get_menu(en_lang, "Language(LANG)") + b": " + get_menu(en_lang, "Indonesia"),
        ])),
    ]

    imgs = []
    for title, payload in preview_blocks:
        if payload is None:
            header = Image.new("RGB", (920, 34), (28, 42, 62))
            ImageDraw.Draw(header).text((10, 10), title, fill=(230, 240, 255))
            imgs.append(header)
        else:
            hdr = Image.new("RGB", (920, 26), (32, 36, 44))
            ImageDraw.Draw(hdr).text((10, 6), title, fill=(140, 200, 255))
            imgs.append(hdr)
            imgs.append(render_firmware_text(fw_bytes, payload))

    total_h = sum(im.height for im in imgs)
    canvas = Image.new("RGB", (920, total_h), (18, 20, 24))
    y = 0
    for im in imgs:
        canvas.paste(im, (0, y))
        y += im.height
    canvas.save(out_path)


def verify_firmware_integrity(
    pkg_bytes: bytes,
    orig_pkg_bytes: bytes,
    orig_a: bytes,
    orig_b: bytes,
    allow_mods: bool,
    allow_lang20: bool = True,
) -> None:
    """Run strict anti-brick checks on container CRCs, whitelisted diffs, fonts, and language tables."""
    if not allow_lang20 and allow_mods:
        raise ValueError("Canary mode cannot enable code mods")

    # 1. Container & CRC round-trip
    if len(pkg_bytes) != len(orig_pkg_bytes) or len(pkg_bytes) != 9437314:
        raise ValueError(f"Package size mismatch: {len(pkg_bytes)} vs {len(orig_pkg_bytes)}")

    dec = bytes(decrypt_nikon_firmware(pkg_bytes))
    if dec[:0x20] != EXPECTED_FW_HEADER:
        raise ValueError("Decrypted container header mismatch")
    count, header_len = struct.unpack(">II", dec[0x20:0x28])
    if count != 2 or header_len != 0x70:
        raise ValueError(f"Unexpected container header fields: count={count}, header_len={hex(header_len)}")

    entries: dict[str, bytes] = {}
    last_end = 0
    for idx in range(2):
        ebase = 0x30 + idx * 0x20
        name = dec[ebase : ebase + 16].split(b"\x00", 1)[0].decode("ascii").strip()
        off, length_with_crc, z1, z2 = struct.unpack(">IIII", dec[ebase + 16 : ebase + 32])
        if z1 != 0 or z2 != 0:
            raise ValueError(f"Non-zero reserved fields in container entry {idx}")
        if length_with_crc < 2 or off + length_with_crc > len(dec):
            raise ValueError(f"Out-of-bounds container entry {name}")
        payload = dec[off : off + length_with_crc - 2]
        stored_crc = struct.unpack(">H", dec[off + length_with_crc - 2 : off + length_with_crc])[0]
        if crc16_ccitt(payload, init=0x0000) != stored_crc:
            raise ValueError(f"Entry CRC16 mismatch for {name}")
        entries[name] = payload
        last_end = max(last_end, off + length_with_crc)

    pkg_stored_crc = struct.unpack(">H", dec[last_end : last_end + 2])[0]
    if crc16_ccitt(dec[:last_end], init=0xCD18) != pkg_stored_crc:
        raise ValueError("Package CRC16 mismatch")
    if dec[last_end + 2 :] != b"\x00" * (len(dec) - (last_end + 2)):
        raise ValueError("Non-zero trailing padding after package CRC16")

    if entries.get("a750010400.bin") != orig_a:
        raise ValueError("a750010400.bin was modified")
    b_new = entries.get("b750105a.bin")
    if b_new is None or len(b_new) != len(orig_b):
        raise ValueError("b750105a.bin missing or size mismatch")

    # 2. Strict whitelisted diff audit on b750105a
    orig_langs = find_language_tables(orig_b)
    orig_lang20 = orig_langs[20]
    allowed_spans: list[tuple[int, int]] = [
        (PAGE2_DESC_OFF + 8, PAGE2_DESC_OFF + 16),
        (PAGE3_DESC_OFF + 8, PAGE3_DESC_OFF + 16),
        (PAGE2_WPTR_OFF, PAGE2_WPTR_OFF + 4),
        (PAGE3_WPTR_OFF, PAGE3_WPTR_OFF + 4),
        (0x781000, 0x78F000),
    ]
    if allow_lang20:
        allowed_spans.extend([
            (orig_lang20["tbl_start"], orig_lang20["tbl_start"] + PTR_COUNT * 4),
            (orig_lang20["text_start"], orig_lang20["text_end"]),
        ])
    else:
        tbl_start = orig_lang20["tbl_start"]
        if b_new[tbl_start : tbl_start + PTR_COUNT * 4] != orig_b[tbl_start : tbl_start + PTR_COUNT * 4]:
            raise ValueError("Canary mode modified Lang 20 pointer table")

    for li, lang in enumerate(orig_langs):
        if allow_lang20 and li == 20:
            continue
        for menu_idx in (1522, 1971):
            g_idx = 829 + menu_idx
            s_off = lang["ptrs"][g_idx] - BASE_VA
            e_off = lang["ptrs"][g_idx + 1] - BASE_VA
            allowed_spans.append((s_off, e_off))
    if allow_mods:
        for _, off, expected_orig, _ in VERIFIED_MODS:
            allowed_spans.append((off, off + len(expected_orig)))
        for label, off, expected_orig, replacement in VERIFIED_MODS:
            if orig_b[off : off + len(expected_orig)] != expected_orig:
                raise ValueError(f"Verified mod orig mismatch at {hex(off)} ({label})")
            if b_new[off : off + len(replacement)] != replacement:
                raise ValueError(f"Verified mod patch missing at {hex(off)} ({label})")

    allowed_mask = bytearray(len(orig_b))
    for s, e in allowed_spans:
        for pos in range(s, e):
            allowed_mask[pos] = 1
    for i, (bo, bn) in enumerate(zip(orig_b, b_new)):
        if bo != bn and not allowed_mask[i]:
            raise ValueError(f"Unauthorized byte modification at {hex(i)}: {hex(bo)} -> {hex(bn)}")

    # 3. Font table & glyph integrity
    orig_w2, orig_g2 = _read_page_glyphs(orig_b, 2, 81)
    orig_w3, orig_g3 = _read_page_glyphs(orig_b, 3, 62)
    new_w2, new_g2 = _read_page_glyphs(b_new, 2, 128)
    new_w3, new_g3 = _read_page_glyphs(b_new, 3, 123)

    if new_w2[:81] != orig_w2 or new_g2[:81] != orig_g2:
        raise ValueError("Original Page 2 glyphs/widths altered")
    if new_w3[:62] != orig_w3 or new_g3[:62] != orig_g3:
        raise ValueError("Original Page 3 glyphs/widths altered")

    for page_idx, count, widths in ((2, 128, new_w2), (3, 123, new_w3)):
        desc_off = FONT_TABLE_OFF + page_idx * 16
        ram_va, idx_va = struct.unpack(">II", b_new[desc_off + 8 : desc_off + 16])
        wptr_va = struct.unpack(">I", b_new[WPTR_TABLE_OFF + page_idx * 4 : WPTR_TABLE_OFF + page_idx * 4 + 4])[0]
        floc, iloc, wloc = ram_va - BASE_VA, idx_va - BASE_VA, wptr_va - BASE_VA
        if not (0x781000 <= iloc and iloc + count * 2 <= 0x78F000):
            raise ValueError(f"Page {page_idx} index table out of 0x781000..0x78F000")
        if not (0x781000 <= wloc and wloc + count <= 0x78F000):
            raise ValueError(f"Page {page_idx} width table out of 0x781000..0x78F000")
        offs = struct.unpack(f">{count}H", b_new[iloc : iloc + count * 2])
        for gi, (w, goff) in enumerate(zip(widths, offs)):
            if not (1 <= w <= 36):
                raise ValueError(f"Page {page_idx} glyph {gi} width {w} out of 1..36")
            if goff >= 0x8000:
                raise ValueError(f"Page {page_idx} glyph {gi} offset {hex(goff)} >= 0x8000")
            gstart = floc + goff
            gend = gstart + ((w + 7) // 8) * 36
            if not (0x781000 <= gstart and gend <= 0x78F000):
                raise ValueError(f"Page {page_idx} glyph {gi} bitmap {hex(gstart)}..{hex(gend)} out of bounds")

    # 4. All 22 language tables & Lang 20 deep check
    new_langs = find_language_tables(b_new)
    if len(new_langs) != 22:
        raise ValueError(f"Expected 22 language tables, got {len(new_langs)}")
    lang20 = new_langs[20]
    ptrs = lang20["ptrs"]
    for si, (a, b_i) in enumerate(lang20["segs"]):
        for k in range(a, b_i):
            raw = b_new[ptrs[k] - BASE_VA : ptrs[k + 1] - BASE_VA]
            if si in (0, 1, 2):
                if len(raw) < 1:
                    raise ValueError(f"Empty line-counted slot at seg {si} idx {k}")
                body = raw[1:]
                if raw[0] != count_logical_lines(body):
                    raise ValueError(f"Lang 20 line_count mismatch at seg {si} idx {k}")
            else:
                body = raw
            if b"\x00" in body:
                raise ValueError(f"Null byte inside Lang 20 string at seg {si} idx {k}")
            pos = 0
            while pos < len(body):
                c = body[pos]
                if c >= 0x80:
                    if pos + 1 >= len(body):
                        raise ValueError(f"Truncated 2-byte glyph in Lang 20 at seg {si} idx {k}")
                    gidx, page = c & 0x7F, body[pos + 1]
                    if page == 2 and gidx >= 128:
                        raise ValueError(f"Page 2 glyph index out of bounds: {gidx}")
                    if page == 3 and gidx >= 123:
                        raise ValueError(f"Page 3 glyph index out of bounds: {gidx}")
                    pos += 2
                elif c in (0x0E, 0x0F):
                    pos += 2
                else:
                    pos += 1

    if allow_lang20:
        last_menu = b_new[ptrs[2882] - BASE_VA : ptrs[2883] - BASE_VA]
        expected_last_menu = b"(Info\x80$\x80$\x80$\x80$\x80$\x80$HELP)"
        if last_menu != expected_last_menu:
            raise ValueError(f"Lang 20 menu[2053] mismatch: {last_menu!r} != {expected_last_menu!r}")


def main() -> int:
    root = pathlib.Path(__file__).resolve().parent
    unpacked = root / "D7000Update" / "unpacked"
    vi_dir = root / "D7000Update" / "vietnamese"
    vi_dir.mkdir(parents=True, exist_ok=True)

    # Clean up obsolete unhardened outputs from earlier iteration if present
    for stale in ("D7000_0105_VI.bin", "b750105a_vi.bin"):
        p = vi_dir / stale
        if p.exists():
            p.unlink()

    orig_pkg_bytes = (root / "D7000Update" / "D7000_0105.bin").read_bytes()
    a_bytes = (unpacked / "a750010400.bin").read_bytes()
    orig_b_bytes = (unpacked / "b750105a.bin").read_bytes()
    if orig_b_bytes[0x781000:0x78F000] != b"\xff" * (0x78F000 - 0x781000):
        raise ValueError("Flash allocation range 0x781000..0x78F000 is not erased 0xFF")
    fw_buf = bytearray(orig_b_bytes)

    extracted = json.loads((vi_dir / "extracted_en.json").read_text(encoding="utf-8"))
    translations = json.loads((vi_dir / "translations_vi.json").read_text(encoding="utf-8"))

    # 1. Patch Page 2 & Page 3 Vietnamese bitmap fonts strictly inside 0x781000..0x78F000
    next_free = patch_fonts_in_firmware(fw_buf, 0x781000)
    if next_free > 0x78F000:
        raise ValueError(f"Font block overflowed 0x78F000: {hex(next_free)}")
    print(f"[1/6] Font patched inside 0x781000..{hex(next_free)} ({next_free - 0x781000} bytes)")

    langs = find_language_tables(bytes(fw_buf))
    vn_label = encode_vi_text("Việt Nam")
    assert len(vn_label) == 9

    # 2. Build CANARY (fonts + 'Việt Nam' label across all 22 languages, Lang 20 strings untouched)
    canary_buf = bytearray(fw_buf)
    canary_replaced = 0
    for li, lang in enumerate(langs):
        for menu_idx in (1522, 1971):
            g_idx = 829 + menu_idx
            s_off = lang["ptrs"][g_idx] - BASE_VA
            e_off = lang["ptrs"][g_idx + 1] - BASE_VA
            old_val = bytes(canary_buf[s_off:e_off])
            if old_val != b"Indonesia":
                raise ValueError(f"Canary Lang {li} menu[{menu_idx}] expected b'Indonesia', got {old_val!r}")
            canary_buf[s_off:e_off] = vn_label
            canary_replaced += 1
    b_canary_bytes = bytes(canary_buf)
    (vi_dir / "b750105a_vi_canary.bin").write_bytes(b_canary_bytes)
    canary_bin = pack_firmware_bin(a_bytes, b_canary_bytes)
    verify_firmware_integrity(
        canary_bin, orig_pkg_bytes, a_bytes, orig_b_bytes, allow_mods=False, allow_lang20=False
    )
    canary_bin_path = vi_dir / "D7000_0105_VI_CANARY.bin"
    canary_bin_path.write_bytes(canary_bin)
    print(
        f"[2/6] Built & verified CANARY firmware (fonts + {canary_replaced} 'Việt Nam' labels, "
        f"Lang 20 untouched): {canary_bin_path} ({len(canary_bin)} bytes)"
    )

    # 3. Rebuild Lang 20 (Vietnamese) strictly IN-PLACE (0x6a8e24..0x6bc89a)
    lang20 = langs[20]
    pool_bytes, rel_ptrs = build_lang20_pool(extracted, translations)
    orig_pool_start = lang20["text_start"]
    orig_pool_size = lang20["text_end"] - lang20["text_start"]
    if len(pool_bytes) > orig_pool_size:
        raise ValueError(f"Lang 20 pool {len(pool_bytes)} exceeds in-place cap {orig_pool_size}")

    fw_buf[orig_pool_start : orig_pool_start + orig_pool_size] = b"\x00" * orig_pool_size
    fw_buf[orig_pool_start : orig_pool_start + len(pool_bytes)] = pool_bytes
    pool_va = orig_pool_start + BASE_VA
    tbl20_off = lang20["tbl_start"]
    for i, rptr in enumerate(rel_ptrs):
        struct.pack_into(">I", fw_buf, tbl20_off + i * 4, pool_va + rptr)
    print(
        f"[3/6] Lang 20 packed 100% IN-PLACE: {len(pool_bytes)} / {orig_pool_size} bytes "
        f"at {hex(orig_pool_start)}..{hex(orig_pool_start + len(pool_bytes))}"
    )

    # 4. Replace 'Indonesia' (9 bytes) -> 'Việt Nam' (9 bytes) in the other 21 languages
    replaced_count = 0
    for li, lang in enumerate(langs):
        if li == 20:
            continue
        for menu_idx in (1522, 1971):
            g_idx = 829 + menu_idx
            s_off = lang["ptrs"][g_idx] - BASE_VA
            e_off = lang["ptrs"][g_idx + 1] - BASE_VA
            old_val = bytes(fw_buf[s_off:e_off])
            if old_val != b"Indonesia":
                raise ValueError(f"Lang {li} menu[{menu_idx}] expected b'Indonesia', got {old_val!r}")
            fw_buf[s_off:e_off] = vn_label
            replaced_count += 1
    print(f"[4/6] Updated {replaced_count} 'Indonesia' labels -> 'Việt Nam' (9 bytes) across 21 languages")

    # 5. Write SAFE build (Vietnamese only) + previews + anti-brick verification
    b_safe_bytes = bytes(fw_buf)
    (vi_dir / "b750105a_vi_safe.bin").write_bytes(b_safe_bytes)
    safe_bin = pack_firmware_bin(a_bytes, b_safe_bytes)
    verify_firmware_integrity(safe_bin, orig_pkg_bytes, a_bytes, orig_b_bytes, allow_mods=False)
    safe_bin_path = vi_dir / "D7000_0105_VI_SAFE.bin"
    safe_bin_path.write_bytes(safe_bin)

    font_preview_path = vi_dir / "font_preview.png"
    generate_font_preview(b_safe_bytes, font_preview_path)
    preview_path = vi_dir / "menu_preview.png"
    render_menu_preview(b_safe_bytes, extracted, preview_path)
    print(f"[5/6] Built & verified SAFE firmware: {safe_bin_path} ({len(safe_bin)} bytes)")

    # 6. Write MOD build (Vietnamese + 5 verified NikonPatch mods) + anti-brick verification
    mod_buf = bytearray(b_safe_bytes)
    apply_verified_mods(mod_buf)
    b_mod_bytes = bytes(mod_buf)
    (vi_dir / "b750105a_vi_mod.bin").write_bytes(b_mod_bytes)
    mod_bin = pack_firmware_bin(a_bytes, b_mod_bytes)
    verify_firmware_integrity(mod_bin, orig_pkg_bytes, a_bytes, orig_b_bytes, allow_mods=True)
    mod_bin_path = vi_dir / "D7000_0105_VI_MOD.bin"
    mod_bin_path.write_bytes(mod_bin)
    print(f"[6/6] Built & verified MOD firmware:  {mod_bin_path} ({len(mod_bin)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
