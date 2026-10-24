import subprocess
import threading

import rumps
from ApplicationServices import AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt
from Quartz import CGRequestListenEventAccess

from . import hotkey, settings, ui
from .engine import Engine
from .selection import get_selection


class Vocal(rumps.App):
    def __init__(self):
        super().__init__("Vocal", title="", quit_button=None)
        self.cfg = settings.load()
        self.engine = Engine(self.cfg["voice"], self.cfg["speed"])
        self._state = None
        self._phase = 0.0

        view, self._controls = ui.build_view(self, self.cfg["speed"])
        panel = rumps.MenuItem("controls")
        panel._menuitem.setView_(view)
        self.voice_menu = rumps.MenuItem(f"Voice: {ui.voice_title(self.cfg['voice'])}")
        self.voice_items = {}
        for voice_id, *_ in ui.VOICES:
            item = rumps.MenuItem(ui.voice_title(voice_id), callback=self._pick_voice)
            item.voice_id = voice_id
            item.state = voice_id == self.cfg["voice"]
            self.voice_items[voice_id] = item
            self.voice_menu.add(item)
        self.menu = [panel, self.voice_menu, None, rumps.MenuItem("Quit Vocal", callback=lambda _: rumps.quit_application())]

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
        for i in self.voice_items.values():
            i.state = False
        item.state = True
        self.engine.voice = self.cfg["voice"] = item.voice_id
        self.voice_menu.title = f"Voice: {ui.voice_title(item.voice_id)}"
        settings.save(self.cfg)


def main():
    Vocal().run()


if __name__ == "__main__":
    main()
