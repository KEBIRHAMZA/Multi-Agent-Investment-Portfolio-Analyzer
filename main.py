"""Compatibility entry point for the backend CLI."""

from __future__ import annotations

import sys

from backend.main import _parse_args, _validate_api_keys, main


if __name__ == "__main__":
    sys.exit(main())
