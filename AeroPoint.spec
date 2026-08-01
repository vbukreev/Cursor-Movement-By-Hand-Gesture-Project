# -*- mode: python ; coding: utf-8 -*-
# PyInstaller build spec for AeroPoint.
# Build with: pyinstaller AeroPoint.spec --noconfirm
from PyInstaller.utils.hooks import collect_data_files

# mediapipe ships its hand-tracking .tflite/.binarypb models as package data,
# and qtawesome ships its icon font files, as package data; PyInstaller's static
# import analysis can't see either, so they're pulled in explicitly or the
# packaged app crashes/renders blank icons at launch.
datas = collect_data_files("mediapipe")
datas += collect_data_files("qtawesome")
datas += [("assets", "assets")]

a = Analysis(
    ["src/desktop_app.py"],
    pathex=["src"],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="AeroPoint",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon="assets/aeropoint.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="AeroPoint",
)
