"""Deterministic PNG preview renderer for DSFGDL decoration plans.

This is a 2D plan preview, not a capture of the Geometry Dash game renderer.
It makes Designer JSON inspectable as an image without external dependencies.
"""
from __future__ import annotations

import base64
import binascii
import struct
import zlib
from typing import Any


def _chunk(kind: bytes, data: bytes) -> bytes:
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xffffffff)


def render_plan_png(section: dict[str, Any], plan: dict[str, Any], width: int = 960, height: int = 360) -> str:
    if not isinstance(section, dict) or not isinstance(plan, dict):
        raise ValueError("section and decoration_plan must be objects")
    objects = plan.get("objects")
    if not isinstance(objects, list):
        raise ValueError("decoration_plan.objects must be an array")
    bounds = section.get("bounds", {})
    if not isinstance(bounds, dict):
        bounds = {}
    left = float(bounds.get("left", 0))
    right = float(bounds.get("right", left + 900))
    bottom = float(bounds.get("bottom", 0))
    top = float(bounds.get("top", bottom + 300))
    if right <= left: right = left + 900
    if top <= bottom: top = bottom + 300
    width = max(320, min(int(width), 1600))
    height = max(180, min(int(height), 900))
    pixels = bytearray([18, 22, 34] * (width * height))

    def point(x: float, y: float) -> tuple[int, int]:
        px = round((x - left) / (right - left) * (width - 1))
        py = round((top - y) / (top - bottom) * (height - 1))
        return max(0, min(width - 1, px)), max(0, min(height - 1, py))

    def put(x: int, y: int, color: tuple[int, int, int]) -> None:
        if 0 <= x < width and 0 <= y < height:
            i = (y * width + x) * 3
            pixels[i:i+3] = bytes(color)

    def rect(cx: int, cy: int, radius: int, color: tuple[int, int, int]) -> None:
        r = max(1, min(30, radius))
        for yy in range(cy-r, cy+r+1):
            for xx in range(cx-r, cx+r+1):
                put(xx, yy, color)

    def line(x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int]) -> None:
        dx, dy = abs(x1-x0), -abs(y1-y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            put(x0, y0, color)
            if x0 == x1 and y0 == y1: break
            e2 = 2 * err
            if e2 >= dy: err += dy; x0 += sx
            if e2 <= dx: err += dx; y0 += sy

    # Section bounds and subtle grid.
    for gx in range(0, width, 48):
        line(gx, 0, gx, height-1, (27, 33, 48))
    for gy in range(0, height, 48):
        line(0, gy, width-1, gy, (27, 33, 48))
    for obj in objects[:3000]:
        if not isinstance(obj, dict): continue
        try:
            x, y = point(float(obj["x"]), float(obj["y"]))
            scale = max(.1, min(10, float(obj.get("scale", 1))))
            color_text = str(obj.get("color", "#FFFFFF")).lstrip("#")
            if len(color_text) != 6: continue
            color = tuple(int(color_text[i:i+2], 16) for i in (0, 2, 4))
            kind = obj.get("type", "decoration")
            r = max(2, min(22, round(3 + scale * 1.7)))
            if kind in {"block", "slope"}:
                rect(x, y, r, color)
            elif kind in {"spike", "saw"}:
                for offset in range(-r, r+1):
                    put(x+offset, y+abs(offset)//2-r, color)
                    put(x+offset, y+abs(offset)//2+r, color)
            elif kind == "line":
                line(x-r*2, y, x+r*2, y, color)
            elif kind == "glow":
                rect(x, y, r+3, tuple(c//3 for c in color))
                rect(x, y, max(1, r//2), color)
            else:
                rect(x, y, max(2, r//2), color)
        except (KeyError, TypeError, ValueError, OverflowError):
            continue

    raw = b"".join(b"\\x00" + bytes(pixels[y*width*3:(y+1)*width*3]) for y in range(height))
    png = b"\\x89PNG\\r\\n\\x1a\\n" + _chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0)) + _chunk(b"IDAT", zlib.compress(raw, 6)) + _chunk(b"IEND", b"")
    return base64.b64encode(png).decode("ascii")
