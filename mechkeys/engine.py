"""Core engine: ties listener + audio + profiles together.

Supports:
- per-switch profiles with distinct press/release timbres,
- per-key-class overrides (WASD, space, enter, backspace, shift, ...),
- custom WAV sample packs,
- on_press / on_release sound separation,
- volume, pitch/reverb-ish character, clipping protection.
"""
import threading
import time
from pathlib import Path

from . import config as cfgmod
from .profiles import PROFILES, KEY_CLASSES
from .audio import AudioEngine, synth_variants, synth_release_variants, load_samples
from .listener import make_listener
from . import foxguard


class MechKeysEngine:
    def __init__(self, cfg=None):
        self.cfg = cfg if cfg is not None else foxguard.safe_load_config()
        self.cfg = foxguard.validate_config(self.cfg)
        foxguard.harden_paths()
        self.audio = AudioEngine(volume=self.cfg["volume"])
        self._press_buffers = {}
        self._release_buffers = {}
        self._key_overrides = {}   # key name -> {"press": path, "release": path}
        self._custom_dir = None
        self.listener = None
        self.running = False
        self.key_count = 0
        self._lock = threading.Lock()
        self._rate = foxguard.RateLimiter()
        self._rebuild_buffers()

    # ---- configuration -------------------------------------------------

    def _rebuild_buffers(self):
        prof = PROFILES[self.cfg["profile"]]
        self._press_buffers = {}
        self._release_buffers = {}
        for kc in KEY_CLASSES:
            pbufs = synth_variants(prof, kc, 5)
            rbufs = synth_release_variants(prof, kc, 5)
            self._press_buffers[kc] = [b for b in pbufs if foxguard.sanitize_buffer(b)] or pbufs
            self._release_buffers[kc] = [b for b in rbufs if foxguard.sanitize_buffer(b)] or rbufs

    def set_profile(self, name):
        from .profiles import PROFILES as P
        if name not in P:
            return False
        self.cfg["profile"] = name
        self._rebuild_buffers()
        cfgmod.save(self.cfg)
        foxguard.harden_paths()
        return True

    def set_volume(self, v):
        self.cfg["volume"] = max(0.0, min(1.0, float(v)))
        self.audio.set_volume(self.cfg["volume"])
        cfgmod.save(self.cfg)

    def set_enabled(self, enabled):
        self.cfg["enabled"] = bool(enabled)
        cfgmod.save(self.cfg)

    def set_play_modifiers(self, v):
        self.cfg["play_modifiers"] = bool(v)
        cfgmod.save(self.cfg)

    def set_key_override(self, key_name, press_path=None, release_path=None):
        """Assign a WAV file to a specific key (e.g. 'space', 'enter')."""
        entry = self._key_overrides.get(key_name, {})
        if press_path:
            entry["press"] = press_path
        if release_path:
            entry["release"] = release_path
        if not entry:
            self._key_overrides.pop(key_name, None)
        else:
            self._key_overrides[key_name] = entry
        cfgmod.save(self.cfg)

    def remove_key_override(self, key_name):
        self._key_overrides.pop(key_name, None)
        cfgmod.save(self.cfg)

    # ---- playback ------------------------------------------------------

    def _resolve_buffers(self, key_name, key_class, press: bool):
        """Return buffers for a key press/release."""
        override = self._key_overrides.get(key_name)
        kind = "press" if press else "release"
        if override and override.get(kind):
            try:
                from .audio import _load_wav
                buf = _load_wav(override[kind])
                if buf is not None:
                    return [buf]
            except Exception:
                pass
        if press:
            return self._press_buffers.get(key_class, self._press_buffers.get("normal"))
        return self._release_buffers.get(key_class, self._release_buffers.get("normal"))

    def _on_key(self, key_name, key_class, value):
        """value: 1 = press, 0 = release (evdev)."""
        if not self.cfg.get("enabled", True):
            return
        if key_class == "modifier" and not self.cfg.get("play_modifiers", True) and value == 1:
            return
        if not self._rate.allow():
            return
        press = value == 1
        buffers = self._resolve_buffers(key_name, key_class, press)
        if buffers:
            self.audio.play(buffers)
        with self._lock:
            self.key_count += 1

    def start(self):
        if self.running:
            return
        self.running = True
        self.listener = make_listener(self._on_key)
        self.listener.start()

    def stop(self):
        self.running = False
        if self.listener is not None:
            try:
                self.listener.stop()
            except Exception:
                pass
            self.listener = None

    def keyboard_count(self):
        l = self.listener
        if l is None:
            return 0
        devs = getattr(l, "devices", None)
        if devs is not None:
            return len(devs)
        return 1 if getattr(l, "running", False) else 0

    def close(self):
        self.stop()
        self.audio.close()
        cfgmod.save(self.cfg)
        foxguard.harden_paths()
