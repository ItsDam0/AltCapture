"""Fade in and out the original leaf plus the AltCapture wordmark."""
import tkinter as tk


def play(root, base, on_done):
    splash = tk.Toplevel(root)
    splash.overrideredirect(True)
    splash.configure(bg='#151515')
    splash.attributes('-topmost', True, '-alpha', 0.0)
    width, height = 352, 306
    x = (splash.winfo_screenwidth() - width) // 2
    y = (splash.winfo_screenheight() - height) // 2
    splash.geometry(f'{width}x{height}+{x}+{y}')
    try:
        leaf = tk.PhotoImage(master=splash, file=str(base/'icono.png')).subsample(2)
        name = tk.PhotoImage(master=splash, file=str(base/'wordmark.png'))
    except tk.TclError:
        splash.destroy()
        on_done()
        return
    tk.Label(splash, image=leaf, bg='#151515', borderwidth=0).pack(pady=(48, 22))
    tk.Label(splash, image=name, bg='#151515', borderwidth=0).pack()
    job = None
    ended = False

    def finish(event=None):
        nonlocal ended
        if ended:
            return
        ended = True
        if job is not None:
            splash.after_cancel(job)
        splash.destroy()
        on_done()

    def frame(index):
        nonlocal job
        if index > 26:
            finish()
            return
        splash.attributes('-alpha', min(1, index / 8, max(0, (26 - index) / 8)))
        # Keep the image objects alive until the splash goes away.
        _logos = leaf, name
        job = splash.after(35, frame, index + 1)

    splash.bind('<Button-1>', finish)
    splash.bind('<Escape>', finish)
    frame(0)
