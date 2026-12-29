"""Compile the offline installation wizard from the populated staging directory."""
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
stage = HERE.parent / 'stage'
tools = HERE.parent / 'deps' / 'tools' / 'usr'
required = ['AltCapture.exe','app/app.py','runtime/pythonw.exe','runtime/_tkinter.pyd',
            'runtime/tcl/tcl8.6/init.tcl','bin/ffmpeg.exe','licenses/FFmpeg-LICENSE']
assert all((stage / name).is_file() for name in required)
files = [item.relative_to(stage) for item in stage.rglob('*') if item.is_file()
         and '__pycache__' not in item.parts and item.suffix != '.pyc']
dirs = {parent for name in files for parent in name.parents if parent.parts}
def path(name):
    return str(name).replace('/', '\\').replace('$', '$$')
uninstall = [f'Delete "$INSTDIR\\{path(item)}"' for item in sorted(files)]
uninstall += [f'RMDir "$INSTDIR\\{path(item)}"' for item in sorted(dirs, key=lambda d: (-len(d.parts), str(d)))]
(HERE / 'uninstall-files.nsh').write_text('\n'.join(uninstall) + '\n', encoding='utf-8')
env = os.environ.copy()
program = str(tools/'bin'/'makensis') if (tools/'bin'/'makensis').is_file() else 'makensis'
if program != 'makensis':
    env['NSISDIR'] = str(tools/'share'/'nsis')
subprocess.run([program, '-INPUTCHARSET', 'UTF8', '-V3', 'setup.nsi'], cwd=HERE, env=env, check=True)
