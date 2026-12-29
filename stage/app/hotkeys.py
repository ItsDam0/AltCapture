"""Win32 key registrations on a thread with a dedicated message queue."""
import ctypes
import os
import threading
from ctypes import wintypes


class Hotkeys:
    def __init__(self, events):
        self.thread_id = 0
        if os.name == 'nt':
            self.thread = threading.Thread(target=self.run, args=(events,), daemon=True)
            self.thread.start()

    def run(self, events):
        user32 = ctypes.windll.user32
        self.thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
        msg = wintypes.MSG()
        user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
        bindings = {1: (0x78, 'toggle'), 2: (0x79, 'save_replay')}
        active = []
        for key_id, (key, name) in bindings.items():
            if user32.RegisterHotKey(None, key_id, 0x4000, key):
                active.append(key_id)
            else:
                events.put(('conflict', 'F9' if key_id == 1 else 'F10'))
        try:
            while active and user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == 0x0312 and msg.wParam in bindings:
                    events.put((bindings[msg.wParam][1], None))
        finally:
            for key_id in active:
                user32.UnregisterHotKey(None, key_id)
            self.thread_id = 0

    def close(self):
        if self.thread_id:
            ctypes.windll.user32.PostThreadMessageW(self.thread_id, 0x12, 0, 0)
