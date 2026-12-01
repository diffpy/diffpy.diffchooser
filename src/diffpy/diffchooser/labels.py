"""Append-only JSON Lines storage for label records."""

import json
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

_REQUIRED_FIELDS = {
    "schema",
    "image_id",
    "sample_id",
    "puck",
    "position",
    "run",
    "master_file",
    "frame_index",
    "omega_deg",
    "label",
    "ice_severity",
    "note",
    "source",
    "labeled_by",
    "confidence",
    "datetime",
    "beamline",
    "detector",
    "wavelength_A",
    "distance_mm",
    "beam_center_px",
}


def _validate(record: Mapping[str, Any]) -> None:
    missing = _REQUIRED_FIELDS.difference(record)
    if missing:
        raise ValueError(f"Missing label fields: {', '.join(sorted(missing))}")
    if type(record["schema"]) is not int or record["schema"] != 1:
        raise ValueError("Label schema must be 1")
    if not isinstance(record["image_id"], str) or not record["image_id"]:
        raise ValueError("image_id must be a nonempty string")
    if record["label"] not in ("good", "ice", "empty"):
        raise ValueError("label must be good, ice, or empty")
    if record["label"] != "ice" and record["ice_severity"] is not None:
        raise ValueError("ice_severity must be null for a non-ice label")
    if record["source"] not in ("human", "model"):
        raise ValueError("source must be human or model")


def make_image_id(master_file: str | Path, frame_index: int) -> str:
    """Build a label ID from the master file name and a frame index."""
    name = str(master_file).replace("\\", "/").rsplit("/", 1)[-1]
    suffix = "_master.h5"
    if not name.endswith(suffix) or name == suffix:
        raise ValueError("master_file must end with _master.h5")
    if type(frame_index) is not int or frame_index < 0:
        raise ValueError("frame_index must be a nonnegative integer")
    return f"{name.removesuffix(suffix)}_f{frame_index:04d}"


class LabelStore:
    """Store labels as UTF-8 JSON Lines, with append order defining
    recency."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def add(self, record: Mapping[str, Any]) -> None:
        """Validate and append a record without rewriting earlier
        entries."""
        _validate(record)
        line = json.dumps(dict(record), ensure_ascii=False, allow_nan=False)
        with self.path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(line + "\n")
            stream.flush()

    def _records(self) -> Iterator[dict[str, Any]]:
        try:
            stream = self.path.open(encoding="utf-8")
        except FileNotFoundError:
            return
        with stream:
            for number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                    if not isinstance(record, dict):
                        raise ValueError("label must be a JSON object")
                    _validate(record)
                except ValueError as exc:
                    raise ValueError(
                        f"Invalid label at line {number} in {self.path}: {exc}"
                    ) from exc
                yield record

    def latest(self) -> dict[str, dict[str, Any]]:
        """Return the most recently appended record for each image
        ID."""
        return {record["image_id"]: record for record in self._records()}

    def history(self, image_id: str) -> list[dict[str, Any]]:
        """Return the records for one image in append order."""
        return [r for r in self._records() if r["image_id"] == image_id]

    def query(self, **filters: Any) -> list[dict[str, Any]]:
        """Match current records by exact field values."""
        return [
            record
            for record in self.latest().values()
            if all(
                key in record and record[key] == value
                for key, value in filters.items()
            )
        ]
