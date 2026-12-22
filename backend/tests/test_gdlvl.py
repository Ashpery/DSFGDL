import base64
import gzip
import json

import pytest

from dsfgdl.formats.gdlvl import (
    DecodedGDLVL,
    GDLVLDecodeError,
    analyze_level,
    decode_gdlvl,
    export_level_data,
    extract_level_objects,
    iter_level_entries,
)


def _wrap(payload: bytes) -> bytes:
    return base64.urlsafe_b64encode(gzip.compress(payload))


def test_decode_nested_gdlvl_container():
    level = b"kS1,211,2,100,3,200;"
    plist = (
        '<?xml version="1.0"?><plist version="1.0"><dict>'
        '<k>k2</k><s>Test</s><k>k4</k><s>'
        + _wrap(level).decode("ascii")
        + "</s></dict></plist>"
    ).encode()
    decoded = decode_gdlvl(_wrap(plist))
    assert decoded.metadata["k2"] == "Test"
    assert decoded.level_string == level.decode()


def test_extract_standard_objects_and_analyze():
    level = "kS1,211,2,100,3,200;1,94,2,150,3,250;"
    assert extract_level_objects(level) == [
        {"1": 211, "2": 100, "3": 200},
        {"1": 94, "2": 150, "3": 250},
    ]
    report = analyze_level(level)
    assert report["object_count"] == 2
    assert report["unique_object_ids"] == 2
    assert report["x_bounds"] == [100, 150]
    assert report["y_bounds"] == [200, 250]


def test_pipe_entries_are_preserved_not_misparsed_as_objects():
    entries = list(iter_level_entries("kS1,211,2,100,3,200|special;1,94,2,30,3,40;"))
    assert [(entry.delimiter, entry.raw) for entry in entries] == [
        ("|", "1,211,2,100,3,200"),
        ("|", "special"),
        (";", "1,94,2,30,3,40"),
    ]


def test_export_is_json_compatible_and_preserves_special_entries():
    decoded = DecodedGDLVL(
        metadata={"k2": "Test", "k4": "encoded"},
        level_string="kS1,211,2,10,3,20|special;1,94,2,30,3,40;",
        xml_bytes=b"<plist/>",
    )
    exported = export_level_data(decoded)
    json.dumps(exported)
    assert exported["metadata"] == {"k2": "Test"}
    assert len(exported["objects"]) == 1
    assert len(exported["special_entries"]) == 2


def test_invalid_container_reports_decode_error():
    with pytest.raises(GDLVLDecodeError):
        decode_gdlvl(b"not a valid gdlvl")
