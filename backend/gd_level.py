"""Geometry Dash (.gmd / .gdlvl) import, analysis, sectioning, and export for DSFGDL.

Uses only the Python standard library. Preserves all original level metadata
and objects untouched while exporting decorated results as separate copies.
"""
from __future__ import annotations

import base64
import binascii
import copy
import gzip
import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Any

from dsfgdl_ai import AIError, validate_decoration_plan

MAX_LEVEL_BYTES = 32 * 1024 * 1024
MAX_SECTIONS = 200

# GD 2.2 object ID classification sets for level analysis
BLOCK_IDS = {
    1, 2, 3, 4, 5, 6, 7, 83, 211, 467, 468, 469, 470, 471, 472, 473,
    673, 674, 725, 902, 1006, 1338, 1339, 1491, 1492,
}
HAZARD_IDS = {
    8, 9, 39, 88, 89, 98, 103, 144, 145, 177, 178, 179, 183, 184, 185,
    186, 187, 188, 205, 397, 398, 399, 421, 422, 678, 679, 680, 740,
    741, 742, 1619, 1620, 1705, 1706, 1707, 1708, 1709, 1710, 1734, 1735,
}
PORTAL_GAMEMODE_MAP = {
    12: "Cube",
    13: "Ship",
    47: "Ball",
    111: "UFO",
    660: "Wave",
    745: "Robot",
    1331: "Spider",
    1933: "Swing",
}
OTHER_PORTAL_IDS = {
    10, 11, 45, 46, 99, 101, 200, 201, 202, 203, 286, 287, 747, 749, 1334,
}
PAD_ORB_IDS = {
    35, 36, 67, 84, 140, 141, 1022, 1330, 1332, 1333, 1704, 1751,
}
TRIGGER_IDS = {
    29, 30, 104, 105, 221, 717, 718, 743, 744, 899, 900, 901, 1007,
    1049, 1268, 1346, 1347, 1520, 1585, 1595, 1611, 1612, 1613, 1614,
    1615, 1616, 1811, 1812, 1814, 1815, 1816, 1817, 1818, 1819, 1912,
    1913, 1914, 1915, 1916, 1917, 1931, 1932, 1934, 1935, 2067, 2903,
    3006, 3016, 3022, 3602, 3603, 3604, 3605, 3606, 3607, 3608, 3609,
}

# Mapping from AI Designer abstract types to safe GD 2.2 decorative object IDs.
# Combined with key 121=1 (NoTouch), these render visually without altering hitboxes.
AI_TYPE_TO_GD_ID = {
    "block": 211,       # Colorable white block
    "spike": 469,       # Decorative pointed corner/spike-like piece (non-lethal with 121=1)
    "slope": 470,       # Decorative slope piece
    "decoration": 1889, # Decorative geometric/glow detail
    "glow": 507,        # Radial/directional glow piece
    "saw": 1705,        # Decorative gear/saw motif (non-lethal with 121=1)
    "text": 914,        # Text label object (property 31 = base64 UTF-8)
    "line": 1755,       # Thin structural line/rod
}

LAYER_TO_ZLAYER = {
    "background": -3,
    "bg": -3,
    "b4": -3,
    "b3": -1,
    "b2": 1,
    "mid": 1,
    "b1": 3,
    "decoration": 3,
    "t1": 5,
    "foreground": 5,
    "fg": 5,
    "t2": 7,
    "glow": 7,
    "t3": 9,
    "t4": 11,
}


class LevelFormatError(ValueError):
    """Raised when a .gmd or .gdlvl file is malformed or unsupported."""


@dataclass
class ParsedLevel:
    source_format: str          # "gmd" or "gdlvl"
    xml_root: ET.Element
    k4_element: ET.Element
    k4_was_compressed: bool
    name: str
    header: str
    raw_objects: list[str]
    trailing_semicolon: bool


def _b64_decode_flexible(raw: bytes | str) -> bytes:
    text = raw.decode("ascii") if isinstance(raw, (bytes, bytearray)) else raw
    cleaned = "".join(text.split())
    if not cleaned:
        return b""
    pad = (-len(cleaned)) % 4
    padded = cleaned + ("=" * pad)
    try:
        if "-" in padded or "_" in padded:
            return base64.urlsafe_b64decode(padded.encode("ascii"))
        return base64.b64decode(padded.encode("ascii"), validate=True)
    except (binascii.Error, UnicodeEncodeError, ValueError) as exc:
        raise LevelFormatError("Invalid base64 encoding in level data.") from exc


def _b64url_encode_gzip(data: bytes) -> str:
    compressed = gzip.compress(data, mtime=0)
    return base64.urlsafe_b64encode(compressed).decode("ascii")


def _try_decompress_gzip(data: bytes) -> bytes:
    if data[:2] != b"\x1f\x8b":
        raise LevelFormatError("Expected gzip-compressed data.")
    try:
        decompressed = gzip.decompress(data)
    except (OSError, EOFError, ValueError) as exc:
        raise LevelFormatError(f"Failed to decompress gzip level payload: {exc}") from exc
    if len(decompressed) > MAX_LEVEL_BYTES * 4:
        raise LevelFormatError("Decompressed level payload exceeds safety limit.")
    return decompressed


def _extract_xml_bytes(raw_bytes: bytes, filename: str | None = None) -> tuple[bytes, str]:
    if not raw_bytes or not raw_bytes.strip():
        raise LevelFormatError("Level file is empty.")
    if len(raw_bytes) > MAX_LEVEL_BYTES:
        raise LevelFormatError(f"Level file exceeds the {MAX_LEVEL_BYTES // (1024 * 1024)} MB limit.")

    stripped = raw_bytes.lstrip()
    ext_hint = (filename or "").lower().rsplit(".", 1)[-1] if filename and "." in filename else ""

    # Plain XML (.gmd or uncompressed .gdlvl)
    if stripped.startswith(b"<"):
        fmt = "gdlvl" if ext_hint == "gdlvl" else "gmd"
        return raw_bytes, fmt

    # Gzip binary directly
    if stripped[:2] == b"\x1f\x8b":
        xml_bytes = _try_decompress_gzip(stripped)
        fmt = "gmd" if ext_hint == "gmd" else "gdlvl"
        return xml_bytes, fmt

    # Base64-encoded gzip (standard .gdlvl and compressed .gmd)
    decoded = _b64_decode_flexible(stripped)
    if decoded[:2] == b"\x1f\x8b":
        xml_bytes = _try_decompress_gzip(decoded)
        fmt = "gmd" if ext_hint == "gmd" else "gdlvl"
        return xml_bytes, fmt
    if decoded.lstrip().startswith(b"<"):
        fmt = "gmd" if ext_hint == "gmd" else "gdlvl"
        return decoded, fmt

    raise LevelFormatError("Unsupported or unrecognized level file format (expected .gmd or .gdlvl).")


def detect_level_format(raw_bytes: bytes, filename: str | None = None) -> str:
    """Detect whether raw bytes represent a .gmd or .gdlvl level."""
    _, fmt = _extract_xml_bytes(raw_bytes, filename=filename)
    return fmt


def _find_plist_dict(root: ET.Element) -> ET.Element:
    if root.tag == "plist":
        dict_elem = root.find("dict")
        if dict_elem is None:
            raise LevelFormatError("Plist level XML is missing root <dict>.")
        return dict_elem
    if root.tag in {"dict", "d"}:
        return root
    raise LevelFormatError(f"Unexpected root XML tag {root.tag!r}; expected <plist> or <dict>.")


def _plist_dict_entries(dict_elem: ET.Element) -> list[tuple[str, ET.Element]]:
    children = list(dict_elem)
    if len(children) % 2 != 0:
        raise LevelFormatError("Malformed plist <dict>: odd number of key/value elements.")
    entries: list[tuple[str, ET.Element]] = []
    for i in range(0, len(children), 2):
        key_el = children[i]
        val_el = children[i + 1]
        if key_el.tag != "k":
            raise LevelFormatError(f"Malformed plist <dict>: expected <k>, got <{key_el.tag}>.")
        entries.append((key_el.text or "", val_el))
    return entries


def _decode_k4_string(k4_raw: str) -> tuple[str, bool]:
    text = (k4_raw or "").strip()
    if not text:
        return "", False
    # Uncompressed GD level string typically starts with kS/kA... or contains ';'
    if ";" in text or text.startswith(("kS", "kA")):
        return text, False
    decoded = _b64_decode_flexible(text)
    if decoded[:2] == b"\x1f\x8b":
        inner = _try_decompress_gzip(decoded)
        return inner.decode("utf-8"), True
    # Some tools store uncompressed base64
    try:
        plain = decoded.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LevelFormatError("Level k4 string is neither valid gzip nor UTF-8 text.") from exc
    return plain, False


def import_level(raw_bytes: bytes, *, filename: str | None = None) -> ParsedLevel:
    """Import and parse a .gmd or .gdlvl level file without losing metadata."""
    xml_bytes, fmt = _extract_xml_bytes(raw_bytes, filename=filename)
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise LevelFormatError(f"Malformed level XML: {exc}") from exc

    dict_elem = _find_plist_dict(root)
    entries = _plist_dict_entries(dict_elem)
    by_key = {k: v for k, v in entries}

    if "k4" not in by_key:
        raise LevelFormatError("Level XML is missing required 'k4' level-string key.")

    k4_el = by_key["k4"]
    k4_plain, was_compressed = _decode_k4_string(k4_el.text or "")

    name = "Untitled"
    if "k2" in by_key and by_key["k2"].text:
        name = by_key["k2"].text

    if not k4_plain:
        return ParsedLevel(
            source_format=fmt,
            xml_root=root,
            k4_element=k4_el,
            k4_was_compressed=was_compressed,
            name=name,
            header="",
            raw_objects=[],
            trailing_semicolon=False,
        )

    trailing_semicolon = k4_plain.endswith(";")
    parts = k4_plain.split(";")
    header = parts[0]
    raw_objects = [part for part in parts[1:] if part]

    return ParsedLevel(
        source_format=fmt,
        xml_root=root,
        k4_element=k4_el,
        k4_was_compressed=was_compressed,
        name=name,
        header=header,
        raw_objects=raw_objects,
        trailing_semicolon=trailing_semicolon,
    )


def import_raw_k4(k4_string: str, *, name: str = "Editor Level", source_format: str = "gmd") -> ParsedLevel:
    """Wrap a live Geometry Dash k4 level string (plain or compressed) into a ParsedLevel."""
    if not isinstance(k4_string, str) or not k4_string.strip():
        raise LevelFormatError("k4_string must be a non-empty level string.")
    fmt = source_format.lower() if isinstance(source_format, str) else "gmd"
    if fmt not in {"gmd", "gdlvl"}:
        raise LevelFormatError(f"Unsupported source_format {source_format!r}; expected 'gmd' or 'gdlvl'.")

    clean_name = name.strip() if isinstance(name, str) and name.strip() else "Editor Level"
    k4_plain, was_compressed = _decode_k4_string(k4_string)

    root = ET.Element("plist", {"version": "1.0", "gjver": "2.0"})
    dict_el = ET.SubElement(root, "dict")
    for k, tag, val in (
        ("kCEK", "i", "4"),
        ("k2", "s", clean_name),
        ("k4", "s", k4_string.strip()),
        ("k21", "i", "2"),
    ):
        k_el = ET.SubElement(dict_el, "k")
        k_el.text = k
        v_el = ET.SubElement(dict_el, tag)
        v_el.text = val
        if k == "k4":
            k4_el = v_el

    if not k4_plain:
        return ParsedLevel(
            source_format=fmt,
            xml_root=root,
            k4_element=k4_el,
            k4_was_compressed=was_compressed,
            name=clean_name,
            header="",
            raw_objects=[],
            trailing_semicolon=False,
        )

    trailing_semicolon = k4_plain.endswith(";")
    parts = k4_plain.split(";")
    header = parts[0]
    raw_objects = [part for part in parts[1:] if part]

    return ParsedLevel(
        source_format=fmt,
        xml_root=root,
        k4_element=k4_el,
        k4_was_compressed=was_compressed,
        name=clean_name,
        header=header,
        raw_objects=raw_objects,
        trailing_semicolon=trailing_semicolon,
    )


def parse_gd_object(raw_obj: str) -> dict[str, str]:
    """Parse a single semicolon-delimited GD object string into key->value strings."""
    tokens = raw_obj.split(",")
    if len(tokens) < 2 or len(tokens) % 2 != 0:
        raise LevelFormatError(f"Malformed GD object property list: {raw_obj[:80]!r}")
    props: dict[str, str] = {}
    for i in range(0, len(tokens), 2):
        props[tokens[i]] = tokens[i + 1]
    return props


def _extract_header_color_channels(header: str) -> set[int]:
    used: set[int] = set()
    if not header:
        return used
    tokens = header.split(",")
    for i in range(0, len(tokens) - 1, 2):
        if tokens[i] == "kS38":
            for entry in tokens[i + 1].split("|"):
                if not entry:
                    continue
                fields = entry.split("_")
                for j in range(0, len(fields) - 1, 2):
                    if fields[j] == "6":
                        try:
                            used.add(int(fields[j + 1]))
                        except ValueError:
                            pass
    return used


def _classify_object_id(obj_id: int) -> str:
    if obj_id in PORTAL_GAMEMODE_MAP or obj_id in OTHER_PORTAL_IDS:
        return "portal"
    if obj_id in PAD_ORB_IDS:
        return "pad_orb"
    if obj_id in HAZARD_IDS:
        return "hazard"
    if obj_id in TRIGGER_IDS:
        return "trigger"
    if obj_id in BLOCK_IDS:
        return "block"
    return "decoration"


def _safe_float(raw: str | None, default: float = 0.0) -> float:
    if raw is None:
        return default
    try:
        val = float(raw)
        return val if math.isfinite(val) else default
    except ValueError:
        return default


def analyze_level(
    level: ParsedLevel,
    *,
    section_width: float = 900.0,
) -> dict[str, Any]:
    """Analyze objects, bounds, channels/groups, and divide the level into sections."""
    if isinstance(section_width, bool) or not isinstance(section_width, (int, float)):
        raise LevelFormatError("section_width must be a number.")
    section_width = float(section_width)
    if not math.isfinite(section_width) or not (300.0 <= section_width <= 5000.0):
        raise LevelFormatError("section_width must be between 300 and 5000 GD units.")

    used_groups: set[int] = set()
    used_colors = _extract_header_color_channels(level.header)
    category_counts = {
        "block": 0,
        "hazard": 0,
        "portal": 0,
        "pad_orb": 0,
        "trigger": 0,
        "decoration": 0,
    }
    parsed_items: list[dict[str, Any]] = []

    min_x, max_x = math.inf, -math.inf
    min_y, max_y = math.inf, -math.inf

    for raw in level.raw_objects:
        props = parse_gd_object(raw)
        try:
            obj_id = int(props.get("1", "0"))
        except ValueError:
            obj_id = 0
        x = _safe_float(props.get("2"), 0.0)
        y = _safe_float(props.get("3"), 0.0)
        category = _classify_object_id(obj_id)
        category_counts[category] += 1

        min_x = min(min_x, x)
        max_x = max(max_x, x)
        min_y = min(min_y, y)
        max_y = max(max_y, y)

        for key in ("21", "22"):
            if key in props:
                try:
                    used_colors.add(int(props[key]))
                except ValueError:
                    pass
        if "57" in props and props["57"]:
            for gid in props["57"].split("."):
                try:
                    used_groups.add(int(gid))
                except ValueError:
                    pass

        parsed_items.append({
            "id": obj_id,
            "x": x,
            "y": y,
            "category": category,
            "gamemode": PORTAL_GAMEMODE_MAP.get(obj_id),
        })

    if not parsed_items:
        bounds = {"left": 0.0, "right": section_width, "bottom": 0.0, "top": 300.0}
    else:
        bounds = {
            "left": round(min_x, 2),
            "right": round(max_x, 2),
            "bottom": round(min_y, 2),
            "top": round(max_y, 2),
        }

    sections = split_into_sections(parsed_items, bounds, section_width=section_width)

    return {
        "name": level.name,
        "source_format": level.source_format,
        "object_count": len(level.raw_objects),
        "bounds": bounds,
        "category_counts": category_counts,
        "used_groups": sorted(used_groups),
        "used_color_channels": sorted(used_colors),
        "sections": sections,
    }


def split_into_sections(
    parsed_items: list[dict[str, Any]],
    level_bounds: dict[str, float],
    *,
    section_width: float = 900.0,
) -> list[dict[str, Any]]:
    """Divide parsed level items along X into decoration sections with gameplay context."""
    start_x = min(0.0, level_bounds["left"])
    end_x = max(start_x + section_width, level_bounds["right"])
    span = end_x - start_x
    count = max(1, min(MAX_SECTIONS, math.ceil(span / section_width)))
    actual_width = span / count if span > count * section_width else section_width

    buckets: list[list[dict[str, Any]]] = [[] for _ in range(count)]
    for item in parsed_items:
        idx = int((item["x"] - start_x) / actual_width)
        idx = max(0, min(count - 1, idx))
        buckets[idx].append(item)

    sections: list[dict[str, Any]] = []
    current_mode = "Cube"

    for idx, items in enumerate(buckets):
        left = round(start_x + idx * actual_width, 2)
        right = round(start_x + (idx + 1) * actual_width, 2)

        counts = {"block": 0, "hazard": 0, "portal": 0, "pad_orb": 0, "trigger": 0, "decoration": 0}
        modes_seen = [current_mode]
        anchors: list[dict[str, Any]] = []

        ys = [it["y"] for it in items]
        sec_bottom = round((min(ys) - 90.0) if ys else level_bounds["bottom"], 2)
        sec_top = round((max(ys) + 150.0) if ys else max(300.0, level_bounds["top"]), 2)

        for it in sorted(items, key=lambda o: o["x"]):
            counts[it["category"]] += 1
            if it["gamemode"]:
                current_mode = it["gamemode"]
                if current_mode not in modes_seen:
                    modes_seen.append(current_mode)
            if it["category"] in {"block", "hazard", "portal", "pad_orb"} and len(anchors) < 40:
                anchors.append({
                    "category": it["category"],
                    "id": it["id"],
                    "x": round(it["x"], 2),
                    "y": round(it["y"], 2),
                })

        summary_parts = [
            f"Modes: {', '.join(modes_seen)}.",
            f"Existing objects: {len(items)} "
            f"(blocks={counts['block']}, hazards={counts['hazard']}, "
            f"portals={counts['portal']}, orbs/pads={counts['pad_orb']}, "
            f"triggers={counts['trigger']}, deco={counts['decoration']}).",
            "Preserve all original gameplay and keep player routes clear.",
        ]

        sections.append({
            "id": f"section-{idx + 1:02d}",
            "index": idx,
            "bounds": {
                "left": left,
                "right": right,
                "bottom": sec_bottom,
                "top": sec_top,
            },
            "gamemodes": modes_seen,
            "existing_object_count": len(items),
            "category_counts": counts,
            "gameplay_anchors": anchors,
            "gameplay_summary": " ".join(summary_parts),
            "suggested_budget": 250 if len(items) < 250 else 350,
        })

    return sections


def _allocate_group_id(used_groups: set[int]) -> int:
    for gid in range(1, 10000):
        if gid not in used_groups:
            used_groups.add(gid)
            return gid
    raise LevelFormatError("No free GD group IDs (1..9999) available for decoration.")


def _allocate_color_channel(used_colors: set[int]) -> int:
    for cid in range(1, 1000):
        if cid not in used_colors:
            used_colors.add(cid)
            return cid
    raise LevelFormatError("No free GD color channels (1..999) available for decoration.")


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    return (
        int(hex_color[1:3], 16),
        int(hex_color[3:5], 16),
        int(hex_color[5:7], 16),
    )


def _format_num(value: float) -> str:
    if abs(value - round(value)) < 1e-6:
        return str(int(round(value)))
    return f"{value:.3f}".rstrip("0").rstrip(".")


def _format_color_channel_entry(
    channel_id: int,
    hex_color: str,
    opacity: float,
    blending: bool,
) -> str:
    r, g, b = _hex_to_rgb(hex_color)
    parts = [
        f"1_{r}",
        f"2_{g}",
        f"3_{b}",
        "11_255",
        "12_255",
        "13_255",
        "4_-1",
        f"6_{channel_id}",
    ]
    if blending:
        parts.append("5_1")
    parts.extend([f"7_{_format_num(opacity)}", "15_1", "18_0", "8_1"])
    return "_".join(parts)


def _append_kS38_channels(header: str, new_entries: list[str]) -> str:
    if not new_entries:
        return header
    joined = "|".join(new_entries)
    if not header:
        return f"kS38,{joined}"
    tokens = header.split(",")
    for i in range(0, len(tokens) - 1, 2):
        if tokens[i] == "kS38":
            existing = tokens[i + 1].rstrip("|")
            tokens[i + 1] = f"{existing}|{joined}" if existing else joined
            return ",".join(tokens)
    return f"{header},kS38,{joined}"


def serialize_decoration_plan(
    plan: dict[str, Any],
    *,
    used_groups: set[int] | None = None,
    used_colors: set[int] | None = None,
    force_ldm: bool = False,
) -> dict[str, Any]:
    """Convert a validated AI Designer decoration plan into native GD object strings."""
    validated = validate_decoration_plan(plan)
    groups_pool = set(used_groups or set())
    colors_pool = set(used_colors or set())

    master_group = _allocate_group_id(groups_pool)
    named_groups: dict[str, int] = {}
    color_map: dict[tuple[str, float, bool], int] = {}
    color_entries: list[str] = []
    gd_objects: list[str] = []

    for obj in validated["objects"]:
        obj_id = AI_TYPE_TO_GD_ID[obj["type"]]
        layer_key = obj["layer"].strip().lower()
        z_layer = LAYER_TO_ZLAYER.get(layer_key, 3)
        blending = obj["type"] == "glow" or layer_key == "glow"
        opacity_key = round(obj["opacity"], 2)
        ckey = (obj["color"], opacity_key, blending)

        if ckey not in color_map:
            cid = _allocate_color_channel(colors_pool)
            color_map[ckey] = cid
            color_entries.append(_format_color_channel_entry(cid, obj["color"], opacity_key, blending))
        channel_id = color_map[ckey]

        obj_groups = [str(master_group)]
        if obj["group"]:
            if obj["group"] not in named_groups:
                named_groups[obj["group"]] = _allocate_group_id(groups_pool)
            obj_groups.append(str(named_groups[obj["group"]]))

        props = [
            "1", str(obj_id),
            "2", _format_num(obj["x"]),
            "3", _format_num(obj["y"]),
            "21", str(channel_id),
            "24", str(z_layer),
            "57", ".".join(obj_groups),
            "121", "1",  # NoTouch: guarantee decoration never alters gameplay hitboxes
        ]
        if abs(obj["rotation"]) > 1e-4:
            props.extend(["6", _format_num(obj["rotation"])])
        if abs(obj["scale"] - 1.0) > 1e-4:
            props.extend(["32", _format_num(obj["scale"])])
        if force_ldm or obj.get("ldm"):
            props.extend(["103", "1"])
        if obj["type"] == "text":
            label = obj.get("text") or "DSFGDL"
            b64_text = base64.b64encode(label.encode("utf-8")).decode("ascii")
            props.extend(["31", b64_text])

        gd_objects.append(",".join(props))

    return {
        "gd_objects": gd_objects,
        "color_entries": color_entries,
        "master_group": master_group,
        "named_groups": named_groups,
        "allocated_color_channels": list(color_map.values()),
    }


def apply_decoration_to_level(
    level: ParsedLevel,
    plans: list[dict[str, Any]],
    *,
    output_name: str | None = None,
    force_ldm: bool = False,
) -> tuple[ParsedLevel, dict[str, Any]]:
    """Return a separate copy of the level with AI decoration objects appended."""
    if not isinstance(plans, list) or not plans:
        raise LevelFormatError("At least one decoration plan is required to decorate a level.")

    used_groups: set[int] = set()
    used_colors = _extract_header_color_channels(level.header)
    for raw in level.raw_objects:
        props = parse_gd_object(raw)
        for key in ("21", "22"):
            if key in props:
                try:
                    used_colors.add(int(props[key]))
                except ValueError:
                    pass
        if "57" in props and props["57"]:
            for gid in props["57"].split("."):
                try:
                    used_groups.add(int(gid))
                except ValueError:
                    pass

    all_new_objects: list[str] = []
    all_color_entries: list[str] = []
    allocated_groups: list[int] = []
    allocated_channels: list[int] = []

    for plan in plans:
        serialized = serialize_decoration_plan(
            plan,
            used_groups=used_groups,
            used_colors=used_colors,
            force_ldm=force_ldm,
        )
        all_new_objects.extend(serialized["gd_objects"])
        all_color_entries.extend(serialized["color_entries"])
        allocated_groups.append(serialized["master_group"])
        allocated_groups.extend(serialized["named_groups"].values())
        allocated_channels.extend(serialized["allocated_color_channels"])
        used_groups.update(allocated_groups)
        used_colors.update(allocated_channels)

    # Deep copy XML tree so the original ParsedLevel remains completely untouched.
    new_root = copy.deepcopy(level.xml_root)
    new_dict = _find_plist_dict(new_root)
    new_entries = {k: v for k, v in _plist_dict_entries(new_dict)}
    new_k4_el = new_entries["k4"]

    new_name = output_name.strip() if isinstance(output_name, str) and output_name.strip() else f"{level.name} (DSFGDL)"
    if "k2" in new_entries:
        new_entries["k2"].text = new_name

    new_header = _append_kS38_channels(level.header, all_color_entries)
    new_objects = list(level.raw_objects) + all_new_objects

    decorated = ParsedLevel(
        source_format=level.source_format,
        xml_root=new_root,
        k4_element=new_k4_el,
        k4_was_compressed=level.k4_was_compressed,
        name=new_name,
        header=new_header,
        raw_objects=new_objects,
        trailing_semicolon=True,
    )

    stats = {
        "original_object_count": len(level.raw_objects),
        "added_object_count": len(all_new_objects),
        "total_object_count": len(new_objects),
        "allocated_groups": allocated_groups,
        "allocated_color_channels": allocated_channels,
        "output_name": new_name,
    }
    return decorated, stats


def export_level(level: ParsedLevel, *, output_format: str | None = None) -> bytes:
    """Serialize a ParsedLevel back into .gmd (XML plist) or .gdlvl (compressed plist)."""
    fmt = (output_format or level.source_format).lower()
    if fmt not in {"gmd", "gdlvl"}:
        raise LevelFormatError(f"Unsupported export format {fmt!r}; expected 'gmd' or 'gdlvl'.")

    root = copy.deepcopy(level.xml_root)
    dict_elem = _find_plist_dict(root)
    entries = {k: v for k, v in _plist_dict_entries(dict_elem)}

    if level.raw_objects:
        k4_plain = level.header + ";" + ";".join(level.raw_objects) + ";"
    elif level.header:
        k4_plain = level.header + ";"
    else:
        k4_plain = ""

    # .gdlvl compresses inner k4 (and plain .gmd may keep compressed or plain k4;
    # keeping compressed k4 works cleanly in GD and matches Impossible 2.gdlvl).
    if level.k4_was_compressed or fmt == "gdlvl":
        entries["k4"].text = _b64url_encode_gzip(k4_plain.encode("utf-8")) if k4_plain else ""
    else:
        entries["k4"].text = k4_plain

    xml_bytes = b'<?xml version="1.0"?>' + ET.tostring(root, encoding="utf-8")
    if fmt == "gmd":
        return xml_bytes
    return _b64url_encode_gzip(xml_bytes).encode("ascii")
