import json
import math
import os
import sys
import tkinter as tk
import uuid
from pathlib import Path
from tkinter import messagebox, ttk

APP_NAME = "Desk Break Reminder"
BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
ASSETS_DIR = BASE_DIR / "assets"
SNOOZE_MINUTES = 5
TOAST_LIFETIME_MS = 15000
MAX_TOAST_SLOTS = 3
# Pet poses available in assets/<pose>_<size>.png
POSES = {"water": "Water", "stand": "Stretch", "eye": "Eyes", "hello": "Hello"}
# Accent palettes for reminders (popup button, timer bar and pet panel tint).
PALETTE = {"Blue": {"accent": "#2F9BFF", "hover": "#1A84E6", "soft": "#E3F2FF", "soft_dark": "#17324A"},
    "Green": {"accent": "#34B85C", "hover": "#26A04F", "soft": "#E3F7E9", "soft_dark": "#173A25"},
    "Purple": {"accent": "#8E6BEF", "hover": "#7A55DB", "soft": "#EEE8FF", "soft_dark": "#2B2347"},
    "Orange": {"accent": "#F5832B", "hover": "#E27119", "soft": "#FFEBD9", "soft_dark": "#4A2E17"},
    "Pink": {"accent": "#F0588A", "hover": "#DB4478", "soft": "#FFE4EE", "soft_dark": "#4A1F31"},}
PRESET_REMINDERS = [{"name": "Drink water", "message": "Time to drink some water.", "hours": 1, "minutes": 0, "pose": "water", "color": "Blue"},
    {"name": "Stand up", "message": "Time to stand up and move for a few minutes.", "hours": 2, "minutes": 0, "pose": "stand", "color": "Green"},
    {"name": "Eye break", "message": "Look away from the screen and rest your eyes.", "hours": 0, "minutes": 20, "pose": "eye", "color": "Purple"},]
LIGHT = {"bg": "#FFF7EF",
    "card": "#FFFFFF",
    "text": "#2B2420",
    "muted": "#8A7B70",
    "border": "#F0E2D4",
    "field": "#FBF3EA",
    "primary": "#F5832B",
    "primary_hover": "#E27119",}
DARK = {"bg": "#1B1714",
    "card": "#26211D",
    "text": "#F6EEE7",
    "muted": "#A89A8E",
    "border": "#3A322B",
    "field": "#2F2924",
    "primary": "#FF9444",
    "primary_hover": "#FFA45E",}
DEFAULT_SETTINGS = {"sound_enabled": True, "auto_start": False}

# --- helpers -----------------------------------------------------------------------
def system_uses_dark_mode():
    if not sys.platform.startswith("win"):
        return False
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",)
        with key:
            return winreg.QueryValueEx(key, "AppsUseLightTheme")[0] == 0
    except OSError:
        return False

def round_window_corners(window):
    """Ask Windows 11 for anti-aliased rounded corners on a borderless window."""
    if not sys.platform.startswith("win"):
        return
    try:
        import ctypes
        window.update_idletasks()
        preference = ctypes.c_int(2)  # DWMWCP_ROUND
        user32 = ctypes.windll.user32
        for hwnd in {window.winfo_id(), user32.GetParent(window.winfo_id())}:
            if hwnd:
                ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(preference), ctypes.sizeof(preference))
    except (AttributeError, OSError):
        pass

def play_sound(widget):
    try:
        import winsound
        winsound.MessageBeep(winsound.MB_ICONASTERISK)
    except (ImportError, RuntimeError):
        widget.bell()

def load_pet(pose, size):
    try:
        return tk.PhotoImage(file=str(ASSETS_DIR / f"{pose}_{size}.png"))
    except tk.TclError:
        return None

def interval_seconds(reminder):
    return reminder["hours"] * 3600 + reminder["minutes"] * 60

def format_interval(reminder):
    hours, minutes = reminder["hours"], reminder["minutes"]
    if hours and minutes:
        return f"{hours}h {minutes}m"
    if hours:
        return f"{hours}h"
    return f"{minutes} min"

def format_clock(total_seconds):
    hours, remainder = divmod(max(0, total_seconds), 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours:d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"

def clamp_int(value, low, high, default):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default

def normalise_reminder(raw):
    """Fill in / repair a reminder loaded from config or built by the dialog."""
    name = str(raw.get("name", "")).strip() or "Reminder"
    hours = clamp_int(raw.get("hours"), 0, 23, 1)
    minutes = clamp_int(raw.get("minutes"), 0, 59, 0)
    if hours == 0 and minutes == 0:
        minutes = 30
    return {
        "id": str(raw.get("id") or uuid.uuid4().hex[:8]),
        "name": name,
        "message": str(raw.get("message", "")).strip(),
        "hours": hours,
        "minutes": minutes,
        "pose": raw.get("pose") if raw.get("pose") in POSES else "hello",
        "color": raw.get("color") if raw.get("color") in PALETTE else "Orange",
        "enabled": bool(raw.get("enabled", True)),}

# --- widgets -----------------------------------------------------------------------
class FlatButton(tk.Label):
    """Label-based button so it can be fully flat with hover states."""
    def __init__(self, parent, text, command, bg, fg, hover, font=("Segoe UI", 10, "bold"), padx=16, pady=6):
        super().__init__(parent, text=text, bg=bg, fg=fg, font=font, padx=padx, pady=pady, cursor="hand2")
        self._bg, self._hover = bg, hover
        self.bind("<Enter>", lambda _e: self.configure(bg=self._hover))
        self.bind("<Leave>", lambda _e: self.configure(bg=self._bg))
        self.bind("<Button-1>", lambda _e: command())

class Toast(tk.Toplevel):
    """Slide-in desktop notification with the pet, a snooze button and an auto-dismiss bar."""
    WIDTH = 408
    HEIGHT = 160
    PET_PANEL = 124
    def __init__(self, app, reminder, theme, dark, slot):
        super().__init__(app)
        self.app = app
        self.reminder = reminder
        self.slot = slot
        self.closing = False
        palette = PALETTE[reminder["color"]]
        accent, hover = palette["accent"], palette["hover"]
        soft = palette["soft_dark"] if dark else palette["soft"]
        message = reminder["message"] or "Time for a quick break."
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.0)
        self.configure(bg=theme["border"])
        screen_w, screen_h = self.winfo_screenwidth(), self.winfo_screenheight()
        self.target_x = screen_w - self.WIDTH - 24
        self.y = screen_h - self.HEIGHT - 72 - slot * (self.HEIGHT + 12)
        self.geometry(f"{self.WIDTH}x{self.HEIGHT}+{screen_w}+{self.y}")
        card = tk.Frame(self, bg=theme["card"])
        card.pack(fill="both", expand=True, padx=1, pady=1)
        panel = tk.Frame(card, bg=soft, width=self.PET_PANEL)
        panel.pack(side="left", fill="y")
        panel.pack_propagate(False)
        self.pet_image = load_pet(reminder["pose"], 120)
        self.pet_label = tk.Label(panel, image=self.pet_image, bg=soft, bd=0)
        self.pet_label.place(relx=0.5, rely=0.5, anchor="center")
        body = tk.Frame(card, bg=theme["card"])
        body.pack(side="left", fill="both", expand=True, padx=(16, 14), pady=(14, 8))
        header = tk.Frame(body, bg=theme["card"])
        header.pack(fill="x")
        tk.Label(header, text=reminder["name"], bg=theme["card"], fg=theme["text"],
            font=("Segoe UI", 13, "bold"), anchor="w",).pack(side="left", fill="x", expand=True)
        close = tk.Label(header, text="✕", bg=theme["card"], fg=theme["muted"], font=("Segoe UI", 10), cursor="hand2")
        close.pack(side="right")
        close.bind("<Button-1>", lambda _e: self.dismiss())
        tk.Label(body, text=message, bg=theme["card"], fg=theme["muted"],
            font=("Segoe UI", 10), wraplength=230, justify="left", anchor="nw",).pack(fill="x", pady=(4, 0))
        buttons = tk.Frame(body, bg=theme["card"])
        buttons.pack(side="bottom", anchor="w", pady=(0, 4))
        FlatButton(buttons, "Done", self.dismiss, accent, "#FFFFFF", hover).pack(side="left")
        FlatButton(buttons, f"Snooze {SNOOZE_MINUTES}m", self.snooze, theme["field"], theme["text"], theme["border"]).pack(side="left", padx=(8, 0))
        self.timer_bar = tk.Canvas(card, height=4, bg=theme["card"], highlightthickness=0)
        self.timer_bar.place(relx=0, rely=1, anchor="sw", relwidth=1)
        self.bar_color = accent
        self.born_ms = 0
        round_window_corners(self)
        self.slide_in(0)
        self.animate()
    def slide_in(self, step, steps=16):
        if not self.winfo_exists():
            return
        progress = 1 - (1 - step / steps) ** 3
        start_x = self.winfo_screenwidth()
        x = int(start_x + (self.target_x - start_x) * progress)
        self.geometry(f"+{x}+{self.y}")
        self.attributes("-alpha", min(1.0, progress))
        if step < steps:
            self.after(16, self.slide_in, step + 1, steps)
    def animate(self):
        if not self.winfo_exists() or self.closing:
            return
        self.born_ms += 40
        self.pet_label.place_configure(rely=0.5, y=round(4 * math.sin(self.born_ms / 260)))
        width = self.timer_bar.winfo_width()
        remaining = max(0.0, 1 - self.born_ms / TOAST_LIFETIME_MS)
        self.timer_bar.delete("all")
        self.timer_bar.create_rectangle(0, 0, int(width * remaining), 4, fill=self.bar_color, width=0)
        if self.born_ms >= TOAST_LIFETIME_MS:
            self.dismiss()
            return
        self.after(40, self.animate)
    def fade_out(self, alpha=1.0):
        if not self.winfo_exists():
            return
        if alpha <= 0.05:
            self.destroy()
            return
        self.attributes("-alpha", alpha)
        self.after(16, self.fade_out, alpha - 0.12)
    def dismiss(self):
        if self.closing:
            return
        self.closing = True
        self.fade_out()
    def snooze(self):
        self.app.schedule_snooze(self.reminder)
        self.dismiss()

class ReminderDialog(tk.Toplevel):
    """Add / edit a reminder: name, message, own timer, pet pose and colour."""
    def __init__(self, app, reminder, on_save):
        super().__init__(app)
        self.app = app
        self.existing = reminder
        self.on_save = on_save
        theme = app.theme
        data = reminder or {"name": "", "message": "", "hours": 0, "minutes": 30, "pose": "hello", "color": "Orange"}
        self.title("Edit reminder" if reminder else "New reminder")
        self.configure(bg=theme["card"])
        self.resizable(False, False)
        self.transient(app)
        self.name_var = tk.StringVar(value=data["name"])
        self.message_var = tk.StringVar(value=data["message"])
        self.hours_var = tk.IntVar(value=data["hours"])
        self.minutes_var = tk.IntVar(value=data["minutes"])
        self.pose_var = tk.StringVar(value=data["pose"])
        self.color_var = tk.StringVar(value=data["color"])
        body = ttk.Frame(self, style="Card.TFrame", padding=24)
        body.pack(fill="both", expand=True)
        bold = ("Segoe UI", 11, "bold")
        ttk.Label(body, text="Reminder name", style="Card.TLabel", font=bold).pack(anchor="w")
        name_entry = ttk.Entry(body, textvariable=self.name_var, width=44)
        name_entry.pack(fill="x", pady=(6, 14))
        ttk.Label(body, text="Message (optional)", style="Card.TLabel", font=bold).pack(anchor="w")
        ttk.Entry(body, textvariable=self.message_var).pack(fill="x", pady=(6, 14))
        ttk.Label(body, text="Remind me every", style="Card.TLabel", font=bold).pack(anchor="w")
        timer_row = ttk.Frame(body, style="Card.TFrame")
        timer_row.pack(anchor="w", pady=(6, 14))
        ttk.Spinbox(timer_row, from_=0, to=23, textvariable=self.hours_var, width=5).pack(side="left")
        ttk.Label(timer_row, text="hours", style="Muted.TLabel").pack(side="left", padx=(6, 16))
        ttk.Spinbox(timer_row, from_=0, to=59, textvariable=self.minutes_var, width=5).pack(side="left")
        ttk.Label(timer_row, text="minutes", style="Muted.TLabel").pack(side="left", padx=(6, 0))
        ttk.Label(body, text="Pet pose", style="Card.TLabel", font=bold).pack(anchor="w")
        pose_row = tk.Frame(body, bg=theme["card"])
        pose_row.pack(anchor="w", pady=(6, 14))
        self.pose_labels = {}
        for pose in POSES:
            label = tk.Label(pose_row, image=app.get_pet(pose, 56), bg=theme["field"], cursor="hand2",
                highlightthickness=3, highlightbackground=theme["card"], padx=6, pady=6,)
            label.pack(side="left", padx=(0, 8))
            label.bind("<Button-1>", lambda _e, p=pose: self.pick_pose(p))
            self.pose_labels[pose] = label
        ttk.Label(body, text="Colour", style="Card.TLabel", font=bold).pack(anchor="w")
        color_row = tk.Frame(body, bg=theme["card"])
        color_row.pack(anchor="w", pady=(6, 20))
        self.color_labels = {}
        for color, palette in PALETTE.items():
            swatch = tk.Label(color_row, bg=palette["accent"], width=4, height=2, cursor="hand2",
                highlightthickness=3, highlightbackground=theme["card"],)
            swatch.pack(side="left", padx=(0, 8))
            swatch.bind("<Button-1>", lambda _e, c=color: self.pick_color(c))
            self.color_labels[color] = swatch
        buttons = tk.Frame(body, bg=theme["card"])
        buttons.pack(fill="x")
        FlatButton(buttons, "Save", self.save, theme["primary"], "#FFFFFF", theme["primary_hover"], padx=22, pady=8).pack(side="left")
        FlatButton(buttons, "Cancel", self.destroy, theme["field"], theme["text"], theme["border"], padx=22, pady=8).pack(side="left", padx=(8, 0))
        self.pick_pose(data["pose"])
        self.pick_color(data["color"])
        self.bind("<Return>", lambda _e: self.save())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.update_idletasks()
        x = app.winfo_rootx() + (app.winfo_width() - self.winfo_reqwidth()) // 2
        y = app.winfo_rooty() + max(20, (app.winfo_height() - self.winfo_reqheight()) // 2)
        self.geometry(f"+{x}+{y}")
        self.grab_set()
        name_entry.focus_set()
    def pick_pose(self, pose):
        self.pose_var.set(pose)
        for key, label in self.pose_labels.items():
            label.configure(highlightbackground=self.app.theme["primary"] if key == pose else self.app.theme["card"])
    def pick_color(self, color):
        self.color_var.set(color)
        for key, swatch in self.color_labels.items():
            swatch.configure(highlightbackground=self.app.theme["text"] if key == color else self.app.theme["card"])
    def save(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showwarning(APP_NAME, "Please give the reminder a name.", parent=self)
            return
        try:
            hours, minutes = self.hours_var.get(), self.minutes_var.get()
        except tk.TclError:
            messagebox.showwarning(APP_NAME, "Hours and minutes must be whole numbers.", parent=self)
            return
        if hours < 0 or minutes < 0 or hours * 60 + minutes <= 0:
            messagebox.showwarning(APP_NAME, "Please set an interval greater than zero.", parent=self)
            return
        reminder = normalise_reminder(
            {
                "id": self.existing["id"] if self.existing else None,
                "name": name,
                "message": self.message_var.get(),
                "hours": hours,
                "minutes": minutes,
                "pose": self.pose_var.get(),
                "color": self.color_var.get(),
                "enabled": self.existing["enabled"] if self.existing else True,})
        self.on_save(reminder)
        self.destroy()

class ReminderApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("560x780")
        self.minsize(520, 640)
        self.dark = system_uses_dark_mode()
        self.theme = DARK if self.dark else LIGHT
        self.configure(bg=self.theme["bg"])
        self.settings, self.reminders = self.load_config()
        self.remaining = {}
        self.rows = {}
        self.toasts = {}
        self.snooze_jobs = {}
        self.pet_images = {}
        self.timer_job = None
        self.is_running = False
        self.sound_enabled_var = tk.BooleanVar(value=self.settings["sound_enabled"])
        self.auto_start_var = tk.BooleanVar(value=self.settings["auto_start"])
        self.status_var = tk.StringVar(value="Add your reminders, then press Start.")
        self.set_window_icon()
        self.create_styles()
        self.create_widgets()
        self.rebuild_rows()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        if self.settings["auto_start"] and any(r["enabled"] for r in self.reminders):
            self.after(800, self.start_timer)
    # --- setup ---------------------------------------------------------------------
    def get_pet(self, pose, size):
        key = (pose, size)
        if key not in self.pet_images:
            self.pet_images[key] = load_pet(pose, size)
        return self.pet_images[key]
    def set_window_icon(self):
        try:
            self.icon_image = tk.PhotoImage(file=str(ASSETS_DIR / "icon.png"))
            self.iconphoto(True, self.icon_image)
        except tk.TclError:
            pass
    def create_styles(self):
        t = self.theme
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=t["bg"])
        style.configure("Card.TFrame", background=t["card"], relief="flat")
        style.configure("TLabel", background=t["bg"], foreground=t["text"])
        style.configure("Card.TLabel", background=t["card"], foreground=t["text"])
        style.configure("Muted.TLabel", background=t["card"], foreground=t["muted"])
        style.configure("Subtle.TLabel", background=t["bg"], foreground=t["muted"])
        style.configure("Accent.TButton", padding=(18, 10), font=("Segoe UI", 10, "bold"),
            background=t["primary"], foreground="#FFFFFF", borderwidth=0, focusthickness=0,)
        style.map("Accent.TButton",
            background=[("disabled", t["field"]), ("active", t["primary_hover"])],
            foreground=[("disabled", t["muted"])],)
        style.configure("Soft.TButton", padding=(16, 10), font=("Segoe UI", 10),
            background=t["field"], foreground=t["text"], borderwidth=0, focusthickness=0,)
        style.map("Soft.TButton",
            background=[("disabled", t["field"]), ("active", t["border"])],
            foreground=[("disabled", t["muted"])],)
        style.configure("TCheckbutton", background=t["card"], foreground=t["text"])
        style.map("TCheckbutton", background=[("active", t["card"])])
        style.configure("TEntry", fieldbackground=t["field"], foreground=t["text"], bordercolor=t["border"],
            lightcolor=t["field"], darkcolor=t["field"], padding=8, insertcolor=t["text"],)
        style.configure("TSpinbox", fieldbackground=t["field"], foreground=t["text"], bordercolor=t["border"],
            lightcolor=t["field"], darkcolor=t["field"], arrowcolor=t["text"], padding=6, background=t["field"],)
    def create_widgets(self):
        t = self.theme
        root = ttk.Frame(self, padding=(24, 18, 24, 22))
        root.pack(fill="both", expand=True)
        header = ttk.Frame(root)
        header.pack(fill="x")
        tk.Label(header, image=self.get_pet("hello", 84), bg=t["bg"], bd=0).pack(side="left", padx=(0, 14))
        titles = ttk.Frame(header)
        titles.pack(side="left", fill="x", expand=True)
        ttk.Label(titles, text=APP_NAME, font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ttk.Label(titles,
            text="Your little desk buddy nudges you to drink water,\nstand up and rest your eyes.", style="Subtle.TLabel", justify="left",).pack(anchor="w", pady=(4, 0))
        list_header = ttk.Frame(root)
        list_header.pack(fill="x", pady=(18, 8))
        ttk.Label(list_header, text="Your reminders", font=("Segoe UI", 12, "bold")).pack(side="left")
        FlatButton(list_header, "+  Add reminder", lambda: self.open_dialog(None), t["primary"], "#FFFFFF", t["primary_hover"], padx=14, pady=5,).pack(side="right")
        # Scrollable list of reminder rows.
        list_wrap = ttk.Frame(root)
        list_wrap.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(list_wrap, bg=t["bg"], highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(list_wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.list_frame = tk.Frame(self.canvas, bg=t["bg"])
        self.list_window = self.canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        self.list_frame.bind("<Configure>", self.on_list_configure)
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.list_window, width=e.width))
        self.canvas.bind("<Enter>", lambda _e: self.canvas.bind_all("<MouseWheel>", self.on_mousewheel))
        self.canvas.bind("<Leave>", lambda _e: self.canvas.unbind_all("<MouseWheel>"))
        footer = ttk.Frame(root, style="Card.TFrame", padding=(20, 16))
        footer.pack(fill="x", pady=(12, 0))
        ttk.Checkbutton(footer, text="Play a gentle sound", variable=self.sound_enabled_var).pack(anchor="w", pady=(0, 6))
        ttk.Checkbutton(footer, text="Start reminding automatically when the app opens", variable=self.auto_start_var).pack(anchor="w", pady=(0, 14))
        button_row = ttk.Frame(footer, style="Card.TFrame")
        button_row.pack(fill="x")
        self.start_button = ttk.Button(button_row, text="Start Reminders", style="Accent.TButton", command=self.start_timer)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(button_row, text="Stop", style="Soft.TButton", command=self.stop_timer, state="disabled")
        self.stop_button.pack(side="left", padx=(10, 0))
        ttk.Label(footer, textvariable=self.status_var, style="Muted.TLabel").pack(anchor="w", pady=(14, 0))
    def on_list_configure(self, _event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        needs_scroll = self.list_frame.winfo_reqheight() > self.canvas.winfo_height()
        if needs_scroll and not self.scrollbar.winfo_ismapped():
            self.scrollbar.pack(side="right", fill="y")
        elif not needs_scroll and self.scrollbar.winfo_ismapped():
            self.scrollbar.pack_forget()
    def on_mousewheel(self, event):
        if self.list_frame.winfo_reqheight() > self.canvas.winfo_height():
            self.canvas.yview_scroll(-1 * (event.delta // 120), "units")
    # --- reminder list -------------------------------------------------------------
    def rebuild_rows(self):
        for child in self.list_frame.winfo_children():
            child.destroy()
        self.rows = {}
        if not self.reminders:
            tk.Label(self.list_frame, text="No reminders yet - press “Add reminder”.",
                bg=self.theme["bg"], fg=self.theme["muted"], font=("Segoe UI", 10), pady=30,).pack()
        for reminder in self.reminders:
            self.build_row(reminder)
        self.update_countdowns()
    def build_row(self, reminder):
        t = self.theme
        palette = PALETTE[reminder["color"]]
        soft = palette["soft_dark"] if self.dark else palette["soft"]
        row = tk.Frame(self.list_frame, bg=t["card"], highlightthickness=1, highlightbackground=t["border"])
        row.pack(fill="x", pady=(0, 8))
        tile = tk.Frame(row, bg=soft, width=72)
        tile.pack(side="left", fill="y")
        tile.pack_propagate(False)
        tk.Label(tile, image=self.get_pet(reminder["pose"], 56), bg=soft, bd=0).place(relx=0.5, rely=0.5, anchor="center")
        info = tk.Frame(row, bg=t["card"])
        info.pack(side="left", fill="both", expand=True, padx=(12, 6), pady=10)
        tk.Label(info, text=reminder["name"], bg=t["card"], fg=t["text"], font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x")
        detail = tk.Label(info, bg=t["card"], fg=t["muted"], font=("Segoe UI", 9), anchor="w")
        detail.pack(fill="x", pady=(2, 0))
        actions = tk.Frame(row, bg=t["card"])
        actions.pack(side="right", padx=(0, 12))
        enabled_var = tk.BooleanVar(value=reminder["enabled"])
        ttk.Checkbutton(actions, text="On", variable=enabled_var, command=lambda r=reminder, v=enabled_var: self.toggle_reminder(r, v.get()),).pack(side="left", padx=(0, 8))
        for text, command in (("Test", lambda r=reminder: self.show_notification(r)),
            ("Edit", lambda r=reminder: self.open_dialog(r)),
            ("✕", lambda r=reminder: self.delete_reminder(r)),):
            FlatButton(actions, text, command, t["field"], t["text"], t["border"], font=("Segoe UI", 9), padx=9, pady=4,).pack(side="left", padx=(0, 4))
        self.rows[reminder["id"]] = detail
    def open_dialog(self, reminder):
        ReminderDialog(self, reminder, self.save_reminder)
    def save_reminder(self, reminder):
        for index, existing in enumerate(self.reminders):
            if existing["id"] == reminder["id"]:
                self.reminders[index] = reminder
                break
        else:
            self.reminders.append(reminder)
        self.reset_remaining(reminder)
        self.rebuild_rows()
        self.save_config()
    def toggle_reminder(self, reminder, enabled):
        reminder["enabled"] = enabled
        self.reset_remaining(reminder)
        self.update_countdowns()
        self.save_config()
    def delete_reminder(self, reminder):
        if not messagebox.askyesno(APP_NAME, f"Delete the “{reminder['name']}” reminder?"):
            return
        self.reminders = [r for r in self.reminders if r["id"] != reminder["id"]]
        self.remaining.pop(reminder["id"], None)
        job = self.snooze_jobs.pop(reminder["id"], None)
        if job is not None:
            self.after_cancel(job)
        self.rebuild_rows()
        self.save_config()
    def reset_remaining(self, reminder):
        if self.is_running and reminder["enabled"]:
            self.remaining[reminder["id"]] = interval_seconds(reminder)
        else:
            self.remaining.pop(reminder["id"], None)
    # --- config --------------------------------------------------------------------
    def load_config(self):
        settings = DEFAULT_SETTINGS.copy()
        loaded = {}
        if CONFIG_PATH.exists():
            try:
                with CONFIG_PATH.open("r", encoding="utf-8") as file:
                    loaded = json.load(file)
            except (OSError, json.JSONDecodeError):
                loaded = {}
        if not isinstance(loaded, dict):
            loaded = {}
        settings.update({key: loaded.get(key, value) for key, value in DEFAULT_SETTINGS.items()})
        if isinstance(loaded.get("reminders"), list):
            reminders = [normalise_reminder(r) for r in loaded["reminders"] if isinstance(r, dict)]
            return settings, reminders
        reminders = [normalise_reminder(dict(preset)) for preset in PRESET_REMINDERS]
        if "reminder_type" in loaded:
            # Older single-reminder config: keep its timer and message on the matching type.
            for reminder in reminders:
                reminder["enabled"] = reminder["name"] == loaded["reminder_type"]
                if reminder["enabled"]:
                    reminder["hours"] = clamp_int(loaded.get("hours"), 0, 23, reminder["hours"])
                    reminder["minutes"] = clamp_int(loaded.get("minutes"), 0, 59, reminder["minutes"])
                    reminder["message"] = str(loaded.get("custom_message", "")).strip() or reminder["message"]
            reminders = [normalise_reminder(r) for r in reminders]
        return settings, reminders
    def save_config(self):
        config = {"sound_enabled": self.sound_enabled_var.get(),
            "auto_start": self.auto_start_var.get(),
            "reminders": self.reminders,}
        with CONFIG_PATH.open("w", encoding="utf-8") as file:
            json.dump(config, file, indent=2)
    # --- timer ---------------------------------------------------------------------
    def start_timer(self):
        active = [r for r in self.reminders if r["enabled"]]
        if not active:
            messagebox.showwarning(APP_NAME, "Turn on at least one reminder first.")
            return
        self.save_config()
        self.is_running = True
        self.remaining = {r["id"]: interval_seconds(r) for r in active}
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.update_countdowns()
        self.timer_job = self.after(1000, self.tick)
    def stop_timer(self):
        if self.timer_job is not None:
            self.after_cancel(self.timer_job)
            self.timer_job = None
        self.is_running = False
        self.remaining = {}
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
        self.update_countdowns()
        self.status_var.set("Reminders stopped.")
    def tick(self):
        if not self.is_running:
            return
        fired = []
        for reminder in self.reminders:
            rid = reminder["id"]
            if not reminder["enabled"]:
                continue
            left = self.remaining.get(rid, interval_seconds(reminder)) - 1
            if left <= 0:
                fired.append(reminder)
                left = interval_seconds(reminder)
            self.remaining[rid] = left
        if fired:
            if self.sound_enabled_var.get():
                play_sound(self)
            for reminder in fired:
                self.show_notification(reminder, sound=False)
        self.update_countdowns()
        self.timer_job = self.after(1000, self.tick)
    def update_countdowns(self):
        for reminder in self.reminders:
            label = self.rows.get(reminder["id"])
            if label is None or not label.winfo_exists():
                continue
            text = f"Every {format_interval(reminder)}"
            if not reminder["enabled"]:
                text += "  ·  paused"
            elif self.is_running and reminder["id"] in self.remaining:
                text += f"  ·  next in {format_clock(self.remaining[reminder['id']])}"
            label.configure(text=text)
        if not self.is_running:
            return
        running = [r for r in self.reminders if r["enabled"] and r["id"] in self.remaining]
        if running:
            soonest = min(running, key=lambda r: self.remaining[r["id"]])
            self.status_var.set(f"{len(running)} running · next: {soonest['name']} in {format_clock(self.remaining[soonest['id']])}")
        else:
            self.status_var.set("No reminders are turned on.")
    # --- notifications -------------------------------------------------------------
    def show_notification(self, reminder, sound=True):
        if sound and self.sound_enabled_var.get():
            play_sound(self)
        # Same reminder already showing: replace it. Otherwise take the lowest free slot.
        for slot, toast in list(self.toasts.items()):
            if not toast.winfo_exists():
                del self.toasts[slot]
            elif toast.reminder["id"] == reminder["id"]:
                toast.destroy()
                del self.toasts[slot]
        slot = next((s for s in range(MAX_TOAST_SLOTS) if s not in self.toasts), 0)
        if slot in self.toasts:
            self.toasts[slot].destroy()
        self.toasts[slot] = Toast(self, reminder, self.theme, self.dark, slot)
    def schedule_snooze(self, reminder):
        job = self.snooze_jobs.pop(reminder["id"], None)
        if job is not None:
            self.after_cancel(job)
        self.snooze_jobs[reminder["id"]] = self.after(SNOOZE_MINUTES * 60 * 1000, lambda: self.show_notification(reminder))
    def on_close(self):
        self.save_config()
        self.destroy()

def main():
    if sys.platform.startswith("win"):
        os.environ.setdefault("TK_SILENCE_DEPRECATION", "1")
    app = ReminderApp()
    app.mainloop()

if __name__ == "__main__":
    main()