"""Geometry Dash .gdlvl decoding and conservative object extraction.

The outer container and inner level payload are both Base64+GZIP. Standard
semicolon-delimited object records use comma-separated key/value pairs.
Pipe-delimited records are preserved as special data until their schema is
independently verified; they are never silently discarded.
"""
from __future__ import annotations

import base64
import binascii
import gzip
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Any


class GDLVLDecodeError(ValueError):
    """Raised when a .gdlvl container or object record is malformed."""


@dataclass(frozen=True)
class LevelEntry:
    index: int
    delimiter: str
    raw: str


@dataclass(frozen=True)
class DecodedGDLVL:
    metadata: dict[str, Any]
    level_string: str
    xml_bytes: bytes


def _decode_base64_gzip(payload: str | bytes, stage: str) -> bytes:
    encoded = payload.encode("ascii") if isinstance(payload, str) else payload
    encoded = b"".join(encoded.split())
    if not encoded:
        raise GDLVLDecodeError(f"{stage}: empty Base64 payload")
    encoded += b"=" * (-len(encoded) % 4)
    try:
        compressed = base64.b64decode(encoded, altchars=b"-_", validate=True)
    except (binascii.Error, ValueError) as exc:
        raise GDLVLDecodeError(f"{stage}: invalid Base64 data") from exc
    try:
        return gzip.decompress(compressed)
    except (OSError, EOFError) as exc:
        raise GDLVLDecodeError(f"{stage}: invalid or truncated GZIP data") from exc


def _read_plist_value(node: ET.Element) -> Any:
    if node.tag == "dict":
        children = list(node)
        result: dict[str, Any] = {}
        i = 0
        while i < len(children):
            key_node = children[i]
            if key_node.tag != "k" or i + 1 >= len(children):
                raise GDLVLDecodeError("Malformed Geometry Dash plist dictionary")
            key = key_node.text or ""
            if key in result:
                raise GDLVLDecodeError(f"Duplicate plist key: {key!r}")
            result[key] = _read_plist_value(children[i + 1])
            i += 2
        return result
    if node.tag == "array":
        return [_read_plist_value(child) for child in node]
    if node.tag in {"s", "string"}:
        return node.text or ""
    if node.tag in {"i", "integer"}:
        try:
            return int(node.text or "0")
        except ValueError as exc:
            raise GDLVLDecodeError("Invalid integer in Geometry Dash plist") from exc
    if node.tag in {"r", "real", "d"}:
        try:
            return float(node.text or "0")
        except ValueError as exc:
            raise GDLVLDecodeError("Invalid number in Geometry Dash plist") from exc
    if node.tag in {"t", "true"}:
        return True
    if node.tag in {"f", "false"}:
        return False
    if node.tag in {"n", "null"}:
        return None
    raise GDLVLDecodeError(f"Unsupported plist value tag: <{node.tag}>")


def decode_gdlvl(data: bytes | bytearray | memoryview) -> DecodedGDLVL:
    """Decode .gdlvl bytes into plist metadata and the inner kS level string."""
    xml_bytes = _decode_base64_gzip(bytes(data), "outer container")
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise GDLVLDecodeError("Outer payload is not valid XML") from exc
    if root.tag != "plist" or len(root) != 1 or root[0].tag != "dict":
        raise GDLVLDecodeError("Unexpected Geometry Dash plist structure")
    metadata = _read_plist_value(root[0])
    if not isinstance(metadata, dict) or not isinstance(metadata.get("k4"), str):
        raise GDLVLDecodeError("Geometry Dash plist is missing its string k4 payload")
    level_bytes = _decode_base64_gzip(metadata["k4"], "inner level payload")
    try:
        level_string = level_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise GDLVLDecodeError("Inner level payload is not UTF-8") from exc
    return DecodedGDLVL(metadata, level_string, xml_bytes)


def iter_level_entries(level_string: str):
    """Yield entries while retaining the original delimiter and raw text."""
    body = level_string[2:] if level_string.startswith("kS") else level_string
    index = 0
    for block in body.split(";"):
        if not block:
            continue
        if "|" in block:
            for raw in block.split("|"):
                if raw:
                    yield LevelEntry(index, "|", raw)
                    index += 1
        else:
            yield LevelEntry(index, ";", block)
            index += 1


def _number(value: str) -> int | float | str:
    try:
        number = float(value)
    except ValueError:
        return value
    return int(number) if number.is_integer() else number


def parse_object_entry(entry: LevelEntry) -> dict[str, int | float | str]:
    """Parse a verified semicolon-delimited key/value object record."""
    if entry.delimiter != ";":
        raise GDLVLDecodeError("Only semicolon-delimited object entries are supported")
    parts = entry.raw.split(",")
    if len(parts) % 2:
        raise GDLVLDecodeError(f"Entry {entry.index} has an unmatched field")
    result: dict[str, int | float | str] = {}
    for key, value in zip(parts[::2], parts[1::2]):
        if not key.isdigit():
            raise GDLVLDecodeError(f"Entry {entry.index} has invalid property key {key!r}")
        if key in result:
            raise GDLVLDecodeError(f"Entry {entry.index} repeats property key {key!r}")
        result[key] = _number(value)
    if "1" not in result:
        raise GDLVLDecodeError(f"Entry {entry.index} has no object ID (field 1)")
    return result


def extract_level_objects(level_string: str) -> list[dict[str, int | float | str]]:
    """Extract standard object records; special pipe records remain separate."""
    return [
        parse_object_entry(entry)
        for entry in iter_level_entries(level_string)
        if entry.delimiter == ";"
    ]


def summarize_level_stream(level_string: str) -> dict[str, int]:
    entries = list(iter_level_entries(level_string))
    return {
        "entry_count": len(entries),
        "object_count": sum(entry.delimiter == ";" for entry in entries),
        "special_pipe_entry_count": sum(entry.delimiter == "|" for entry in entries),
    }


def analyze_level(level_string: str) -> dict[str, Any]:
    """Summarize object IDs and coordinate bounds using verified fields 1, 2, 3."""
    objects = extract_level_objects(level_string)
    id_counts: dict[str, int] = {}
    xs: list[float] = []
    ys: list[float] = []
    for obj in objects:
        object_id = str(obj["1"])
        id_counts[object_id] = id_counts.get(object_id, 0) + 1
        if isinstance(obj.get("2"), (int, float)):
            xs.append(float(obj["2"]))
        if isinstance(obj.get("3"), (int, float)):
            ys.append(float(obj["3"]))
    return {
        **summarize_level_stream(level_string),
        "unique_object_ids": len(id_counts),
        "object_id_counts": dict(sorted(id_counts.items(), key=lambda pair: int(pair[0]))),
        "x_bounds": [min(xs), max(xs)] if xs else None,
        "y_bounds": [min(ys), max(ys)] if ys else None,
    }


def export_level_data(decoded: DecodedGDLVL) -> dict[str, Any]:
    """Build a JSON-compatible extraction, preserving raw and special data."""
    entries = list(iter_level_entries(decoded.level_string))
    return {
        "schema": "dsfgdl.level-extraction",
        "schema_version": 1,
        "metadata": {key: value for key, value in decoded.metadata.items() if key != "k4"},
        "raw_level_string": decoded.level_string,
        "objects": extract_level_objects(decoded.level_string),
        "special_entries": [
            {"index": entry.index, "raw": entry.raw}
            for entry in entries if entry.delimiter == "|"
        ],
        "analysis": analyze_level(decoded.level_string),
    }
