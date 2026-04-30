# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['scheduler_app.py'],
    pathex=[],
    binaries=[],
    datas=[('chopper_happy.png', '.'), ('fine chopper.gif', '.'), ('chopper_crying', 'chopper_crying'), ('ace death.gif', '.'), ('chopper flag transparent.gif', '.'), ('bomb_explosion.gif', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='스마트과제마감스케줄러',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='NONE',
)
