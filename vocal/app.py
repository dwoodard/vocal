import subprocess
import threading

import rumps
from AppKit import NSApp
from ApplicationServices import AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt
from Quartz import CGRequestListenEventAccess

from . import hotkey, replacements, settings, ui
from .engine import Engine
from .selection import get_selection


class Vocal(rumps.App):
    def __init__(self):
        super().__init__("Vocal", title="", quit_button=None)
        self.cfg = settings.load()
        replacements.ensure_file()
        self.engine = Engine(self.cfg["voice"], self.cfg["speed"], self.cfg["sentence_pause"], self.cfg["paragraph_pause"], self.cfg["skip_symbols"], self.cfg["short_links"], self.cfg["units"], self.cfg["use_replacements"])
        self._state = None
        self._phase = 0.0

        view, self._controls = ui.build_view(self, self.cfg["speed"])
        panel = rumps.MenuItem("controls")
        panel._menuitem.setView_(view)
        self.voice_menu = rumps.MenuItem(f"Voice: {ui.voice_title(self.cfg['voice'])}")
        self.voice_items = {}
        accent = None
        for voice_id, _, voice_accent, _ in ui.VOICES:
            if voice_accent != accent:
                accent = voice_accent
                if self.voice_menu:
                    self.voice_menu.add(None)
                self.voice_menu.add(rumps.MenuItem({"US": "US English", "UK": "UK English"}[accent]))
            item = rumps.MenuItem(ui.voice_label(voice_id), callback=self._pick_voice)
            item.voice_id = voice_id
            item.state = voice_id == self.cfg["voice"]
            self.voice_items[voice_id] = item
            self.voice_menu.add(item)
        self.settings_window, self._settings_controls = ui.build_settings_window(self, self.cfg)
        settings_item = rumps.MenuItem("Settings…", callback=self._open_settings)
        replacements_item = rumps.MenuItem("Edit Replacements & Units…", callback=lambda _: self.open_replacements())
        self.menu = [panel, self.voice_menu, settings_item, replacements_item, None, rumps.MenuItem("Quit Vocal", callback=lambda _: rumps.quit_application())]

        threading.Thread(target=self.engine.load, daemon=True).start()
        self._timer = rumps.Timer(self._refresh, 0.12)
        self._timer.start()
        self.permission_item = rumps.MenuItem("Hotkey needs permission…", callback=self._open_privacy)
        self.menu.insert_before("Quit Vocal", self.permission_item)
        self._ticks = 0
        self._hotkey_ok = hotkey.install(self.read)
        if not self._hotkey_ok:
            # Ask macOS to list this app in Privacy settings. Non-blocking: the icon still shows.
            AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: True})
            CGRequestListenEventAccess()
        self.permission_item._menuitem.setHidden_(self._hotkey_ok)

    def _open_privacy(self, _):
        for pane in ("Privacy_Accessibility", "Privacy_ListenEvent"):
            subprocess.run(["open", f"x-apple.systempreferences:com.apple.preference.security?{pane}"])

    def _refresh(self, _):
        if not self.engine.ready.is_set():
            state = "loading"
        else:
            state = "speaking" if self.engine.speaking() else "idle"
        self._phase += 0.6
        self._ticks += 1
        if not self._hotkey_ok and self._ticks % 17 == 0 and hotkey.install(self.read):
            self._hotkey_ok = True
            self.permission_item._menuitem.setHidden_(True)
        if state != self._state or state == "speaking":
            if state != self._state:
                self._controls.set_speaking(state == "speaking")
            self._state = state
            self._nsapp.nsstatusitem.button().setImage_(ui.icon(state, self._phase))

    def read(self):
        if self.engine.speaking():
            self.engine.stop()
            return
        self.engine.speak(get_selection())

    def set_speed(self, speed: float):
        self.engine.speed = self.cfg["speed"] = speed
        settings.save(self.cfg)

    def _pick_voice(self, item):
        self.select_voice(item.voice_id)

    def select_voice(self, voice_id: str, preview: bool = False):
        """Menu bar picks are silent. The settings list passes preview=True."""
        for i in self.voice_items.values():
            i.state = False
        self.voice_items[voice_id].state = True
        self.engine.voice = self.cfg["voice"] = voice_id
        self.voice_menu.title = f"Voice: {ui.voice_title(voice_id)}"
        settings.save(self.cfg)
        self._settings_controls.show_voice(voice_id)
        if preview:
            self.engine.speak(f"Hi, I'm {ui.voice_name(voice_id)}. This is how I sound.")

    def _open_settings(self, _):
        if ui.login.available():
            self._settings_controls.refresh_login()
        NSApp.activateIgnoringOtherApps_(True)
        self.settings_window.makeKeyAndOrderFront_(None)

    def open_replacements(self):
        replacements.ensure_file()
        path = str(replacements.PATH)
        # Prefer VS Code. If it is not installed, use the default app for .txt files.
        if subprocess.run(["open", "-a", "Visual Studio Code", path], capture_output=True).returncode:
            subprocess.run(["open", path])

    def set_option(self, key: str, value):
        setattr(self.engine, key, value)
        self.cfg[key] = value
        settings.save(self.cfg)


def main():
    Vocal().run()


if __name__ == "__main__":
    main()
