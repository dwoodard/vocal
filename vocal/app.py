import threading

import rumps

from . import hotkey, settings
from .engine import Engine
from .selection import get_selection

SPEEDS = [1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0]
VOICES = [
    "af_heart", "af_bella", "af_nicole", "af_sarah", "af_sky",
    "am_adam", "am_michael", "bf_emma", "bf_isabella", "bm_george", "bm_lewis",
]


class Vocal(rumps.App):
    def __init__(self):
        super().__init__("Vocal", title="Vocal …", quit_button=None)
        self.cfg = settings.load()
        self.engine = Engine(self.cfg["voice"], self.cfg["speed"])
        self.speed_items = {}
        self.voice_items = {}

        speed_menu = rumps.MenuItem("Speed")
        for s in SPEEDS:
            item = rumps.MenuItem(f"{s:g}x", callback=self._set_speed)
            item.speed = s
            item.state = s == self.cfg["speed"]
            self.speed_items[s] = item
            speed_menu.add(item)

        voice_menu = rumps.MenuItem("Voice")
        for v in VOICES:
            item = rumps.MenuItem(v, callback=self._set_voice)
            item.state = v == self.cfg["voice"]
            self.voice_items[v] = item
            voice_menu.add(item)

        self.menu = [
            rumps.MenuItem("Read Selection (Option-Esc)", callback=lambda _: self.read()),
            rumps.MenuItem("Stop", callback=lambda _: self.engine.stop()),
            None,
            speed_menu,
            voice_menu,
            None,
            rumps.MenuItem("Quit Vocal", callback=lambda _: rumps.quit_application()),
        ]

        threading.Thread(target=self._load, daemon=True).start()
        if not hotkey.install(self.read):
            rumps.alert(
                "Vocal needs permission",
                "Allow Vocal's host app (Terminal, or the Python it runs under) in System Settings > "
                "Privacy & Security > Accessibility and Input Monitoring, then relaunch.",
            )

    def _load(self):
        self.engine.load()
        self.title = "Vocal"

    def read(self):
        if self.engine.speaking():
            self.engine.stop()
            return
        self.engine.speak(get_selection())

    def _set_speed(self, item):
        for i in self.speed_items.values():
            i.state = False
        item.state = True
        self.engine.speed = self.cfg["speed"] = item.speed
        settings.save(self.cfg)

    def _set_voice(self, item):
        for i in self.voice_items.values():
            i.state = False
        item.state = True
        self.engine.voice = self.cfg["voice"] = item.title
        settings.save(self.cfg)


def main():
    Vocal().run()


if __name__ == "__main__":
    main()
