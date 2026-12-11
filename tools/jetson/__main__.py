"""CLI entrypoint for `python3 -m tools.jetson`."""

from __future__ import annotations

import sys

from .api_client import _main

if __name__ == "__main__":
    sys.exit(_main())
