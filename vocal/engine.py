import subprocess
import tempfile
import threading
import warnings

import soundfile as sf

warnings.filterwarnings("ignore")


class Engine:
    """Kokoro speech engine. Keeps the model loaded and plays sentence by sentence."""

    def __init__(self, voice: str, speed: float):
        self.voice = voice
        self.speed = speed
        self.ready = threading.Event()
        self._pipe = None
        self._gen = 0
        self._player = None
        self._lock = threading.Lock()

    def load(self) -> None:
        from kokoro import KPipeline

        self._pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
        list(self._pipe("Ready.", voice=self.voice))
        self.ready.set()

    def speaking(self) -> bool:
        return self._player is not None and self._player.poll() is None

    def stop(self) -> None:
        with self._lock:
            self._gen += 1
            if self.speaking():
                self._player.terminate()

    def speak(self, text: str) -> None:
        if not self.ready.is_set() or not text.strip():
            return
        self.stop()
        gen = self._gen
        threading.Thread(target=self._run, args=(text, gen), daemon=True).start()

    def _run(self, text: str, gen: int) -> None:
        for _, _, audio in self._pipe(text, voice=self.voice, speed=self.speed):
            if gen != self._gen:
                return
            with tempfile.NamedTemporaryFile(suffix=".wav") as f:
                sf.write(f.name, audio, 24000)
                with self._lock:
                    if gen != self._gen:
                        return
                    self._player = subprocess.Popen(["afplay", f.name])
                self._player.wait()
