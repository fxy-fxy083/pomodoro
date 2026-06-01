import tkinter as tk
from tkinter import ttk, messagebox
import winsound

class PomodoroApp(tk.Tk):
    WORK_SEC = 25 * 60
    SHORT_BREAK_SEC = 5 * 60
    LONG_BREAK_SEC = 15 * 60
    POMODOROS_PER_LONG_BREAK = 4

    BG = "#1e1e2e"
    TEXT = "#cdd6f4"
    TEXT_DIM = "#6c7086"
    RING_TRACK = "#313244"
    FOCUS_COLOR = "#f38ba8"
    BREAK_COLOR = "#a6e3a1"
    BTN_START = "#89b4fa"
    BTN_PAUSE = "#f9e2af"
    BTN_BG = "#45475a"

    def __init__(self):
        super().__init__()

        self.title("番茄钟")
        self.geometry("400x530")
        self.resizable(False, False)
        self.configure(bg=self.BG)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.attributes("-topmost", True)

        self.remaining_sec = self.WORK_SEC
        self.total_sec = self.WORK_SEC
        self.running = False
        self.paused_by_user = False
        self.session_count = 0
        self.current_phase = "focus"
        self._after_id = None

        self._build_ui()
        self._update_display()

        self.bind("<space>", lambda e: self._toggle())
        self.bind("<KeyPress-r>", lambda e: self._reset())
        self.bind("<KeyPress-R>", lambda e: self._reset())

    def _build_ui(self):
        title = tk.Label(
            self, text="番茄钟",
            font=("Segoe UI", 16, "bold"),
            bg=self.BG, fg=self.TEXT
        )
        title.pack(pady=(20, 5))

        canvas_size = 300
        self.canvas = tk.Canvas(
            self, width=canvas_size, height=canvas_size,
            bg=self.BG, highlightthickness=0
        )
        self.canvas.pack(pady=(5, 0))

        pad = 16
        x0, y0 = pad, pad
        x1, y1 = canvas_size - pad, canvas_size - pad

        # Track ring
        self.canvas.create_oval(
            x0, y0, x1, y1,
            outline=self.RING_TRACK, width=14,
        )
        # Progress arc
        self.progress_arc = self.canvas.create_arc(
            x0, y0, x1, y1,
            start=90, extent=0,
            outline=self.FOCUS_COLOR, width=14,
            style="arc",
        )
        # Time text
        self.time_text = self.canvas.create_text(
            canvas_size // 2, canvas_size // 2 - 12,
            text="25:00",
            font=("Segoe UI", 44, "bold"),
            fill=self.TEXT,
        )
        # Phase label
        self.phase_text = self.canvas.create_text(
            canvas_size // 2, canvas_size // 2 + 32,
            text="专注",
            font=("Segoe UI", 13),
            fill=self.FOCUS_COLOR,
        )

        # Session dots
        self.dots_frame = tk.Frame(self, bg=self.BG)
        self.dots_frame.pack(pady=(12, 5))
        self._update_dots()

        # Buttons
        btn_frame = tk.Frame(self, bg=self.BG)
        btn_frame.pack(pady=(5, 10))

        self.toggle_btn = tk.Button(
            btn_frame, text="▶  开始",
            font=("Segoe UI", 13, "bold"),
            bg=self.BTN_START, fg=self.BG,
            activebackground=self.BTN_START, activeforeground=self.BG,
            relief=tk.FLAT, padx=32, pady=8,
            cursor="hand2", borderwidth=0,
            command=self._toggle,
        )
        self.toggle_btn.pack(side=tk.LEFT, padx=6)

        self.reset_btn = tk.Button(
            btn_frame, text="↺  重置",
            font=("Segoe UI", 13),
            bg=self.BTN_BG, fg=self.TEXT,
            activebackground=self.BTN_BG, activeforeground=self.TEXT,
            relief=tk.FLAT, padx=24, pady=8,
            cursor="hand2", borderwidth=0,
            command=self._reset,
        )
        self.reset_btn.pack(side=tk.LEFT, padx=6)

        # Topmost checkbox
        self.topmost_var = tk.BooleanVar(value=True)
        cb = tk.Checkbutton(
            self, text="窗口置顶",
            variable=self.topmost_var,
            command=self._toggle_topmost,
            font=("Segoe UI", 10),
            bg=self.BG, fg=self.TEXT_DIM,
            selectcolor=self.BG,
            activebackground=self.BG, activeforeground=self.TEXT,
        )
        cb.pack(pady=(8, 5))

        # Shortcut hint
        hint = tk.Label(
            self, text="空格键 开始/暂停  ·  R 重置",
            font=("Segoe UI", 9),
            bg=self.BG, fg=self.TEXT_DIM,
        )
        hint.pack(pady=(0, 15))

    def _update_dots(self):
        for w in self.dots_frame.winfo_children():
            w.destroy()

        for i in range(self.POMODOROS_PER_LONG_BREAK):
            filled = i < (self.session_count % self.POMODOROS_PER_LONG_BREAK)
            color = self.FOCUS_COLOR if filled else self.RING_TRACK
            dot = tk.Label(
                self.dots_frame, text="●",
                font=("Segoe UI", 16),
                bg=self.BG, fg=color,
            )
            dot.pack(side=tk.LEFT, padx=4)

    def _get_phase_info(self):
        if self.current_phase == "focus":
            return self.WORK_SEC, "专注", self.FOCUS_COLOR
        elif self.current_phase == "short_break":
            return self.SHORT_BREAK_SEC, "短休", self.BREAK_COLOR
        else:
            return self.LONG_BREAK_SEC, "长休", self.BREAK_COLOR

    def _update_display(self):
        total, label, color = self._get_phase_info()

        # Progress arc
        fraction = self.remaining_sec / total if total > 0 else 0
        extent = -360 * fraction
        self.canvas.itemconfig(self.progress_arc, extent=extent, outline=color)

        # Time
        m, s = divmod(self.remaining_sec, 60)
        self.canvas.itemconfig(self.time_text, text=f"{m:02d}:{s:02d}")

        # Phase label
        self.canvas.itemconfig(self.phase_text, text=label, fill=color)

        # Button
        if self.running:
            self.toggle_btn.config(text="⏸  暂停", bg=self.BTN_PAUSE, fg=self.BG)
        else:
            self.toggle_btn.config(text="▶  开始", bg=self.BTN_START, fg=self.BG)

        self._update_dots()

    def _tick(self):
        if not self.running:
            return

        self.remaining_sec -= 1
        self._update_display()

        if self.remaining_sec <= 0:
            self.running = False
            self._notify()
            self._advance_phase()
        else:
            self._after_id = self.after(1000, self._tick)

    def _toggle(self):
        if self.running:
            self.running = False
            self.paused_by_user = True
            if self._after_id:
                self.after_cancel(self._after_id)
                self._after_id = None
        else:
            self.running = True
            self._after_id = self.after(200, self._tick)
        self._update_display()

    def _reset(self):
        self.running = False
        self.paused_by_user = False
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None
        total, _, _ = self._get_phase_info()
        self.remaining_sec = total
        self.total_sec = total
        self._update_display()

    def _advance_phase(self):
        if self.current_phase == "focus":
            self.session_count += 1
            if self.session_count % self.POMODOROS_PER_LONG_BREAK == 0:
                self.current_phase = "long_break"
            else:
                self.current_phase = "short_break"
        else:
            self.current_phase = "focus"

        total, _, _ = self._get_phase_info()
        self.remaining_sec = total
        self.total_sec = total
        self.paused_by_user = False
        self._update_display()

    def _notify(self):
        try:
            winsound.MessageBeep(0xFFFFFFFF)
        except Exception:
            pass

        phase_name = {"focus": "专注", "short_break": "短休", "long_break": "长休"}
        next_phase = phase_name.get(self._next_phase_name(), "下一阶段")
        self.attributes("-topmost", True)
        self.lift()
        self.focus_force()
        messagebox.showinfo(
            "番茄钟",
            f"{phase_name[self.current_phase]}时间结束！\n\n下一阶段: {next_phase}",
            parent=self,
        )

    def _next_phase_name(self):
        if self.current_phase == "focus":
            n = self.session_count + 1
            if n % self.POMODOROS_PER_LONG_BREAK == 0:
                return "long_break"
            return "short_break"
        return "focus"

    def _toggle_topmost(self):
        self.attributes("-topmost", self.topmost_var.get())

    def _on_close(self):
        if self._after_id:
            self.after_cancel(self._after_id)
        self.destroy()


if __name__ == "__main__":
    app = PomodoroApp()
    app.mainloop()
