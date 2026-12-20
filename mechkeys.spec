# -*- mode: python ; coding: utf-8 -*-
import sys

block_cipher = None

hiddenimports = [
    "numpy",
    "sounddevice",
    "tkinter",
    "pynput",
]
if sys.platform.startswith("linux"):
    hiddenimports.append("evdev")

a = Analysis(
    ["mechkeys/__main__.py"],
    pathex=["."],
    binaries=[],
    datas=[],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="mechkeys",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # konsol penceresini gizle (gui uygulama)
)

app = BUNDLE(
    exe,
    name="mechkeys.app",
    icon=None,
    bundle_identifier="com.keysoundfx.mechkeys",
)
