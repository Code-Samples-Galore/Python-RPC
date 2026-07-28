"""Pytest configuration.

The test modules import ``client``/``server``/``utils`` from the repository
root. Pytest only puts the *test* directory on ``sys.path``, so plain
``pytest tests/`` failed with ``ModuleNotFoundError``. Inserting the root here
makes the documented command work regardless of how pytest is invoked.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
