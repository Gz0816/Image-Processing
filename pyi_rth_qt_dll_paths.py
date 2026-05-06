"""PyInstaller runtime hook: make bundled Qt/OpenCV DLL directories discoverable."""

from __future__ import annotations

import os
import sys
from pathlib import Path


_DLL_DIR_HANDLES = []


def _add_dll_dir(path: Path) -> None:
    if path.exists():
        try:
            _DLL_DIR_HANDLES.append(os.add_dll_directory(str(path)))
        except (AttributeError, OSError):
            os.environ["PATH"] = str(path) + os.pathsep + os.environ.get("PATH", "")


base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
for dll_dir in [
    base,
    base / "PySide6",
    base / "shiboken6",
    base / "cv2",
    base / "cv2" / "../../x64/vc17/bin",
]:
    _add_dll_dir(dll_dir.resolve())
