"""Read EIGER2 NXmx runs.

Importing hdf5plugin registers the filters that h5py needs to read
bslz4-compressed frames.
"""

import h5py  # noqa: F401
import hdf5plugin  # noqa: F401
