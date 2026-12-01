import json

import pytest

from diffpy.diffchooser.labels import LabelStore, make_image_id


def record(image_id="sample_f0001", **updates):
    return {
        "schema": 1,
        "image_id": image_id,
        "sample_id": "sample",
        "puck": "A",
        "position": "01",
        "run": "0001",
        "master_file": "sample_master.h5",
        "frame_index": 1,
        "omega_deg": 0.0,
        "label": "good",
        "ice_severity": None,
        "note": "",
        "source": "human",
        "labeled_by": "fixture",
        "confidence": None,
        "datetime": "2026-12-01T00:00:00+00:00",
        "beamline": "fixture",
        "detector": "fixture",
        "wavelength_A": 1.0,
        "distance_mm": 100.0,
        "beam_center_px": [10.0, 10.0],
        **updates,
    }


def test_add_latest_history_and_query(tmp_path):
    path = tmp_path / "labels.jsonl"
    store = LabelStore(path)
    assert store.latest() == {}
    assert store.history("unknown") == []
    assert store.query(label="good") == []
    old = record(note="first\nline", extra={"fixture": True})
    other = record("sample_f0002")
    new = record(label="ice", ice_severity="light")
    for entry in (old, other, new):
        store.add(entry)
    assert [json.loads(line) for line in path.read_text().splitlines()] == [
        old,
        other,
        new,
    ]
    assert LabelStore(path).latest() == {
        new["image_id"]: new,
        other["image_id"]: other,
    }
    assert store.history(old["image_id"]) == [old, new]
    assert store.query(label="ice", source="human") == [new]
    assert store.query(label="good") == [other]


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        ({"schema": 2}, "schema"),
        ({"image_id": ""}, "image_id"),
        ({"label": "other"}, "label"),
        ({"ice_severity": "light"}, "ice_severity"),
        ({"source": "other"}, "source"),
    ],
)
def test_invalid_records_are_not_written(tmp_path, changes, error):
    path = tmp_path / "labels.jsonl"
    store = LabelStore(path)
    with pytest.raises(ValueError, match=error):
        store.add(record(**changes))
    missing = record()
    del missing["note"]
    with pytest.raises(ValueError, match="note"):
        store.add(missing)
    assert not path.exists()


def test_image_id_uses_the_file_name():
    assert make_image_id("/data/example_master.h5", 12) == "example_f0012"
    assert (
        make_image_id(r"C:\data\example_master.h5", 10000) == "example_f10000"
    )
    with pytest.raises(ValueError, match="master_file"):
        make_image_id("example.h5", 1)
    with pytest.raises(ValueError, match="frame_index"):
        make_image_id("example_master.h5", -1)


def test_reports_corrupt_lines(tmp_path):
    path = tmp_path / "labels.jsonl"
    store = LabelStore(path)
    store.add(record())
    with path.open("a", encoding="utf-8") as stream:
        stream.write("invalid json\n")
    with pytest.raises(ValueError, match="line 2"):
        store.latest()
