#!/usr/bin/env python3
"""Extract and tokenize Nikon D7000 v1.05 English language strings for Vietnamese translation."""

from __future__ import annotations

import json
import pathlib
import struct

from vietnamese_font import BASE_VA, encode_vi_text

LANG_COUNT = 22
STR_COUNT = 2880
PTR_COUNT = 2884


def find_language_tables(fw: bytes) -> list[dict]:
    """Locate all 22 language pointer tables in b750105a.bin."""
    hits: list[int] = []
    pos = 0x480000
    while True:
        idx = fw.find(b"Deutsch", pos)
        if idx == -1:
            break
        if not hits or idx - hits[-1] > 0x5000:
            hits.append(idx)
        pos = idx + 1

    if len(hits) != LANG_COUNT:
        raise ValueError(f"Expected {LANG_COUNT} language blocks, found {len(hits)}")

    langs: list[dict] = []
    for dpos in hits:
        needle = struct.pack(">I", dpos + BASE_VA)
        p = fw.find(needle, 0x4B0000, 0x6F0000)
        if p == -1:
            raise ValueError(f"Could not locate menu pointer for Deutsch at {hex(dpos)}")
        menu_tbl = p - 85 * 4
        tbl_start = menu_tbl - 829 * 4
        tbl_end = tbl_start + PTR_COUNT * 4
        ptrs = struct.unpack(f">{PTR_COUNT}I", fw[tbl_start:tbl_end])
        text_start = min(ptrs) - BASE_VA
        if tbl_end != text_start:
            raise ValueError(
                f"Table at {hex(tbl_start)}: tbl_end {hex(tbl_end)} != text_start {hex(text_start)}"
            )

        segs: list[tuple[int, int]] = []
        s = 0
        for i in range(len(ptrs) - 1):
            if ptrs[i + 1] < ptrs[i]:
                segs.append((s, i))
                s = i + 1
        segs.append((s, len(ptrs) - 1))
        if len(segs) != 4:
            raise ValueError(f"Table at {hex(tbl_start)}: expected 4 segments, got {len(segs)}")
        if ptrs[2883] != ptrs[799]:
            raise ValueError(
                f"Table at {hex(tbl_start)}: end sentinel {hex(ptrs[2883])} != Seg 2 start {hex(ptrs[799])}"
            )

        langs.append({
            "tbl_start": tbl_start,
            "menu_tbl": menu_tbl,
            "ptrs": ptrs,
            "segs": segs,
            "text_start": text_start,
            "text_end": max(ptrs) - BASE_VA,
        })

    langs.sort(key=lambda item: item["tbl_start"])
    for li, item in enumerate(langs):
        item["index"] = li
    return langs


def tokenize_nikon_bytes(raw: bytes) -> str:
    """Convert raw Nikon firmware string bytes into lossless tagged text."""
    out: list[str] = []
    i = 0
    n = len(raw)
    while i < n:
        c = raw[i]
        if c >= 0x80:
            if i + 1 >= n:
                raise ValueError(f"Truncated 2-byte glyph at {i}: {raw!r}")
            out.append(f"{{G:{c:02X}{raw[i + 1]:02X}}}")
            i += 2
        elif c in (0x0E, 0x0F):
            if i + 1 >= n:
                raise ValueError(f"Truncated control sequence at {i}: {raw!r}")
            out.append(f"{{CTRL:{c:02X}{raw[i + 1]:02X}}}")
            i += 2
        elif c == 0x0A:
            out.append("\n")
            i += 1
        elif c == 0x0D:
            out.append("{CR}")
            i += 1
        elif c < 0x20 or c == 0x7F:
            out.append(f"{{B:{c:02X}}}")
            i += 1
        else:
            ch = chr(c)
            if ch == "{":
                out.append("{{")
            elif ch == "}":
                out.append("}}")
            else:
                out.append(ch)
            i += 1
    return "".join(out)


def detokenize_to_nikon_bytes(text: str) -> bytes:
    """Convert tagged Vietnamese/ASCII text back into raw Nikon firmware bytes."""
    out = bytearray()
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "{":
            if i + 1 < n and text[i + 1] == "{":
                out.append(ord("{"))
                i += 2
                continue
            end = text.find("}", i + 1)
            if end == -1:
                raise ValueError(f"Unclosed '{{' in {text!r}")
            tag = text[i + 1 : end]
            if tag == "CR":
                out.append(0x0D)
            elif tag.startswith("G:") and len(tag) == 6:
                out.append(int(tag[2:4], 16))
                out.append(int(tag[4:6], 16))
            elif tag.startswith("CTRL:") and len(tag) == 9:
                out.append(int(tag[5:7], 16))
                out.append(int(tag[7:9], 16))
            elif tag.startswith("B:") and len(tag) == 4:
                out.append(int(tag[2:4], 16))
            else:
                raise ValueError(f"Unknown tag {{{tag}}} in {text!r}")
            i = end + 1
        elif ch == "}":
            if i + 1 < n and text[i + 1] == "}":
                out.append(ord("}"))
                i += 2
            else:
                raise ValueError(f"Unmatched '}}' in {text!r}")
        else:
            out.extend(encode_vi_text(ch))
            i += 1
    return bytes(out)


def count_logical_lines(body_bytes: bytes) -> int:
    """Count display lines (ignoring 0x0E/0x0F 2-byte control sequences)."""
    i = 0
    nl = 0
    n = len(body_bytes)
    while i < n:
        c = body_bytes[i]
        if c >= 0x80 or c in (0x0E, 0x0F):
            i += 2
        elif c == 0x0A:
            nl += 1
            i += 1
        else:
            i += 1
    return nl + 1


def extract_english(fw: bytes) -> dict:
    """Extract all 2,880 English strings and verify lossless round-trip tokenization."""
    langs = find_language_tables(fw)
    eng = langs[2]
    ind = langs[20]
    ptrs = eng["ptrs"]
    segs = eng["segs"]

    slots: list[dict] = []
    unique_by_seg: dict[str, list[str]] = {"0": [], "2": [], "3": []}
    seen: dict[str, set[str]] = {"0": set(), "2": set(), "3": set()}

    for si, (a, b_i) in enumerate(segs):
        has_lc = si in (0, 1, 2)
        for k in range(a, b_i):
            raw = fw[ptrs[k] - BASE_VA : ptrs[k + 1] - BASE_VA]
            if has_lc:
                lc = raw[0]
                body = raw[1:]
                assert lc == count_logical_lines(body), f"Line count mismatch at seg {si} idx {k}"
            else:
                lc = None
                body = raw

            tok = tokenize_nikon_bytes(body)
            roundtrip = detokenize_to_nikon_bytes(tok)
            if roundtrip != body:
                raise AssertionError(f"Round-trip mismatch at seg {si} idx {k}: {body!r} != {roundtrip!r}")

            slots.append({
                "slot": len(slots),
                "seg": si,
                "seg_idx": k - a,
                "line_count": lc,
                "text": tok,
            })

            sk = str(si)
            if sk in unique_by_seg and tok not in seen[sk]:
                seen[sk].add(tok)
                unique_by_seg[sk].append(tok)

    return {
        "english_meta": {
            "tbl_start": hex(eng["tbl_start"]),
            "text_start": hex(eng["text_start"]),
            "text_end": hex(eng["text_end"]),
            "text_size": eng["text_end"] - eng["text_start"],
        },
        "indonesian_meta": {
            "tbl_start": hex(ind["tbl_start"]),
            "text_start": hex(ind["text_start"]),
            "text_end": hex(ind["text_end"]),
            "text_size": ind["text_end"] - ind["text_start"],
        },
        "unique_counts": {k: len(v) for k, v in unique_by_seg.items()},
        "unique_by_seg": unique_by_seg,
        "slots": slots,
    }


def main() -> int:
    root = pathlib.Path(__file__).resolve().parent
    fw = (root / "D7000Update" / "unpacked" / "b750105a.bin").read_bytes()
    data = extract_english(fw)
    out_path = root / "D7000Update" / "vietnamese" / "extracted_en.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Extracted {len(data['slots'])} slots; unique counts = {data['unique_counts']}")
    print(f"Round-trip tokenization verified 100% byte-identical for all {len(data['slots'])} strings.")
    print(f"Saved -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
