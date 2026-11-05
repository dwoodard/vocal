import queue
import re
import threading
import unicodedata
import warnings

import numpy as np
import sounddevice as sd
from audiotsm import wsola
from audiotsm.io.array import ArrayReader, ArrayWriter

from . import replacements
from .normalize import expand_units

warnings.filterwarnings("ignore")

SAMPLE_RATE = 24000
# Kokoro pads every segment with 250-450 ms of silence on each side. Trim it and
# insert our own, shorter pause so sentences flow instead of arriving in chunks.
SILENCE = 0.01
EDGE = int(0.02 * SAMPLE_RATE)
FADE = int(0.005 * SAMPLE_RATE)
LEAD_IN = 0.25
# Speed is read once per block, so a change is heard about this soon.
BLOCK = int(0.15 * SAMPLE_RATE)
# Split after sentence end only when a capital follows, so "e.g. this" stays together.
SPLIT = r'(?<=[.!?])\s+(?=[A-Z"“(])|\n+'


# Symbols that have a spoken meaning and stay when skipping symbols.
KEEP_SYMBOLS = set("$+=%&@")
LINE_MARKER = re.compile(r"^\s*(?:#{1,6}\s+|>\s*|[-*•▪◦‣]\s+|\d+[.)]\s+)")


def strip_symbols(text: str) -> str:
    """Drop markdown, emoji and symbols. Headings and list items end with a period so they pause."""
    lines = []
    for line in text.split("\n"):
        stripped = LINE_MARKER.sub("", line).strip()
        if stripped != line.strip() and stripped and stripped[-1] not in ".!?:;,":
            stripped += "."
        lines.append(stripped if stripped != line.strip() else line)
    text = "\n".join(lines)
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"\[\d+(?:[,\s–-]+\d+)*\]", " ", text)
    out = []
    for ch in text:
        category = unicodedata.category(ch)
        if category[0] in "SC" and ch not in KEEP_SYMBOLS and ch not in "\n\t":
            out.append(" ")
        elif ch in "*#`~^|<>{}[]\\_":
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


URL = re.compile(r"(?:https?://|www\.)[^\s<>\"]+", re.I)


def _say_domain(match: re.Match) -> str:
    url = match.group(0)
    tail = re.search(r"[.,;:!?)\]]+$", url)
    trailing = tail.group(0) if tail else ""
    host = re.sub(r"^(?:https?://)?(?:www\.)?", "", url[: len(url) - len(trailing)], flags=re.I)
    host = re.split(r"[/?#:]", host)[0]
    return host.replace(".", " dot ") + trailing


def clean(text: str, skip_symbols: bool = True, short_links: bool = True, units: bool = True, use_replacements: bool = True) -> str:
    """Undo hard line wraps so the model reads sentences, not visual lines."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if use_replacements:
        text = replacements.apply(text)
    if units:
        text = expand_units(text, replacements.units())
    if short_links:
        text = URL.sub(_say_domain, text)
    if skip_symbols:
        text = strip_symbols(text)
    text = re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", text)
    paragraphs = (" ".join(p.split()) for p in re.split(r"\n\s*\n", text))
    return "\n".join(p for p in paragraphs if p)


def trim(audio: np.ndarray) -> np.ndarray:
    """Cut leading and trailing silence, keep a short margin, and fade the edges."""
    loud = np.flatnonzero(np.abs(audio) > SILENCE)
    if loud.size == 0:
        return audio[:0]
    audio = audio[max(loud[0] - EDGE, 0) : loud[-1] + EDGE].copy()
    ramp = np.linspace(0, 1, FADE, dtype=np.float32)
    audio[:FADE] *= ramp
    audio[-FADE:] *= ramp[::-1]
    return audio


class Stretcher:
    """Streaming pitch-preserving speed-up. The speed can change between blocks."""

    def __init__(self, speed: float):
        self._tsm = wsola(1, speed=speed, frame_length=1024, synthesis_hop=256, tolerance=512)

    def process(self, audio: np.ndarray, speed: float) -> np.ndarray:
        self._tsm.set_speed(speed)
        reader, writer = ArrayReader(audio.reshape(1, -1)), ArrayWriter(1)
        finished = False
        while not (finished and reader.empty):
            self._tsm.read_from(reader)
            _, finished = self._tsm.write_to(writer)
        return writer.data.reshape(-1).astype(np.float32)

    def flush(self) -> np.ndarray:
        writer, finished = ArrayWriter(1), False
        while not finished:
            _, finished = self._tsm.flush_to(writer)
        return writer.data.reshape(-1).astype(np.float32)


def silence(seconds: float) -> np.ndarray:
    return np.zeros(int(seconds * SAMPLE_RATE), dtype=np.float32)


class _Session:
    """One utterance. The producer synthesizes ahead while a player thread writes audio.

    Playback uses blocking writes, so PortAudio's own thread feeds the device from a C
    buffer. A Python audio callback can miss its deadline while the model holds the GIL,
    which is heard as pops.
    """

    def __init__(self, get_speed):
        self.get_speed = get_speed
        self.chunks = queue.Queue()
        self.cancelled = threading.Event()
        self.done = threading.Event()
        self.stream = None
        threading.Thread(target=self._play, daemon=True).start()

    def push(self, audio: np.ndarray) -> None:
        self.chunks.put(audio)

    def finish(self) -> None:
        self.chunks.put(None)

    def cancel(self) -> None:
        self.cancelled.set()
        self.chunks.put(None)
        stream = self.stream
        if stream is not None:
            try:
                stream.abort()
            except sd.PortAudioError:
                pass
        self.done.set()

    def _play(self) -> None:
        try:
            audio = self.chunks.get()
            if audio is None or self.cancelled.is_set():
                return
            self.stream = stream = sd.OutputStream(
                samplerate=SAMPLE_RATE, channels=1, dtype="float32", latency="high"
            )
            stream.start()
            # Lead-in lets the output device wake up before speech starts.
            stream.write(silence(LEAD_IN))
            stretcher = Stretcher(self.get_speed())
            while audio is not None and not self.cancelled.is_set():
                for i in range(0, len(audio), BLOCK):
                    if self.cancelled.is_set():
                        break
                    out = stretcher.process(audio[i : i + BLOCK], self.get_speed())
                    if out.size:
                        stream.write(out.reshape(-1, 1))
                audio = self.chunks.get()
            if not self.cancelled.is_set():
                tail = stretcher.flush()
                if tail.size:
                    stream.write(tail.reshape(-1, 1))
                stream.stop()
            stream.close()
        except sd.PortAudioError:
            pass
        finally:
            self.done.set()


class Engine:
    """Kokoro speech engine. Keeps the model loaded and streams audio without gaps."""

    def __init__(self, voice: str, speed: float, sentence_pause: float, paragraph_pause: float, skip_symbols: bool, short_links: bool, units: bool, use_replacements: bool):
        self.voice = voice
        self.use_replacements = use_replacements
        self.units = units
        self.short_links = short_links
        self.skip_symbols = skip_symbols
        self.sentence_pause = sentence_pause
        self.paragraph_pause = paragraph_pause
        self.speed = speed
        self.ready = threading.Event()
        self._pipe = None
        self._session = None
        self._lock = threading.Lock()

    def load(self) -> None:
        from kokoro import KPipeline

        self._pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
        list(self._pipe("Ready.", voice=self.voice))
        self.ready.set()

    def speaking(self) -> bool:
        session = self._session
        return session is not None and not session.done.is_set()

    def stop(self) -> None:
        with self._lock:
            if self._session is not None:
                self._session.cancel()

    def speak(self, text: str) -> None:
        text = clean(text, self.skip_symbols, self.short_links, self.units, self.use_replacements)
        if not self.ready.is_set() or not text:
            return
        with self._lock:
            if self._session is not None:
                self._session.cancel()
            session = self._session = _Session(lambda: self.speed)
        threading.Thread(
            target=self._run, args=(text, session, self.voice), daemon=True
        ).start()

    def _run(self, text: str, session: _Session, voice: str) -> None:
        try:
            first = True
            for paragraph in text.split("\n"):
                new_paragraph = True
                for _, _, audio in self._pipe(paragraph, voice=voice, split_pattern=SPLIT):
                    if session.cancelled.is_set():
                        return
                    audio = trim(np.asarray(audio, dtype=np.float32))
                    if not audio.size:
                        continue
                    if not first:
                        pause = self.paragraph_pause if new_paragraph else self.sentence_pause
                        audio = np.concatenate([silence(pause), audio])
                    first = new_paragraph = False
                    session.push(audio)
        finally:
            if not session.cancelled.is_set():
                session.finish()
