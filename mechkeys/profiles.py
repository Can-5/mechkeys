"""Switch profiles and per-key-class sound parameters.

Each profile synthesizes a distinct, realistic mechanical-keyboard timbre
from scratch (no copyrighted samples required). Press and release sounds are
derived from the same profile so a key-up always matches its key-down.
"""
from dataclasses import dataclass


@dataclass
class SwitchProfile:
    name: str
    click_amp: float       # attack transient (0..1)
    click_decay: float     # seconds, attack envelope decay
    click_hp: float        # high-pass cutoff Hz for the attack noise
    body_freq: float       # Hz, body "thock" fundamental
    body_decay: float      # seconds, body envelope decay
    body_amp: float        # body amplitude (0..1)
    noise_mix: float       # broadband noise mixed into body (0..1)
    release_amp: float     # key-up tail amplitude (0..1)
    release_decay: float   # seconds, key-up tail length
    body_freq2: float = 0.0  # second body harmonic (0 = off)
    body_freq2_amp: float = 0.0
    click_pitch_jitter: float = 0.04
    body_pitch_jitter: float = 0.03
    # timbre
    click_noise_color: float = 1.0   # 1.0 white-ish, <1 darker
    body_wave: str = "sine"         # sine | square-ish via harmonics


# ── Required profiles (şartname) ────────────────────────────────────────

PROFILES = {
    "blue": SwitchProfile(
        "Cherry MX Blue (clicky)", 0.75, 0.006, 4200, 190, 0.045, 0.55,
        0.25, 0.18, 0.03, 380, 0.12),
    "brown": SwitchProfile(
        "Cherry MX Brown (tactile)", 0.35, 0.005, 3000, 165, 0.06, 0.5,
        0.18, 0.15, 0.035, 330, 0.08),
    "red": SwitchProfile(
        "Cherry MX Red (linear)", 0.0, 0.001, 3000, 135, 0.08, 0.45,
        0.12, 0.12, 0.04, 270, 0.06),
    "black": SwitchProfile(
        "Cherry MX Black (heavy linear)", 0.05, 0.002, 2600, 110, 0.09,
        0.6, 0.08, 0.10, 0.05, 220, 0.04),
    "gateron_yellow": SwitchProfile(
        "Gateron Yellow (smooth linear)", 0.03, 0.0015, 2900, 125, 0.085,
        0.42, 0.11, 0.11, 0.045, 250, 0.05),
    "razer_green": SwitchProfile(
        "Razer Green (clicky, sharp)", 0.85, 0.005, 5200, 220, 0.04,
        0.5, 0.3, 0.16, 0.025, 440, 0.15),
    "razer_yellow": SwitchProfile(
        "Razer Yellow (silent linear)", 0.02, 0.0012, 3000, 115, 0.075,
        0.38, 0.07, 0.09, 0.05, 230, 0.03),
    "logitech_mechanical": SwitchProfile(
        "Logitech Mechanical (tactile)", 0.4, 0.005, 3100, 170, 0.055,
        0.48, 0.19, 0.14, 0.032, 340, 0.09),
    "asus_gaming": SwitchProfile(
        "ASUS Gaming Keyboard (gaming)", 0.5, 0.0045, 3400, 185, 0.05,
        0.52, 0.22, 0.17, 0.03, 370, 0.11),
    "custom_mechanical": SwitchProfile(
        "Custom Mechanical (thocky)", 0.3, 0.006, 2400, 140, 0.07,
        0.58, 0.16, 0.13, 0.038, 280, 0.1, click_noise_color=0.7),
    "macbook": SwitchProfile(
        "MacBook Keyboard (scissor, shallow)", 0.55, 0.003, 3800, 260,
        0.03, 0.45, 0.2, 0.08, 0.02, 520, 0.05),
    "typewriter": SwitchProfile(
        "Typewriter (loud clack + bell)", 0.9, 0.008, 2200, 250, 0.06,
        0.7, 0.35, 0.25, 0.04, 500, 0.18, click_noise_color=0.5),
    "soft_membrane": SwitchProfile(
        "Soft Membrane (muffled rubber dome)", 0.1, 0.002, 1500, 95,
        0.12, 0.32, 0.09, 0.07, 0.055, 190, 0.05, click_noise_color=0.55),
    "retro_keyboard": SwitchProfile(
        "Retro Keyboard (clunky electric)", 0.7, 0.007, 1900, 200, 0.05,
        0.55, 0.25, 0.19, 0.035, 400, 0.13),
    "sci_fi_keyboard": SwitchProfile(
        "Sci-Fi Keyboard (electronic beep)", 0.4, 0.002, 4500, 330,
        0.025, 0.5, 0.15, 0.06, 0.02, 660, 0.1, body_wave="square"),
    "silent_mechanical": SwitchProfile(
        "Silent Mechanical (deep dampened)", 0.03, 0.0015, 1800, 100,
        0.1, 0.35, 0.08, 0.09, 0.06, 200, 0.04, click_noise_color=0.5),
    "clicky_keyboard": SwitchProfile(
        "Clicky Keyboard (generic clicky)", 0.65, 0.005, 4000, 195, 0.05,
        0.5, 0.24, 0.16, 0.03, 390, 0.12),
    "linear_keyboard": SwitchProfile(
        "Linear Keyboard (generic linear)", 0.04, 0.0015, 3000, 130,
        0.08, 0.44, 0.13, 0.11, 0.042, 260, 0.055),
    "tactile_keyboard": SwitchProfile(
        "Tactile Keyboard (generic tactile)", 0.42, 0.005, 3100, 175,
        0.055, 0.49, 0.19, 0.145, 0.033, 350, 0.095),

    # ── Legacy / extra profiles retained for compatibility ────────────

    "topre": SwitchProfile(
        "Topre (electro-capacitive)", 0.12, 0.004, 2000, 110, 0.12, 0.6,
        0.08, 0.22, 0.06, 220, 0.15, 0.02, 0.02),
    "buckling": SwitchProfile(
        "Buckling Spring (Model M)", 0.95, 0.008, 3500, 230, 0.05, 0.7,
        0.4, 0.3, 0.04, 460, 0.2, 0.06, 0.05),
    "gateron_ink": SwitchProfile(
        "Gateron Ink Black (linear)", 0.0, 0.001, 3000, 120, 0.09, 0.4,
        0.1, 0.1, 0.045, 240, 0.05, 0.04, 0.025),
    "kailh_box": SwitchProfile(
        "Kailh Box Jade (clicky)", 0.85, 0.005, 4800, 210, 0.04, 0.5,
        0.3, 0.2, 0.025, 420, 0.14, 0.05, 0.04),
    "silent": SwitchProfile(
        "Silent Red (linear, damped)", 0.0, 0.001, 3000, 100, 0.1, 0.35,
        0.05, 0.06, 0.05, 200, 0.03, 0.04, 0.015),
    "zealio": SwitchProfile(
        "Zealios V2 (tactile)", 0.45, 0.005, 3200, 175, 0.055, 0.52,
        0.2, 0.16, 0.032, 350, 0.1, 0.04, 0.03),
    "holypanda": SwitchProfile(
        "Holy Panda (tactile)", 0.6, 0.006, 3600, 200, 0.05, 0.6,
        0.28, 0.2, 0.03, 400, 0.15, 0.05, 0.04),
    "alps": SwitchProfile(
        "Alps Blue (clicky)", 0.8, 0.007, 4000, 205, 0.048, 0.62,
        0.32, 0.22, 0.03, 410, 0.16, 0.06, 0.05),
    "romerg": SwitchProfile(
        "Romer-G (tactile)", 0.3, 0.004, 2800, 150, 0.065, 0.42,
        0.15, 0.13, 0.038, 300, 0.07, 0.035, 0.03),
    "optical": SwitchProfile(
        "Optical Red (linear)", 0.05, 0.002, 3500, 145, 0.075, 0.4,
        0.14, 0.11, 0.04, 290, 0.06, 0.045, 0.03),
    "membrane": SwitchProfile(
        "Membrane (rubber dome)", 0.0, 0.001, 2000, 90, 0.14, 0.3,
        0.06, 0.08, 0.06, 180, 0.04, 0.02, 0.02, click_noise_color=0.6),
}

KEY_CLASSES = {
    "normal":    {"freq_mul": 1.00, "dur_mul": 1.00, "amp_mul": 1.00},
    "space":     {"freq_mul": 0.55, "dur_mul": 1.35, "amp_mul": 1.15},
    "enter":     {"freq_mul": 0.70, "dur_mul": 1.25, "amp_mul": 1.10},
    "backspace": {"freq_mul": 1.15, "dur_mul": 0.85, "amp_mul": 0.90},
    "tab":       {"freq_mul": 0.90, "dur_mul": 1.05, "amp_mul": 0.95},
    "modifier":  {"freq_mul": 0.80, "dur_mul": 0.90, "amp_mul": 0.70},
    "arrow":     {"freq_mul": 1.05, "dur_mul": 0.80, "amp_mul": 0.85},
    "function":  {"freq_mul": 0.95, "dur_mul": 1.10, "amp_mul": 0.90},
    "numpad":    {"freq_mul": 1.10, "dur_mul": 0.95, "amp_mul": 0.95},
    "letter":    {"freq_mul": 1.02, "dur_mul": 0.95, "amp_mul": 0.98},
    "number":    {"freq_mul": 1.08, "dur_mul": 0.90, "amp_mul": 0.95},
    "punct":     {"freq_mul": 1.12, "dur_mul": 0.85, "amp_mul": 0.90},
    "shift":     {"freq_mul": 0.75, "dur_mul": 0.85, "amp_mul": 0.65},
}

PROFILE_NAMES = {k: v.name for k, v in PROFILES.items()}
