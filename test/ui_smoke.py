import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch
from app import App, BASE
from i18n import LANGUAGES, translator
from intro import play


def widgets(root):
    for child in root.winfo_children():
        yield child
        yield from widgets(child)


root = tk.Tk()
root.withdraw()
app = App(root)
play(root, BASE, root.deiconify)
until = time.monotonic() + 3
while root.state() == 'withdrawn' and time.monotonic() < until:
    root.update()
    time.sleep(.03)
assert root.state() == 'normal'
for language in LANGUAGES:
    app.settings['language'] = language
    app.t = translator(language)
    app.build()
    root.update()
    with patch('app.subprocess.check_output', return_value=b'[[1, "Test output"]]'):
        app.open_settings()
    root.update()
    dialogs = [child for child in root.winfo_children() if isinstance(child, tk.Toplevel)]
    assert len(dialogs) == 1
    notebook = next(child for child in widgets(dialogs[0]) if isinstance(child, ttk.Notebook))
    assert [notebook.tab(tab, 'text') for tab in notebook.tabs()] == [
        app.t(key) for key in ('video','audio','buffer','general')]
    dialogs[0].destroy()
    app.modal = None

app.mode.current(1)
app.settings['folder'] = str(Path.home())
with patch.object(app.session, 'start') as start:
    app.handle_key('toggle', None)
    assert start.call_args.args[1].replay and start.call_args.args[1].fps == 60
with patch.object(app.session, 'save_replay') as save:
    app.replaying = True
    app.session.busy = True
    app.handle_key('save_replay', None)
    save.assert_called_once()
with patch.object(app.session, 'stop') as stop:
    app.handle_key('toggle', None)
    stop.assert_called_once()
root.destroy()
print('PASS: solid logo fade, five localized settings screens, F9 and F10 dispatch.')
