# -*- mode: python ; coding: utf-8 -*-

import os
import sys

# 获取 spec 文件所在目录
SPEC_DIR = os.path.dirname(os.path.abspath(sys.argv[0])) if sys.argv[0] else os.getcwd()
BACKEND_DIR = os.path.join(SPEC_DIR, "backend")
FRONTEND_DIR = os.path.join(SPEC_DIR, "frontend")
STATIC_DIR = os.path.join(FRONTEND_DIR, "dist")

print(f"SPEC_DIR: {SPEC_DIR}")
print(f"STATIC_DIR exists: {os.path.exists(STATIC_DIR)}")

block_cipher = None

a = Analysis(
    [os.path.join(BACKEND_DIR, "main.py"),
     os.path.join(BACKEND_DIR, "database.py"),
     os.path.join(BACKEND_DIR, "models.py")],
    pathex=[BACKEND_DIR],
    binaries=[],
    datas=[
        (STATIC_DIR, "static"),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "matplotlib",
        "numpy",
        "pandas",
        "scipy",
    ],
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
    name="IWMS",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

if __name__ == '__main__':
    import shutil
    import os
    if os.path.exists('dist'):
        shutil.rmtree('dist')
    import PyInstaller.__main__
    PyInstaller.__main__.run(['build.spec', '--clean', '-y'])
