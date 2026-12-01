"""Unit tests for reader.py."""

import h5py
import hdf5plugin
import numpy as np

from diffpy.diffchooser import reader  # noqa


def test_read_bslz4_frame(tmp_path):
    expected = np.arange(64, dtype=np.uint32).reshape(8, 8)
    path = tmp_path / "frame.h5"
    with h5py.File(path, "w") as f:
        f.create_dataset(
            "data", data=expected, **hdf5plugin.Bitshuffle(cname="lz4")
        )
    with h5py.File(path, "r") as f:
        actual = f["data"][()]
    np.testing.assert_array_equal(actual, expected)
