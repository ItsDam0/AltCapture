"""AltCapture desktop client."""
import ctypes
import json
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser
from http.client import HTTPException
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from config import CHOICES, DEFAULTS, GAMEPLAY_PRESET, RANGES, VERSION, load, save
from hotkeys import Hotkeys
from i18n import LANGUAGES, translator
from intro import play
from recorder import ENCODERS, find_ffmpeg, visible_windows
from session import FLAGS, Options, Session, worker_python
from updates import RELEASES_PAGE, check_for_update
from widgets import PillButton

BASE = Path(__file__).resolve().parent
BG, CARD, FIELD, TEXT, MUTED = '#151515', '#222222', '#333333', '#f5f5f5', '#b2b2b2'


class App:
    def __init__(self, root):
        self.root = root
        self.settings = load()
        self.t = translator(self.settings.get('language'))
        self.ffmpeg = find_ffmpeg(BASE.parent / 'bin') or find_ffmpeg(BASE)
        self.session = Session()
        self.keys_queue = queue.Queue()
        self.keys = Hotkeys(self.keys_queue)
        self.last_report = None
        self.audio_interrupted = False
        self.audio_testing = False
        self.recovering = False
        self.audio_device_names = {}
        self.started = None
        self.replaying = False
        self.modal = None
        self.windows = []
        self.conflicts = []
        self.has_wgc = False
        if self.ffmpeg:
            try:
                self.has_wgc = b' gfxcapture ' in subprocess.check_output(
                    [self.ffmpeg, '-hide_banner', '-filters'], stderr=subprocess.DEVNULL,
                    creationflags=FLAGS, timeout=4)
            except (OSError, subprocess.SubprocessError):
                pass
        root.title(f'AltCapture {VERSION}')
        root.configure(bg=BG)
        root.geometry('730x590')
        root.minsize(650, 530)
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.style(root)
        self.brand = tk.PhotoImage(master=root, file=str(BASE/'wordmark.png'))
        self.leaf = tk.PhotoImage(master=root, file=str(BASE/'icono.png')).subsample(5)
        root.iconphoto(True, self.leaf)
        if os.name == 'nt':
            root.iconbitmap(str(BASE/'icono.ico'))
        self.body = None
        self.build()
        self.poll()

    def style(self, root):
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure('.', font=('Segoe UI', 10), background=BG, foreground=TEXT)
        style.configure('Card.TFrame', background=CARD)
        style.configure('Card.TLabel', background=CARD, foreground=TEXT)
        style.configure('Muted.TLabel', foreground=MUTED)
        style.configure('Time.TLabel', background=CARD, font=('Consolas', 29))
        for widget in ('TEntry', 'TCombobox', 'TSpinbox'):
            style.configure(widget, fieldbackground=FIELD, background=FIELD, foreground=TEXT,
                            arrowcolor=TEXT, insertcolor=TEXT, bordercolor=FIELD, lightcolor=FIELD,
                            darkcolor=FIELD, padding=5)
            style.map(widget, fieldbackground=[('readonly', FIELD), ('disabled', FIELD), ('focus', FIELD)],
                      foreground=[('disabled', MUTED)], selectforeground=[('readonly', TEXT)],
                      selectbackground=[('readonly', FIELD)])
        style.configure('TNotebook', borderwidth=0)
        style.configure('TNotebook.Tab', background=FIELD, foreground=TEXT, padding=(10, 7))
        style.map('TNotebook.Tab', background=[('selected', TEXT)], foreground=[('selected', BG)])
        style.configure('Vertical.TScrollbar', troughcolor=BG, background=FIELD, arrowcolor=TEXT)
        root.option_add('*TCombobox*Listbox.background', FIELD)
        root.option_add('*TCombobox*Listbox.foreground', TEXT)
        root.option_add('*TCombobox*Listbox.selectBackground', TEXT)
        root.option_add('*TCombobox*Listbox.selectForeground', BG)

    def build(self):
        if self.body:
            self.body.destroy()
        t = self.t
        self.body = outer = ttk.Frame(self.root, padding=20)
        outer.pack(fill='both', expand=True)
        mast = ttk.Frame(outer)
        mast.pack(fill='x', pady=(0, 15))
        ttk.Label(mast, image=self.leaf).pack(side='left', padx=(0, 12))
        ttk.Label(mast, image=self.brand).pack(side='left')
        ttk.Label(mast, text=f'{VERSION} beta', style='Muted.TLabel').pack(side='right')
        card = ttk.Frame(outer, style='Card.TFrame', padding=15)
        card.pack(fill='x')
        card.columnconfigure(1, weight=1)
        self.modes = ('record', 'replay')
        self.captures = ('display', 'window')
        self.mode = self.select(card, 0, t('mode'), tuple(t(m) for m in self.modes),
                                self.modes.index(self.settings['mode']) if self.settings['mode'] in self.modes else 0)
        self.capture = self.select(card, 1, t('capture'), tuple(t(m) for m in self.captures),
                                   1 if self.settings['capture'] == 'window' else 0)
        self.capture.bind('<<ComboboxSelected>>', lambda _: self.sources())
        count = max(1, ctypes.windll.user32.GetSystemMetrics(80)) if os.name == 'nt' else 1
        self.monitor_label = ttk.Label(card, text=t('monitor'), style='Card.TLabel')
        self.monitor_label.grid(row=2, column=0, sticky='w')
        self.monitor = ttk.Combobox(card, values=tuple(f'{t("monitor")} {i+1}' for i in range(count)), state='readonly')
        self.monitor.current(min(count - 1, max(0, self.settings['monitor'])))
        self.monitor.grid(row=2, column=1, sticky='ew', pady=4)
        self.window = ttk.Combobox(card, state='readonly')
        self.window.grid(row=2, column=1, sticky='ew', pady=4)
        self.refresh = PillButton(card, text=t('refresh'), command=self.refresh_windows, surface=CARD)
        self.refresh.grid(row=2, column=2, padx=(8, 0))
        self.source_hint = ttk.Label(card, style='Card.TLabel', foreground=MUTED)
        self.source_hint.grid(row=3, columnspan=3, sticky='w', pady=(6, 0))
        self.sources()
        row = ttk.Frame(outer)
        row.pack(fill='x', pady=13)
        self.summary = ttk.Label(row, style='Muted.TLabel')
        self.summary.pack(side='left')
        self.settings_button = PillButton(row, text=t('settings'), command=self.open_settings)
        self.settings_button.pack(side='right')
        self.audio_summary = ttk.Label(outer, style='Muted.TLabel', wraplength=590)
        self.audio_summary.pack(anchor='w', pady=(0, 8))
        self.update_summary()
        meter = ttk.Frame(outer, style='Card.TFrame', padding=13)
        meter.pack(fill='x')
        self.timer = tk.StringVar(value='00:00:00')
        self.status = tk.StringVar(value=t('ready') if not self.conflicts else f'{t("hotkey")}: {", ".join(self.conflicts)}')
        ttk.Label(meter, textvariable=self.timer, style='Time.TLabel').pack(side='left')
        self.toggle_button = PillButton(meter, text=t('start'), command=self.toggle, primary=True, surface=CARD)
        self.toggle_button.pack(side='right')
        self.replay_button = PillButton(meter, text=t('save_clip'), command=self.save_replay, surface=CARD, state='disabled')
        self.replay_button.pack(side='right', padx=(0, 8))
        ttk.Label(outer, textvariable=self.status, wraplength=640).pack(fill='x', pady=13)
        footer = ttk.Frame(outer)
        footer.pack(side='bottom', fill='x')
        PillButton(footer, text=t('clips'), command=self.clips).pack(side='left')
        PillButton(footer, text=t('folder'), command=self.open_folder).pack(side='left', padx=7)
        self.recover_button = PillButton(footer, text=t('recover'), command=self.recover_clips)
        self.recover_button.pack(side='left')
        self.report_button = PillButton(footer, text=t('report'), command=self.copy_report,
                                        state='normal' if self.last_report else 'disabled')
        self.report_button.pack(side='right')

    def select(self, master, row, title, values, index=0):
        ttk.Label(master, text=title, style='Card.TLabel' if master.cget('style') == 'Card.TFrame' else 'TLabel').grid(
            row=row, column=0, sticky='w', pady=4, padx=(0, 12))
        box = ttk.Combobox(master, values=values, state='readonly', width=26)
        box.current(index)
        box.grid(row=row, column=1, sticky='ew', pady=4)
        return box

    def sources(self):
        if self.capture.current() == 1:
            self.monitor.grid_remove()
            self.monitor_label.grid_remove()
            self.window.grid()
            self.refresh.grid()
            self.refresh_windows()
            self.source_hint.configure(text='')
        else:
            self.window.grid_remove()
            self.refresh.grid_remove()
            self.monitor_label.grid()
            self.monitor.grid()
            self.source_hint.configure(text=self.t('display_hint'))

    def refresh_windows(self):
        selected = self.window.get()
        self.windows = visible_windows()
        self.window.configure(values=[item.title for item in self.windows])
        if self.windows:
            self.window.current(next((i for i, w in enumerate(self.windows) if w.title == selected), 0))
        else:
            self.window.set('')

    def update_summary(self):
        x = self.settings
        height, fps, bitrate = (540, 30, 4) if x['encoder'] == 'cpu' else (x['height'], x['fps'], x['bitrate'])
        self.summary.configure(text=f'{height}p · {fps} FPS · {x["codec"].upper()} · {bitrate} Mbps')
        output = self.t('default_device') if x['device'] is None else self.audio_device_names.get(
            x['device'], self.t('audio_selected'))
        if not x['sound']:
            output = self.t('audio_off')
        self.audio_summary.configure(text=f'{self.t("audio")} · {output}')

    def persist(self):
        try:
            save(self.settings)
        except OSError as exc:
            self.status.set(str(exc))

    def store_main(self):
        self.settings['mode'] = self.modes[max(0, self.mode.current())]
        self.settings['capture'] = self.captures[max(0, self.capture.current())]
        self.settings['monitor'] = max(0, self.monitor.current())

    def set_start_label(self, key, enabled):
        self.toggle_button.text = self.t(key)
        self.toggle_button.set_enabled(enabled)

    def lock(self, value):
        for box in (self.mode, self.capture, self.window, self.monitor):
            box.configure(state='disabled' if value else 'readonly')
        self.settings_button.set_enabled(not value)
        self.refresh.set_enabled(not value)
        self.recover_button.set_enabled(not value)

    def toggle(self):
        if self.modal is not None or self.recovering:
            return
        if self.audio_testing:
            self.status.set(self.t('audio_probe_play'))
            return
        if self.session.busy:
            self.session.stop()
            self.status.set(self.t('saving'))
            self.set_start_label('stop', False)
            return
        if not self.ffmpeg:
            messagebox.showerror('AltCapture', self.t('missing'))
            return
        is_window = self.capture.current() == 1
        index = self.window.current()
        if is_window and not 0 <= index < len(self.windows):
            messagebox.showinfo('AltCapture', self.t('no_window'))
            return
        self.store_main()
        self.persist()
        x = self.settings
        monitor = None if is_window else x['monitor']
        wgc = self.has_wgc and (x['backend'] == 'wgc' or (x['backend'] == 'auto' and is_window))
        encoder = {'auto':None, 'cpu':'libx264'}.get(x['encoder'], f'{x["codec"]}_{x["encoder"]}')
        options = Options(
            Path(x['folder']), window=self.windows[index] if is_window else None,
            monitor=monitor, wgc=wgc, cursor=x['cursor'], fps=x['fps'], height=x['height'],
            codec=x['codec'], encoder=encoder, rate_control=x['control'], bitrate=x['bitrate'],
            vivid=x['vivid'], sound=x['sound'], device=x['device'], gain=x['gain'], delay_ms=x['delay'],
            replay=x['mode'] == 'replay', seconds=x['seconds'], max_mib=x['limit'], clear=x['clear'])
        self.timer.set('00:00:00')
        self.status.set(self.t('starting'))
        self.lock(True)
        self.set_start_label('stop', True)
        self.session.start(self.ffmpeg, options)

    def save_replay(self):
        if self.modal is None and self.replaying and self.session.busy:
            self.session.save_replay()

    def recover_clips(self):
        if self.session.busy or self.modal is not None:
            return
        if not self.ffmpeg:
            messagebox.showerror('AltCapture', self.t('missing'))
            return
        self.recovering = True
        self.lock(True)
        self.set_start_label('start', False)
        self.status.set(self.t('recovering'))
        self.session.recover(self.ffmpeg, Path(self.settings['folder']))

    def poll(self):
        for events, handler in ((self.keys_queue, self.handle_key), (self.session.events, self.handle_session)):
            try:
                while True:
                    event, value = events.get_nowait()
                    handler(event, value)
            except queue.Empty:
                pass
        if self.started is not None:
            elapsed = int(time.monotonic() - self.started)
            self.timer.set(f'{elapsed//3600:02d}:{elapsed//60%60:02d}:{elapsed%60:02d}')
        self.root.after(100, self.poll)

    def handle_key(self, event, value):
        if event == 'toggle':
            self.toggle()
        elif event == 'save_replay':
            self.save_replay()
        elif event == 'conflict':
            self.conflicts.append(value)
            self.status.set(f'{self.t("hotkey")}: {", ".join(self.conflicts)}')

    def handle_session(self, event, value):
        if event == 'probe':
            self.status.set(f'{self.t("starting")} {value}')
        elif event == 'audio':
            self.status.set(f'{self.t("starting")} {self.t("audio")}')
        elif event == 'active':
            self.replaying, detail = value
            self.audio_interrupted = False
            self.started = time.monotonic()
            self.replay_button.set_enabled(self.replaying)
            self.status.set(f'{self.t("buffering" if self.replaying else "recording")} · {detail}')
        elif event == 'audio_interrupted':
            self.audio_interrupted = True
            warning = self.t('audio_interrupted')
            if self.started is not None:
                warning = f'{self.t("buffering" if self.replaying else "recording")} · {warning}'
            self.status.set(warning)
        elif event == 'low_space':
            self.status.set(self.t('low_space'))
        elif event == 'finalizing':
            self.started = None
            self.replaying = False
            self.replay_button.set_enabled(False)
            self.set_start_label('stop', False)
        elif event in ('done', 'replay_saved'):
            path, fps, self.last_report = value
            summary = f' · {fps:.1f} FPS' if fps is not None else ''
            warning = f' · {self.t("audio_interrupted")}' if self.audio_interrupted else ''
            self.status.set(f'{self.t("saved")} · {path.name}{summary}{warning}')
            self.report_button.set_enabled(True)
        elif event == 'replay_empty':
            self.status.set(self.t('replay_empty'))
        elif event == 'recovery_done':
            paths, failed = value
            message = self.t('recovered').format(count=len(paths)) if paths else self.t('recover_none')
            if failed:
                message += ' · ' + self.t('recover_failed').format(count=failed)
            self.status.set(message)
        elif event in ('error', 'replay_failed'):
            self.status.set(self.t('issue'))
            messagebox.showerror('AltCapture', value)
        if event in ('done', 'error', 'idle', 'recovery_done'):
            self.started = None
            self.replaying = False
            self.recovering = False
            self.lock(False)
            self.set_start_label('start', True)
            if event == 'idle':
                self.status.set(self.t('ready'))

    def open_settings(self):
        self.store_main()
        t = self.t
        root = self.modal = tk.Toplevel(self.root)
        root.title(t('settings'))
        root.transient(self.root)
        root.grab_set()
        panel = ttk.Frame(root, padding=16)
        panel.pack(fill='both', expand=True)
        tabs = ttk.Notebook(panel)
        tabs.pack(fill='both', expand=True)
        sections = {}
        for key in ('video', 'audio', 'buffer', 'general'):
            tab = ttk.Frame(tabs, padding=14)
            tab.columnconfigure(1, weight=1)
            tabs.add(tab, text=t(key))
            sections[key] = tab
        variables = {}

        def combo(tab, row, key, values):
            ids, names = zip(*values)
            index = ids.index(self.settings[key]) if self.settings[key] in ids else 0
            box = self.select(tab, row, t(key), names, index)
            variables[key] = lambda: ids[box.current()]
            return lambda value: box.current(ids.index(value))

        def number(tab, row, key, increment=1):
            minimum, maximum = RANGES[key]
            ttk.Label(tab, text=t(key)).grid(row=row, column=0, sticky='w', padx=(0, 12), pady=5)
            field = ttk.Spinbox(tab, from_=minimum, to=maximum, increment=increment, width=10)
            field.set(self.settings[key])
            field.grid(row=row, column=1, sticky='w', pady=5)
            def checked():
                result = int(field.get())
                if not minimum <= result <= maximum:
                    raise ValueError(key)
                return result
            variables[key] = checked
            return field.set

        def check(tab, row, key, label=None):
            var = tk.BooleanVar(root, value=self.settings[key])
            ttk.Checkbutton(tab, text=t(label or key), variable=var).grid(row=row, columnspan=2, sticky='w', pady=5)
            variables[key] = var.get

        video = sections['video']
        def linked_combo(row, key, label, values):
            index = values.index(self.settings[key]) if self.settings[key] in values else 0
            box = self.select(video, row, t(label), [f'{x}p' if key=='height' else str(x) for x in values], index)
            variables[key] = lambda: values[box.current()]
            return lambda value: box.current(values.index(value))
        preset_fields = {
            'height': linked_combo(0, 'height', 'resolution', CHOICES['height']),
            'fps': linked_combo(1, 'fps', 'fps', CHOICES['fps']),
            'control': combo(video, 2, 'control', [('vbr','VBR'), ('cbr','CBR')]),
            'bitrate': number(video, 3, 'bitrate'),
            'codec': combo(video, 4, 'codec', [('h264','H.264'), ('hevc','HEVC / H.265')]),
            'encoder': combo(video, 5, 'encoder', [('auto',t('automatic')), ('qsv','Intel Quick Sync'),
                            ('nvenc','NVIDIA NVENC'), ('amf','AMD AMF'), ('cpu','CPU (x264)')]),
        }
        backends = [('auto',t('automatic')), ('compatible',f'{t("compatible")} (DXGI / GDI)')]
        if self.has_wgc:
            backends.append(('wgc','Windows Graphics Capture'))
        preset_fields['backend'] = combo(video, 6, 'backend', backends)
        check(video, 7, 'cursor', 'include_cursor')
        check(video, 8, 'vivid')
        ttk.Label(video, text=t('cpu_hint'), style='Muted.TLabel').grid(row=9, columnspan=2, sticky='w')
        def use_gameplay_preset():
            for key, value in GAMEPLAY_PRESET.items():
                preset_fields[key](value)
        PillButton(video, text=t('preset_gameplay'), command=use_gameplay_preset).grid(
            row=10, columnspan=2, sticky='w', pady=(8, 0))

        audio = sections['audio']
        check(audio, 0, 'sound', 'desktop_audio')
        devices = [(None,t('default_device'))]
        try:
            raw = subprocess.check_output([worker_python(), str(BASE/'audio_capture.py'), '--outputs'],
                                          stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                          creationflags=FLAGS, timeout=4)
            devices += [(idx,name) for idx,name in json.loads(raw)]
            self.audio_device_names = dict(devices)
            self.update_summary()
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        combo(audio, 1, 'device', devices)
        number(audio, 2, 'gain')
        number(audio, 3, 'delay', increment=10)
        ttk.Label(audio, text=t('audio_hint'), wraplength=450).grid(row=4, columnspan=2, sticky='w', pady=10)
        self.add_audio_probe(audio, variables['device'], variables['gain'])

        buffer = sections['buffer']
        number(buffer, 0, 'seconds')
        number(buffer, 1, 'limit', increment=16)
        check(buffer, 2, 'clear')
        ttk.Label(buffer, text=t('buffer_hint'), wraplength=450).grid(row=3, columnspan=2, sticky='w', pady=10)

        general = sections['general']
        combo(general, 0, 'language', list(LANGUAGES.items()))
        folder = tk.StringVar(root, value=self.settings['folder'])
        ttk.Label(general, text=t('recordings')).grid(row=1, column=0, sticky='w', pady=5)
        ttk.Entry(general, textvariable=folder, width=41).grid(row=1, column=1, sticky='ew')
        def browse():
            selected = filedialog.askdirectory(parent=root, initialdir=folder.get())
            if selected:
                folder.set(selected)
        PillButton(general, text=t('choose'), command=browse).grid(row=2, column=1, sticky='e', pady=7)
        variables['folder'] = lambda: folder.get().strip() or DEFAULTS['folder']
        self.add_update_controls(general, row=3)

        def close():
            self.modal = None
            root.destroy()

        def commit():
            try:
                settings = {key: getter() for key, getter in variables.items()}
            except ValueError:
                messagebox.showerror('AltCapture', t('invalid'), parent=root)
                return
            if settings['encoder'] == 'cpu':
                settings['codec'] = 'h264'
            self.settings.update(settings)
            self.persist()
            self.t = translator(self.settings['language'])
            close()
            self.build()
        PillButton(panel, text=t('save'), command=commit, primary=True).pack(anchor='e', pady=(10, 0))
        root.protocol('WM_DELETE_WINDOW', close)
        root.bind('<Escape>', lambda _: close())

    def add_update_controls(self, tab, row):
        t = self.t
        results = queue.SimpleQueue()
        page = RELEASES_PAGE
        status = tk.StringVar(tab, value=t('update_installed').format(version=VERSION))
        ttk.Label(tab, textvariable=status, wraplength=450).grid(row=row, columnspan=2, sticky='w', pady=(12, 5))
        actions = ttk.Frame(tab)
        actions.grid(row=row + 1, columnspan=2, sticky='w')

        def check():
            try:
                results.put((True, check_for_update()))
            except (OSError, ValueError, HTTPException):
                results.put((False, None))

        def poll():
            nonlocal page
            if not tab.winfo_exists():
                return
            try:
                ok, tag = results.get_nowait()
            except queue.Empty:
                self.root.after(125, poll)
                return
            page = f'{RELEASES_PAGE}/tag/{tag}' if tag else RELEASES_PAGE
            if not ok:
                status.set(t('update_error'))
            elif tag:
                status.set(t('update_available').format(version=tag[1:]))
            else:
                status.set(t('update_current'))
            button.set_enabled(True)

        def start():
            button.set_enabled(False)
            status.set(t('update_checking'))
            threading.Thread(target=check, daemon=True).start()
            self.root.after(125, poll)

        def open_releases():
            try:
                if webbrowser.open(page):
                    return
            except (OSError, webbrowser.Error):
                pass
            status.set(t('update_browser_error'))

        button = PillButton(actions, text=t('update_check'), command=start)
        button.pack(side='left')
        PillButton(actions, text=t('update_releases'), command=open_releases).pack(side='left', padx=(7, 0))

    def add_audio_probe(self, tab, read_device, read_gain):
        t = self.t
        results = queue.SimpleQueue()
        status = tk.StringVar(tab, value='')
        level = tk.IntVar(tab, value=0)
        ttk.Progressbar(tab, maximum=100, variable=level, length=200).grid(row=5, column=1, sticky='w')
        ttk.Label(tab, textvariable=status, wraplength=460).grid(
            row=6, columnspan=2, sticky='w', pady=(5, 0))

        def check(device, gain):
            try:
                value = 'default' if device is None else str(device)
                raw = subprocess.check_output([worker_python(), str(BASE / 'audio_capture.py'), '--test-output', value],
                                              stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                              creationflags=FLAGS, timeout=6)
                peak = json.loads(raw)
                if type(peak) is not int or not 0 <= peak <= 100:
                    raise ValueError('Invalid audio level.')
                results.put(round(peak * gain / 100))
            except (OSError, ValueError, subprocess.SubprocessError):
                results.put(None)

        def poll():
            try:
                peak = results.get_nowait()
            except queue.Empty:
                self.root.after(125, poll)
                return
            self.audio_testing = False
            if not tab.winfo_exists():
                return
            level.set(peak or 0)
            if peak is None:
                status.set(t('audio_probe_error'))
            elif peak:
                status.set(t('audio_probe_level').format(level=peak))
            else:
                status.set(t('audio_probe_silent'))
            button.set_enabled(True)

        def start():
            if self.audio_testing:
                return
            try:
                device, gain = read_device(), read_gain()
            except ValueError:
                status.set(t('invalid'))
                return
            self.audio_testing = True
            button.set_enabled(False)
            status.set(t('audio_probe_play'))
            level.set(0)
            threading.Thread(target=check, args=(device, gain), daemon=True).start()
            self.root.after(125, poll)

        button = PillButton(tab, text=t('audio_probe'), command=start)
        button.grid(row=5, column=0, sticky='w', padx=(0, 8))

    def open_folder(self):
        try:
            folder = Path(self.settings['folder'])
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(folder)
        except OSError as exc:
            messagebox.showerror('AltCapture', str(exc))

    def copy_report(self):
        if self.last_report:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.last_report)
            self.status.set(self.t('report_copied'))

    def clips(self):
        t = self.t
        window = tk.Toplevel(self.root)
        window.title(t('clips'))
        window.geometry('670x380')
        window.configure(bg=BG)
        folder = Path(self.settings['folder'])
        clips = sorted(folder.glob('AltCapture_*.mp4'), reverse=True)
        content = ttk.Frame(window, padding=14)
        content.pack(fill='both', expand=True)
        if not clips:
            ttk.Label(content, text=t('empty')).pack(anchor='w', pady=7)
        listing = tk.Listbox(content, bg=FIELD, fg=TEXT, relief='flat', selectbackground=TEXT, selectforeground=BG)
        listing.pack(fill='both', expand=True)
        for clip in clips:
            listing.insert('end', clip.name)
        def play_clip(event=None):
            selected = listing.curselection()
            if selected:
                try:
                    os.startfile(clips[selected[0]])
                except OSError as exc:
                    messagebox.showerror('AltCapture', str(exc), parent=window)
        listing.bind('<Double-1>', play_clip)
        buttons = ttk.Frame(content)
        buttons.pack(fill='x', pady=(8, 0))
        PillButton(buttons, text=t('play'), command=play_clip).pack(side='left')
        PillButton(buttons, text=t('folder'), command=self.open_folder).pack(side='right')

    def close(self):
        if self.session.busy:
            messagebox.showinfo('AltCapture', self.t('quit_wait'))
            return
        self.keys.close()
        self.root.destroy()


def main():
    if os.name == 'nt':
        os.environ.setdefault('TCL_LIBRARY', str(BASE.parent/'runtime'/'tcl'/'tcl8.6'))
        os.environ.setdefault('TK_LIBRARY', str(BASE.parent/'runtime'/'tcl'/'tk8.6'))
        ctypes.windll.user32.SetProcessDPIAware()
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('AltF4.AltCapture')
    root = tk.Tk()
    root.withdraw()
    app = App(root)
    if '--verify-install' in sys.argv:
        app.keys.close()
        root.destroy()
        Path(sys.argv[sys.argv.index('--verify-install') + 1]).write_text(
            json.dumps({'version': VERSION, 'tk': tk.TkVersion, 'ffmpeg': bool(app.ffmpeg), 'language': app.settings['language']}))
        return
    def show():
        root.deiconify()
        root.lift()
    play(root, BASE, show)
    root.mainloop()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        if os.name != 'nt':
            raise
        import traceback
        from config import APP_DIR
        APP_DIR.mkdir(exist_ok=True, parents=True)
        log = APP_DIR / 'startup-error.txt'
        log.write_text(traceback.format_exc(), encoding='utf-8')
        ctypes.windll.user32.MessageBoxW(None, f'AltCapture: {log}', 'AltCapture', 0x10)
        sys.exit(1)
