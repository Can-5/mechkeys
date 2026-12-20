"""Tkinter GUI for mechkeys — modern, dark, premium desktop UI."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from .config import save, VALID_PROFILES
from .foxguard import safe_load_config
from .engine import MechKeysEngine
from .profiles import PROFILES, PROFILE_NAMES

BG = "#0f0f11"
PANEL = "#1a1a1e"
CARD = "#23232a"
INK = "#e8e8ea"
MUTED = "#94949e"
ACCENT = "#6366f1"
ACCENT_HOVER = "#4f46e5"
DANGER = "#ef4444"
GREEN = "#22c55e"


class MechKeysApp:
    def __init__(self):
        self.cfg = safe_load_config()
        self.engine = MechKeysEngine(self.cfg)
        self.root = tk.Tk()
        self.root.title("KeySound FX")
        self.root.geometry("620x760")
        self.root.resizable(False, False)
        self.root.configure(bg=BG)

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=CARD)
        style.configure("TLabel", background=BG, foreground=INK, font=("Segoe UI", 10))
        style.configure("Title.TLabel", background=BG, foreground=INK,
                        font=("Segoe UI", 20, "bold"))
        style.configure("Sub.TLabel", background=BG, foreground=MUTED, font=("Segoe UI", 10))
        style.configure("CardTitle.TLabel", background=CARD, foreground=INK,
                        font=("Segoe UI", 11, "bold"))
        style.configure("TButton", font=("Segoe UI", 10, "bold"))
        style.configure("TRadiobutton", background=CARD, foreground=INK, font=("Segoe UI", 9))

        self._build()
        self.engine.start()
        self._last_count = 0
        self._tick()

    # ---- layout -------------------------------------------------------

    def _build(self):
        pad = {"padx": 20, "pady": 10}

        # Header
        hdr = tk.Frame(self.root, bg=BG)
        hdr.pack(fill="x", **pad)
        ttk.Label(hdr, text="KeySound FX", style="Title.TLabel").pack(anchor="w")
        ttk.Label(hdr, text="Gerçekçi mekanik klavye ses simülatörü — düşük gecikme, Wayland uyumlu",
                  style="Sub.TLabel").pack(anchor="w", pady=(2, 0))

        # Enable / Disable (big button)
        self.enabled_var = tk.BooleanVar(value=self.cfg["enabled"])
        self.enable_btn = tk.Button(
            self.root, text="ÇALIŞIYOR" if self.cfg["enabled"] else "DURDURULDU",
            bg=GREEN if self.cfg["enabled"] else DANGER, fg="white",
            font=("Segoe UI", 13, "bold"), relief="flat", cursor="hand2",
            command=self._toggle_enabled, height=2,
        )
        self.enable_btn.pack(fill="x", padx=20, pady=(6, 10))

        # Profile card
        card = ttk.Frame(self.root, style="Card.TFrame")
        card.pack(fill="x", padx=20, pady=(0, 10))
        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill="x", padx=14, pady=12)
        ttk.Label(inner, text="Klavye profili (switch)", style="CardTitle.TLabel").pack(anchor="w")

        self.profile_var = tk.StringVar(value=self.cfg["profile"])
        names = [PROFILE_NAMES[p] for p in VALID_PROFILES]
        cb = ttk.Combobox(inner, textvariable=self.profile_var, values=names,
                          state="readonly", font=("Segoe UI", 10), height=12)
        cb.pack(fill="x", pady=(6, 2))
        cb.bind("<<ComboboxSelected>>", self._on_profile_combo)
        self.profile_desc = tk.Label(inner, text="", bg=CARD, fg=MUTED,
                                     font=("Segoe UI", 9), wraplength=560, justify="left")
        self.profile_desc.pack(anchor="w", pady=(0, 6))
        self._update_desc()

        # Volume
        vframe = ttk.Frame(self.root, style="Card.TFrame")
        vframe.pack(fill="x", padx=20, pady=(0, 10))
        vin = tk.Frame(vframe, bg=CARD)
        vin.pack(fill="x", padx=14, pady=12)
        ttk.Label(vin, text="Ses seviyesi", style="CardTitle.TLabel").pack(anchor="w")
        self.vol_var = tk.DoubleVar(value=self.cfg["volume"])
        scale = tk.Scale(vin, from_=0.0, to=1.0, resolution=0.01, orient="horizontal",
                         variable=self.vol_var, command=self._on_volume,
                         bg=CARD, fg=INK, troughcolor=PANEL, highlightthickness=0,
                         activebackground=ACCENT, sliderlength=14, length=520)
        scale.pack(fill="x", pady=(6, 2))
        self.vol_label = tk.Label(vin, text=f"%{int(self.cfg['volume']*100)}",
                                  bg=CARD, fg=ACCENT, font=("Segoe UI", 10, "bold"))
        self.vol_label.pack(anchor="e")

        # Options
        oframe = ttk.Frame(self.root, style="Card.TFrame")
        oframe.pack(fill="x", padx=20, pady=(0, 10))
        oin = tk.Frame(oframe, bg=CARD)
        oin.pack(fill="x", padx=14, pady=12)
        ttk.Label(oin, text="Seçenekler", style="CardTitle.TLabel").pack(anchor="w")
        self.mods_var = tk.BooleanVar(value=self.cfg.get("play_modifiers", True))
        tk.Checkbutton(oin, text="Modifier tuşlarında (Ctrl/Alt/Shift/Win) ses çal",
                       variable=self.mods_var, command=self._on_mods,
                       bg=CARD, fg=INK, selectcolor=PANEL, activebackground=CARD,
                       activeforeground=INK, font=("Segoe UI", 9)).pack(anchor="w", pady=2)
        self.startup_var = tk.BooleanVar(value=self.cfg.get("startup", False))
        tk.Checkbutton(oin, text="Sistem başlangıcında çalıştır",
                       variable=self.startup_var, command=self._on_startup,
                       bg=CARD, fg=INK, selectcolor=PANEL, activebackground=CARD,
                       activeforeground=INK, font=("Segoe UI", 9)).pack(anchor="w", pady=2)

        # Custom samples folder
        sframe = ttk.Frame(self.root, style="Card.TFrame")
        sframe.pack(fill="x", padx=20, pady=(0, 10))
        sin = tk.Frame(sframe, bg=CARD)
        sin.pack(fill="x", padx=14, pady=12)
        ttk.Label(sin, text="Özel ses paketi (WAV klasörü)", style="CardTitle.TLabel").pack(anchor="w")
        sf_row = tk.Frame(sin, bg=CARD)
        sf_row.pack(fill="x", pady=(6, 0))
        self.samples_entry = tk.Entry(sf_row, bg=PANEL, fg=INK, insertbackground=INK,
                                      relief="flat", font=("Segoe UI", 9))
        self.samples_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.samples_entry.insert(0, self.cfg.get("samples_dir") or "")
        tk.Button(sf_row, text="Gözat…", bg=PANEL, fg=INK, activebackground=ACCENT,
                  activeforeground="white", relief="flat", font=("Segoe UI", 9),
                  command=self._browse_samples).pack(side="left")
        tk.Button(sf_row, text="Uygula", bg=ACCENT, fg="white", activebackground=ACCENT_HOVER,
                  activeforeground="white", relief="flat", font=("Segoe UI", 9, "bold"),
                  command=self._apply_samples).pack(side="left", padx=(6, 0))

        # Test sounds
        tframe = ttk.Frame(self.root, style="Card.TFrame")
        tframe.pack(fill="x", padx=20, pady=(0, 10))
        tin = tk.Frame(tframe, bg=CARD)
        tin.pack(fill="x", padx=14, pady=12)
        ttk.Label(tin, text="Test sesleri (her tuş sınıfı için press / release)",
                  style="CardTitle.TLabel").pack(anchor="w")
        grid = ttk.Frame(tin)
        grid.pack(pady=8)
        tests = [
            ("Normal", "normal"), ("Space", "space"), ("Enter", "enter"),
            ("Backspace", "backspace"), ("Tab", "tab"), ("Modifier", "modifier"),
            ("Arrow", "arrow"), ("Function", "function"), ("Numpad", "numpad"),
            ("Shift", "shift"), ("Letter", "letter"), ("Number", "number"),
            ("Punct", "punct"),
        ]
        for i, (label, kc) in enumerate(tests):
            b = tk.Button(grid, text=label, width=10,
                          command=lambda k=kc: self._test_press(k),
                          bg=PANEL, fg=INK, activebackground=ACCENT,
                          activeforeground="white", relief="flat", font=("Segoe UI", 9),
                          cursor="hand2")
            b.grid(row=i // 4, column=(i % 4) * 2, padx=4, pady=4)
            br = tk.Button(grid, text="↑", width=3,
                           command=lambda k=kc: self._test_release(k),
                           bg=PANEL, fg=MUTED, activebackground=ACCENT,
                           activeforeground="white", relief="flat", font=("Segoe UI", 9),
                           cursor="hand2")
            br.grid(row=i // 4, column=(i % 4) * 2 + 1, padx=(0, 8), pady=4)

        # Visual feedback flash
        self.flash = tk.Canvas(self.root, height=30, bg=BG, highlightthickness=0)
        self.flash.pack(fill="x", padx=20, pady=(4, 0))
        self.flash_rect = self.flash.create_rectangle(0, 0, 620, 30, fill=BG, outline="")

        # Status
        self.status_var = tk.StringVar(value="Dinleniyor…")
        ttk.Label(self.root, textvariable=self.status_var, foreground=MUTED,
                  font=("Segoe UI", 9)).pack(anchor="w", padx=20, pady=(8, 2))
        self.count_var = tk.StringVar(value="Tuş sayısı: 0")
        ttk.Label(self.root, textvariable=self.count_var, foreground=MUTED,
                  font=("Segoe UI", 9)).pack(anchor="w", padx=20, pady=(0, 12))

    # ---- handlers ------------------------------------------------------

    def _profile_key(self, name):
        for p in VALID_PROFILES:
            if PROFILES[p].name == name:
                return p
        return self.cfg["profile"]

    def _on_profile_combo(self, _=None):
        key = self._profile_key(self.profile_var.get())
        ok = self.engine.set_profile(key)
        if ok:
            self.cfg = self.engine.cfg
            self.profile_var.set(PROFILE_NAMES[key])
            self._update_desc()

    def _update_desc(self):
        key = self._profile_key(self.profile_var.get())
        descs = {
            "blue": "Keskin tık sesi + orta gövde. Klasik mekanik his.",
            "brown": "Yumuşak taktik bump, daha sessiz tık.",
            "red": "Lineer, pürüzsüz, tıksız.",
            "black": "Ağır lineer, derin ve sessiz.",
            "gateron_yellow": "Pürüzsüz lineer, düşük sürtünme.",
            "razer_green": "Keskin, yüksek frekanslı tık.",
            "razer_yellow": "Sessiz lineer, ince birTitreşim.",
            "logitech_mechanical": "Taktik, dengeli ses.",
            "asus_gaming": "Oyun klavyesi karakteri, vaiyyoundar.",
            "custom_mechanical": "Thock odaklı, özelleştirilebilir.",
            "macbook": "Scissor mekanizması, ince ve sakin.",
            "typewriter": "Gürültülü daktilo clack'i.",
            "soft_membrane": "Süstürülmüş rubber dome.",
            "retro_keyboard": "Clunky elektrikli klavye.",
            "sci_fi_keyboard": "Elektronik beep, futuristik.",
            "silent_mechanical": "Derin bir süngerli sessizlik.",
            "clicky_keyboard": "Genel clicky karakter.",
            "linear_keyboard": "Genel linear karakter.",
            "tactile_keyboard": "Genel taktik karakter.",
        }.get(key, "")
        self.profile_desc.config(text=descs)

    def _on_volume(self, _=None):
        v = self.vol_var.get()
        self.engine.set_volume(v)
        self.cfg = self.engine.cfg
        self.vol_label.config(text=f"%{int(v*100)}")

    def _on_mods(self):
        self.engine.set_play_modifiers(self.mods_var.get())
        self.cfg = self.engine.cfg

    def _on_startup(self):
        self.cfg["startup"] = bool(self.startup_var.get())
        save(self.cfg)

    def _browse_samples(self):
        d = filedialog.askdirectory(title="Wav ses paketi klasörünü seçin")
        if d:
            self.samples_entry.delete(0, tk.END)
            self.samples_entry.insert(0, d)

    def _apply_samples(self):
        self.engine.set_samples_dir(self.samples_entry.get() or None)
        self.cfg = self.engine.cfg
        messagebox.showinfo("KeySound FX", "Ses paketi klasörü güncellendi.")

    def _test_press(self, kc):
        self.engine._on_key(f"test:{kc}", kc, 1)
        self._flash()

    def _test_release(self, kc):
        self.engine._on_key(f"test:{kc}", kc, 0)
        self._flash()

    def _flash(self):
        self.flash.itemconfig(self.flash_rect, fill=ACCENT)
        self.root.after(80, lambda: self.flash.itemconfig(self.flash_rect, fill=BG))

    def _toggle_enabled(self):
        en = not self.cfg.get("enabled", True)
        self.engine.set_enabled(en)
        self.cfg = self.engine.cfg
        self.enabled_var.set(en)
        self.enable_btn.config(text="ÇALIŞIYOR" if en else "DURDURULDU",
                               bg=GREEN if en else DANGER)

    def _tick(self):
        kc = self.engine.keyboard_count()
        if kc == 0:
            self.status_var.set("Klavye algılanamadı (input grubu / izin?)")
        else:
            self.status_var.set(f"Dinleniyor… ({kc} klavye cihazı)")
        if self.engine.key_count != self._last_count:
            self._last_count = self.engine.key_count
            self._flash()
        self.count_var.set(f"Tuş sayısı: {self.engine.key_count}")
        self.root.after(150, self._tick)

    def run(self):
        try:
            self.root.mainloop()
        finally:
            self.engine.close()

    def close(self):
        self.engine.close()
        try:
            self.root.destroy()
        except Exception:
            pass
