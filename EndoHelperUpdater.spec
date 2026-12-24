# -*- mode: python ; coding: utf-8 -*-
import os
import sys


here = os.path.abspath(SPECPATH)
sys.path.insert(0, here)
from scripts.win7_spec_support import with_sdk_ucrt, without_host_ucrt

embedded_bundle = os.environ.get("ENDOHELPER_EMBEDDED_BUNDLE_PATH", "").strip()
exe_name = os.environ.get("ENDOHELPER_UPDATER_EXE_NAME", "").strip() or "EndoHelperUpdater"
datas = []
if embedded_bundle:
    datas.append((os.path.abspath(embedded_bundle), "."))


a = Analysis(
    ["updater.py"],
    pathex=[here],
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
    with_sdk_ucrt(a.binaries),
    a.zipfiles,
    without_host_ucrt(a.datas),
    [],
    name=exe_name,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    uac_admin=False,
    uac_uiaccess=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    manifest="app.manifest",
)
