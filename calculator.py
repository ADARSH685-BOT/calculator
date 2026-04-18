import tkinter as tk
import math

# ── Palette ──────────────────────────────────────────────────────────────────
BG        = "#0d0d14"
DISP_BG   = "#11111c"
DISP_FG   = "#e8e0ff"
HIST_FG   = "#6b5fa0"
MEM_FG    = "#38bdf8"
ERR_FG    = "#f87171"

BTN_NUM   = ("#181828", "#ffffff")   # bg, fg
BTN_OP    = ("#2d1f5e", "#a78bfa")
BTN_FN    = ("#0f2d1f", "#6ee7b7")
BTN_CLR   = ("#2d0f0f", "#f87171")
BTN_EQ    = ("#5b21b6", "#ffffff")
BTN_MEM   = ("#0f1f3a", "#38bdf8")
BTN_TAB_A = ("#2d1f5e", "#c4b5fd")  # active tab
BTN_TAB_I = ("#181828", "#6b5fa0")  # inactive tab

FONT_DISP  = ("Consolas", 36, "bold")
FONT_HIST  = ("Consolas", 11)
FONT_MEM   = ("Consolas", 11)
FONT_BTN   = ("Consolas", 14, "bold")
FONT_SMBTN = ("Consolas", 12, "bold")


class Calculator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Calculator")
        self.resizable(False, False)
        self.configure(bg=BG)

        # State
        self._cur   = "0"
        self._prev  = None
        self._op    = None
        self._wait  = False   # waiting for second operand
        self._err   = False
        self._mem   = None
        self._hist  = []      # list of (expr, result) strings
        self._expr  = ""      # expression shown above display
        self._mode  = "STD"

        self._build()
        self.bind("<Key>", self._key)

    # ── Build UI ─────────────────────────────────────────────────────────────
    def _build(self):
        # Tab bar
        self._tab_frame = tk.Frame(self, bg=BG)
        self._tab_frame.pack(fill="x", padx=10, pady=(10, 0))
        self._tab_btns = {}
        for mode in ("STD", "SCI", "PCT", "HIST"):
            b = tk.Button(self._tab_frame, text=mode, font=("Consolas", 12, "bold"),
                          relief="flat", bd=0, padx=14, pady=6, cursor="hand2",
                          command=lambda m=mode: self._set_mode(m))
            b.pack(side="left", padx=2)
            self._tab_btns[mode] = b

        # Display
        disp = tk.Frame(self, bg=DISP_BG, bd=0, highlightthickness=1,
                        highlightbackground="#2a2a40")
        disp.pack(fill="x", padx=10, pady=8)

        top_row = tk.Frame(disp, bg=DISP_BG)
        top_row.pack(fill="x", padx=10, pady=(6, 0))
        self._mem_lbl = tk.Label(top_row, text="", font=FONT_MEM,
                                 bg=DISP_BG, fg=MEM_FG, anchor="w")
        self._mem_lbl.pack(side="left")
        self._hist_lbl = tk.Label(top_row, text="", font=FONT_HIST,
                                  bg=DISP_BG, fg=HIST_FG, anchor="e")
        self._hist_lbl.pack(side="right")

        self._disp_lbl = tk.Label(disp, text="0", font=FONT_DISP,
                                  bg=DISP_BG, fg=DISP_FG, anchor="e",
                                  padx=10, pady=8)
        self._disp_lbl.pack(fill="x")

        # Memory bar
        mem_frame = tk.Frame(self, bg=BG)
        mem_frame.pack(fill="x", padx=10, pady=(0, 4))
        for fn in ("MC", "MR", "M+", "MS"):
            self._btn(mem_frame, fn, BTN_MEM, FONT_SMBTN,
                      lambda f=fn: self._mem(f)).pack(side="left", expand=True,
                                                       fill="x", padx=2, pady=2)

        # Button area (swappable)
        self._btn_area = tk.Frame(self, bg=BG)
        self._btn_area.pack(fill="both", padx=10, pady=(0, 10))

        self._set_mode("STD")

    # ── Mode switching ────────────────────────────────────────────────────────
    def _set_mode(self, m):
        self._mode = m
        for mode, btn in self._tab_btns.items():
            bg, fg = BTN_TAB_A if mode == m else BTN_TAB_I
            btn.configure(bg=bg, fg=fg,
                          activebackground=bg, activeforeground=fg)

        for w in self._btn_area.winfo_children():
            w.destroy()

        if m == "HIST":
            self._build_hist_panel()
        else:
            if m == "SCI":
                self._build_sci_row()
            elif m == "PCT":
                self._build_pct_row()
            self._build_std_grid()

        self._disp()

    def _build_std_grid(self):
        rows = [
            [("AC", BTN_CLR), ("+/−", BTN_FN), ("%", BTN_FN), ("÷", BTN_OP)],
            [("7",  BTN_NUM), ("8",  BTN_NUM), ("9", BTN_NUM), ("×", BTN_OP)],
            [("4",  BTN_NUM), ("5",  BTN_NUM), ("6", BTN_NUM), ("−", BTN_OP)],
            [("1",  BTN_NUM), ("2",  BTN_NUM), ("3", BTN_NUM), ("+", BTN_OP)],
            [("0",  BTN_NUM, 2),               (".", BTN_NUM), ("=", BTN_EQ)],
        ]
        for r, row in enumerate(rows):
            c = 0
            for item in row:
                label, style = item[0], item[1]
                span = item[2] if len(item) > 2 else 1
                cmd = self._cmd_for(label)
                b = self._btn(self._btn_area, label, style, FONT_BTN, cmd)
                b.grid(row=r, column=c, columnspan=span,
                       sticky="nsew", padx=3, pady=3, ipady=10)
                c += span
        for i in range(4):
            self._btn_area.columnconfigure(i, weight=1)

    def _build_sci_row(self):
        sci_fns = [
            ("sin", "sin"), ("cos", "cos"), ("tan", "tan"), ("log", "log"),
            ("ln",  "ln"),  ("√x",  "sqrt"),("x²",  "sq"),  ("x³",  "cube"),
            ("1/x", "inv"), ("eˣ",  "exp"), ("|x|", "abs"), ("π",   "pi"),
        ]
        for i, (label, fn) in enumerate(sci_fns):
            b = self._btn(self._btn_area, label, BTN_FN, FONT_SMBTN,
                          lambda f=fn: self._sci(f))
            b.grid(row=i // 4, column=i % 4, sticky="nsew", padx=3, pady=3, ipady=6)
        # offset std grid rows
        self._std_row_offset = 3
        self._build_std_grid_offset(3)
        for i in range(4):
            self._btn_area.columnconfigure(i, weight=1)

    def _build_pct_row(self):
        shortcuts = [
            ("+5%", 1.05), ("+8%", 1.08), ("+10%", 1.10), ("+18%", 1.18),
            ("-5%", 0.95), ("-10%", 0.90), ("-25%", 0.75), ("-50%", 0.50),
        ]
        for i, (label, factor) in enumerate(shortcuts):
            b = self._btn(self._btn_area, label, BTN_FN, FONT_SMBTN,
                          lambda f=factor: self._pct(f))
            b.grid(row=i // 4, column=i % 4, sticky="nsew", padx=3, pady=3, ipady=6)
        self._build_std_grid_offset(2)
        for i in range(4):
            self._btn_area.columnconfigure(i, weight=1)

    def _build_std_grid_offset(self, offset):
        rows = [
            [("AC", BTN_CLR), ("+/−", BTN_FN), ("%", BTN_FN), ("÷", BTN_OP)],
            [("7",  BTN_NUM), ("8",  BTN_NUM), ("9", BTN_NUM), ("×", BTN_OP)],
            [("4",  BTN_NUM), ("5",  BTN_NUM), ("6", BTN_NUM), ("−", BTN_OP)],
            [("1",  BTN_NUM), ("2",  BTN_NUM), ("3", BTN_NUM), ("+", BTN_OP)],
            [("0",  BTN_NUM, 2),               (".", BTN_NUM), ("=", BTN_EQ)],
        ]
        for r, row in enumerate(rows):
            c = 0
            for item in row:
                label, style = item[0], item[1]
                span = item[2] if len(item) > 2 else 1
                cmd = self._cmd_for(label)
                b = self._btn(self._btn_area, label, style, FONT_BTN, cmd)
                b.grid(row=r + offset, column=c, columnspan=span,
                       sticky="nsew", padx=3, pady=3, ipady=10)
                c += span

    def _build_hist_panel(self):
        tk.Label(self._btn_area, text="Recent Calculations",
                 font=("Consolas", 12, "bold"), bg=BG, fg="#6b5fa0").pack(pady=(6, 4))
        if not self._hist:
            tk.Label(self._btn_area, text="No history yet",
                     font=("Consolas", 13), bg=BG, fg="#444466").pack(pady=20)
        else:
            for expr, result in self._hist[-6:][::-1]:
                row = tk.Frame(self._btn_area, bg="#11111c",
                               highlightthickness=1, highlightbackground="#2a2a40")
                row.pack(fill="x", pady=3, padx=4)
                tk.Label(row, text=expr, font=("Consolas", 11),
                         bg="#11111c", fg=HIST_FG, anchor="w", padx=8, pady=4).pack(fill="x")
                tk.Label(row, text="= " + result, font=("Consolas", 13, "bold"),
                         bg="#11111c", fg=DISP_FG, anchor="e", padx=8, pady=2).pack(fill="x")

    # ── Button factory ────────────────────────────────────────────────────────
    def _btn(self, parent, text, style, font, cmd):
        bg, fg = style
        # Hover colors: lighten bg slightly
        def _lighten(color):
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
            r = min(255, r + 30)
            g = min(255, g + 30)
            b = min(255, b + 30)
            return f"#{r:02x}{g:02x}{b:02x}"
        hover_bg = _lighten(bg)
        b = tk.Button(parent, text=text, font=font, bg=bg, fg=fg,
                      activebackground=hover_bg, activeforeground=fg,
                      relief="flat", bd=0, cursor="hand2", command=cmd)
        b.bind("<Enter>", lambda e, w=b, h=hover_bg: w.configure(bg=h))
        b.bind("<Leave>", lambda e, w=b, o=bg: w.configure(bg=o))
        return b

    def _cmd_for(self, label):
        if label.isdigit():          return lambda d=label: self._inp(d)
        if label == ".":             return self._dot
        if label == "AC":            return self.clear_all
        if label == "+/−":           return self._toggle_sign
        if label == "%":             return self._percent
        if label == "=":             return self.calc
        if label in ("+", "−", "×", "÷"): return lambda o=label: self._set_op(o)
        return lambda: None

    # ── Input handlers ────────────────────────────────────────────────────────
    def _inp(self, d):
        if self._err: self.clear_all()
        if self._wait:
            self._cur = d
            self._wait = False
        else:
            self._cur = d if self._cur == "0" else self._cur + d
        self._disp()

    def _dot(self):
        if self._err: self.clear_all()
        if self._wait: self._cur = "0."; self._wait = False; self._disp(); return
        if "." not in self._cur:
            self._cur += "."
        self._disp()

    def _set_op(self, op):
        if self._err: return
        cur = self._parse()
        if self._op and not self._wait:
            res = self._compute_val(self._prev, cur, self._op)
            if res is None: self._show_err(); return
            self._expr = self._fmt(res) + " " + op
            self._cur = self._fmt(res)
            self._prev = res
        else:
            self._prev = cur
            self._expr = self._fmt(self._cur) + " " + op
        self._op = op
        self._wait = True
        self._disp()

    def calc(self):
        if self._err or self._op is None: return
        b = self._parse()
        expr_str = self._fmt(self._prev) + " " + self._op + " " + self._fmt(self._cur)
        res = self._compute_val(self._prev, b, self._op)
        if res is None: self._show_err(); return
        result_str = self._fmt(res)
        self._hist.append((expr_str, result_str))
        self._expr = expr_str + " ="
        self._cur = result_str
        self._op = None
        self._prev = None
        self._wait = False
        self._disp()

    def _compute_val(self, a, b, op):
        try:
            if op == "+": return a + b
            if op == "−": return a - b
            if op == "×": return a * b
            if op == "÷":
                if b == 0: return None
                return a / b
        except Exception:
            return None

    def clear_all(self):
        self._cur = "0"; self._prev = None; self._op = None
        self._wait = False; self._err = False; self._expr = ""
        self._disp()

    def _toggle_sign(self):
        if self._err: return
        n = self._parse()
        self._cur = self._fmt(-n)
        self._disp()

    def _percent(self):
        if self._err: return
        self._cur = self._fmt(self._parse() / 100)
        self._disp()

    # ── Scientific ────────────────────────────────────────────────────────────
    def _sci(self, fn):
        if self._err: return
        n = self._parse()
        try:
            if fn == "sin":  r = math.sin(math.radians(n))
            elif fn == "cos": r = math.cos(math.radians(n))
            elif fn == "tan":
                if abs(math.cos(math.radians(n))) < 1e-10: self._show_err(); return
                r = math.tan(math.radians(n))
            elif fn == "log":
                if n <= 0: self._show_err(); return
                r = math.log10(n)
            elif fn == "ln":
                if n <= 0: self._show_err(); return
                r = math.log(n)
            elif fn == "sqrt":
                if n < 0: self._show_err(); return
                r = math.sqrt(n)
            elif fn == "sq":   r = n ** 2
            elif fn == "cube": r = n ** 3
            elif fn == "inv":
                if n == 0: self._show_err(); return
                r = 1 / n
            elif fn == "exp":  r = math.exp(n)
            elif fn == "abs":  r = abs(n)
            elif fn == "pi":   r = math.pi; self._cur = self._fmt(r); self._disp(); return
            else: return
        except (OverflowError, ValueError):
            self._show_err(); return
        self._expr = f"{fn}({self._fmt(n)}) ="
        self._cur = self._fmt(r)
        self._wait = False
        self._disp()

    # ── Percentage shortcuts ──────────────────────────────────────────────────
    def _pct(self, factor):
        if self._err: return
        n = self._parse()
        r = n * factor
        pct_label = f"×{factor}"
        self._expr = f"{self._fmt(n)} {pct_label} ="
        self._cur = self._fmt(r)
        self._disp()

    # ── Memory ────────────────────────────────────────────────────────────────
    def _mem(self, fn):
        if fn == "MC": self._mem_val = None
        elif fn == "MR":
            if hasattr(self, "_mem_val") and self._mem_val is not None:
                self._cur = self._fmt(self._mem_val)
                self._wait = False
        elif fn == "M+":
            v = self._parse()
            self._mem_val = (self._mem_val if hasattr(self, "_mem_val") and self._mem_val else 0) + v
        elif fn == "MS":
            self._mem_val = self._parse()
        self._disp()

    # ── Display ───────────────────────────────────────────────────────────────
    def _disp(self):
        text = self._cur
        # Font scaling
        size = 36 if len(text) <= 10 else (28 if len(text) <= 14 else 20)
        self._disp_lbl.configure(
            text=text,
            font=("Consolas", size, "bold"),
            fg=ERR_FG if self._err else DISP_FG
        )
        self._hist_lbl.configure(text=self._expr)
        mem_val = getattr(self, "_mem_val", None)
        self._mem_lbl.configure(
            text=f"M = {self._fmt(mem_val)}" if mem_val is not None else ""
        )

    def _show_err(self):
        self._cur = "Error"; self._err = True
        self._op = None; self._prev = None; self._wait = False
        self._disp()

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _parse(self):
        try:
            return float(self._cur)
        except ValueError:
            return 0.0

    def _fmt(self, val):
        if isinstance(val, str): return val
        try:
            if abs(val) >= 1e15 or (abs(val) < 1e-9 and val != 0):
                s = f"{val:.6e}"
            elif val == int(val):
                s = str(int(val))
            else:
                s = f"{val:.10f}".rstrip("0").rstrip(".")
            return s[:15]
        except (OverflowError, ValueError):
            return "Error"

    # ── Keyboard ──────────────────────────────────────────────────────────────
    def _key(self, e):
        k = e.keysym
        if k in "0123456789":       self._inp(k)
        elif k == "period":          self._dot()
        elif k == "plus":            self._set_op("+")
        elif k == "minus":           self._set_op("−")
        elif k == "asterisk":        self._set_op("×")
        elif k == "slash":           self._set_op("÷")
        elif k in ("Return", "equal"): self.calc()
        elif k == "BackSpace":       self._backspace()
        elif k == "Escape":          self.clear_all()
        elif k == "percent":         self._percent()

    def _backspace(self):
        if self._err: self.clear_all(); return
        if self._wait: return
        self._cur = self._cur[:-1] if len(self._cur) > 1 else "0"
        self._disp()


if __name__ == "__main__":
    app = Calculator()
    app.mainloop()
