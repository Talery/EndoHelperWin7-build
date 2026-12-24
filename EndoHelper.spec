# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path


root = Path(SPECPATH)
sys.path.insert(0, str(root))
from scripts.win7_spec_support import with_sdk_ucrt, without_host_ucrt

protocol_folders = (
    "protocol_texts_gastroscopy",
    "protocol_texts_colonoscopy",
    "protocol_texts_bronchoscopy",
    "protocol_texts_operation",
)

a = Analysis(
    [str(root / "gui.py")],
    pathex=[str(root)],
    datas=[(str(root / folder), folder) for folder in protocol_folders],
    hiddenimports=["pythoncom", "pywintypes", "win32com.client", "win32api", "win32process", "win32timezone"],
    runtime_hooks=[str(root / "rth_win32_path.py")],
)


pyz = PYZ(a.pure, a.zipped_data)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="EndoHelper",
    console=False,
    upx=False,
    manifest=str(root / "app.manifest"),
)
dist = COLLECT(
    exe,
    with_sdk_ucrt(a.binaries),
    a.zipfiles,
    without_host_ucrt(a.datas),
    upx=False,
    name="EndoHelper",
)
