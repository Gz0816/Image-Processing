# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path


def without_conda_icu(binaries):
    """Qt on Windows should use the system ICU DLLs; conda ICU exports are incompatible."""
    excluded = {"icuuc.dll", "icudt73.dll"}
    return [item for item in binaries if Path(item[0]).name.lower() not in excluded]


a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("style.qss", "."),
        ("style_light.qss", "."),
        ("国科大.gif", "."),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=["pyi_rth_qt_dll_paths.py"],
    excludes=[],
    noarchive=False,
    optimize=0,
)
a.binaries = without_conda_icu(a.binaries)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Qt6图像处理系统",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    contents_directory=".",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Qt6图像处理系统",
)
