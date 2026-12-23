"""Compatibility alias for the backend application package."""

from __future__ import annotations

import importlib
import sys

_backend_app = importlib.import_module("backend.app")
importlib.import_module("backend.app.api")

for _module_name, _module in list(sys.modules.items()):
    if _module_name == "backend.app":
        sys.modules["app"] = _module
    elif _module_name.startswith("backend.app."):
        sys.modules[f"app{_module_name[len('backend.app') :]}"] = _module
