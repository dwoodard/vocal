<p align="center">
  <img src="docs/icon.svg" width="128" alt="Vocal icon">
</p>

<h1 align="center">Vocal</h1>

Menu bar text-to-speech for macOS. Select text in any app, press **Option-Esc**, and Vocal reads it aloud using the local [Kokoro](https://github.com/hexgrad/kokoro) model (82M parameters). Everything runs on your machine after the first model download.

## Features

- Global hotkey: **Option-Esc** reads the current selection. Press it again to stop.
- Works in any app. Vocal sends Cmd-C, reads the clipboard, then restores your previous clipboard text.
- Menu bar panel with a speed slider (0.5x to 3.0x, default 1.5x).
- 11 voices (US and UK, male and female). Default is Heart.
- Animated waveform icon: faded while the model loads, animated while speaking.
- Settings are saved to `~/Library/Application Support/Vocal/settings.json`.

## Requirements

| Requirement | Why |
|---|---|
| macOS | Uses AppKit and Quartz event taps |
| Python 3.12 (exactly: `>=3.12,<3.13`) | Pinned in `pyproject.toml` |
| [uv](https://docs.astral.sh/uv/) | Creates the venv and installs Python dependencies |
| [Homebrew](https://brew.sh) + `espeak-ng` | Kokoro's phonemizer uses it for out-of-dictionary words |
| Internet on first launch | Downloads the Kokoro model (about 330 MB) from Hugging Face |

Python packages (installed automatically): `kokoro>=0.9`, `sounddevice`, `rumps`, `pyobjc-framework-Quartz`, `pyobjc-framework-Cocoa`.

## Install

```bash
# 1. System dependencies
brew install espeak-ng
curl -LsSf https://astral.sh/uv/install.sh | sh   # skip if uv is already installed

# 2. Get the code
git clone git@github.com:dwoodard/vocal.git
cd vocal

# 3. Create the venv with Python 3.12 and install Vocal
uv venv --python 3.12
uv pip install -e .
```

## Run

```bash
.venv/bin/vocal
```

The first launch downloads the model, so the icon stays faded for a while. Once the bars turn solid, Vocal is ready.

## Grant permissions (required)

The hotkey and copy simulation need macOS permissions. Without them, Vocal shows a "Vocal needs permission" alert.

1. Open **System Settings > Privacy & Security**.
2. Add and enable the app that launches Vocal (Terminal, iTerm, VS Code, or the Python binary) under:
   - **Accessibility**
   - **Input Monitoring**
3. Quit and relaunch Vocal.

## Usage

1. Select text in any app.
2. Press **Option-Esc**. Vocal reads it sentence by sentence.
3. Press **Option-Esc** again to stop.

Click the menu bar icon to change speed or pick a voice. Choose **Quit Vocal** to exit.

## Troubleshooting

- **"Vocal needs permission" alert**: grant Accessibility and Input Monitoring to the launching app, then relaunch.
- **Nothing is read**: the icon must be solid (model loaded). Also confirm text is actually selected, since Vocal relies on Cmd-C working in that app.
- **`requires-python` error**: the project needs Python 3.12 specifically. Use `uv venv --python 3.12`.
- **Phonemizer or espeak errors**: run `brew install espeak-ng`.

## Project layout

| File | Role |
|---|---|
| `vocal/app.py` | Menu bar app, state, wiring |
| `vocal/engine.py` | Kokoro loading and gapless streaming playback via `sounddevice` |
| `vocal/hotkey.py` | Global Option-Esc event tap |
| `vocal/selection.py` | Copies the selection and restores the clipboard |
| `vocal/settings.py` | JSON settings persistence |
| `vocal/ui.py` | Speed slider panel, voice list, drawn waveform icon |
