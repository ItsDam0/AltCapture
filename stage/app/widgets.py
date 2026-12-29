"""Rounded controls for the recorder's Tk interface."""
import tkinter as tk
from tkinter import font


class PillButton(tk.Canvas):
    def __init__(self, parent, text, command, state='normal', surface='#151515', primary=False):
        self.text = text
        self.action = command
        self.button_state = state
        self.primary = primary
        self.label_font = font.Font(root=parent, family='Segoe UI', size=10, weight='bold')
        self.button_width = max(80, self.label_font.measure(text) + 28)
        super().__init__(parent, width=self.button_width, height=36, bd=0,
                         highlightthickness=0, background=surface, takefocus=int(state != 'disabled'))
        self.bind('<Button-1>', self.invoke)
        self.bind('<Return>', self.invoke)
        self.bind('<space>', self.invoke)
        self.bind('<Enter>', lambda event: self.draw(True))
        self.bind('<Leave>', lambda event: self.draw())
        self.bind('<FocusIn>', lambda event: self.draw(True))
        self.bind('<FocusOut>', lambda event: self.draw())
        self.draw()

    def draw(self, highlight=False):
        self.delete('all')
        width = self.button_width
        disabled = self.button_state == 'disabled'
        if disabled:
            color, text_color = '#2c2c2c', '#999999'
        elif self.primary:
            color, text_color = ('#ffffff' if highlight else '#eeeeee'), '#151515'
        else:
            color, text_color = ('#4a4a4a' if highlight else '#353535'), '#f5f5f5'
        self.create_oval(0, 0, 36, 36, fill=color, outline='')
        self.create_oval(width-36, 0, width, 36, fill=color, outline='')
        self.create_rectangle(18, 0, width-18, 36, fill=color, outline='')
        self.create_text(width/2, 18, text=self.text, font=self.label_font,
                         fill=text_color)

    def set_enabled(self, enabled):
        self.button_state = 'normal' if enabled else 'disabled'
        self.configure(takefocus=int(enabled))
        self.draw()

    def invoke(self, event=None):
        if self.button_state != 'disabled':
            self.action()
