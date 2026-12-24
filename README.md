# ASTRA

ASTRA is a small **Python voice-assistant prototype for Kali Linux**. It listens for a wake phrase, speaks a Hindi greeting, loops a user-supplied music file, and shuts down on a stop phrase or ESC.

> **Scope:** ASTRA is a prototype, not a complete JARVIS. It does not answer general questions, search the internet, open applications, manage files, control cybersecurity tools, or store conversation memory.

![ASTRA interface preview](docs/screenshots/astra-hud.png)

**[Watch the scripted demo video](docs/demo/astra-demo.mp4)** · [Demo notes](docs/demo/README.md)

## Quick start — no microphone or models needed

Python 3.10+ is required. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m astra --demo
```

The demo uses scripted transcripts. It does **not** use a microphone, download Whisper, synthesize speech, or play music.

Run the tests with either standard-library unittest or pytest:

```bash
python -m unittest discover -s tests -v
# or, after installing the development extras:
pytest
```

## Real voice setup on Kali Linux

Install the system audio tools, then the Python voice dependencies:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip ffmpeg alsa-utils libportaudio2
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Create the local asset directories and add your own files:

```bash
mkdir -p models assets
# Place the Hindi Piper voice here:
#   models/hi_IN-pratham-medium.onnx
# Place your own music file here (or set ASTRA_MUSIC_FILE to another path):
#   assets/back_in_black_intro.mp3
```

The model and music files are intentionally not committed. Use a Piper Hindi voice named `hi_IN-pratham-medium`; its optional `.onnx.json` config can be supplied with `ASTRA_PIPER_CONFIG`. Whisper `tiny` is downloaded by `faster-whisper` on first use, so the first real run needs internet access.

Check the complete setup before starting:

```bash
python -m astra --check
python -m astra
```

If you do not want background music, use:

```bash
python -m astra --no-music
```

The real runtime requires a working microphone, ALSA output, Piper, and the configured model. `--demo` is the supported way to try the command flow on a machine without those resources.

## Commands

| Input | ASTRA behavior |
| --- | --- |
| `activate Astra` or `activate` | Speak the Hindi greeting and start the configured music loop |
| `stop`, `stop Astra`, or `exit Astra` | Speak the stop message, stop music, and exit |
| `ESC` | Request the same safe shutdown (requires `pynput` and a desktop session) |
| `Ctrl+C` | Stop cleanly |
| Anything else | Ignore it and continue listening |

Stop phrases are checked before wake phrases, so a transcript containing both cannot accidentally activate ASTRA.

## Configuration

Settings can be supplied with environment variables or CLI flags. Relative paths are resolved from the directory where ASTRA is launched.

| Variable | Default | Purpose |
| --- | --- | --- |
| `ASTRA_WHISPER_MODEL` | `tiny` | faster-whisper model size |
| `ASTRA_WHISPER_DEVICE` | `cpu` | Whisper compute device |
| `ASTRA_WHISPER_COMPUTE_TYPE` | `int8` | Whisper compute type |
| `ASTRA_WHISPER_LANGUAGE` | `en` | recognition language for commands |
| `ASTRA_AUDIO_DEVICE` | system default | PortAudio input name or index |
| `ASTRA_RECORD_SECONDS` | `3` | length of each recording |
| `ASTRA_PIPER_MODEL` | `models/hi_IN-pratham-medium.onnx` | Hindi Piper model |
| `ASTRA_PIPER_CONFIG` | unset | optional Piper JSON config |
| `ASTRA_MUSIC_FILE` | `assets/back_in_black_intro.mp3` | music to loop; empty disables music |
| `ASTRA_WAKE_WORDS` | `activate astra,activate` | comma-separated wake phrases |
| `ASTRA_STOP_WORDS` | `stop,stop astra,exit astra` | comma-separated stop phrases |

For example:

```bash
export ASTRA_PIPER_MODEL="$PWD/models/hi_IN-pratham-medium.onnx"
export ASTRA_MUSIC_FILE="$PWD/assets/back_in_black_intro.mp3"
python -m astra --whisper-model tiny --record-seconds 3
```

## How it works

```text
microphone (48 kHz)
      |
      v
short WAV recording --FFmpeg--> mono 16 kHz WAV
      |
      v
faster-whisper (tiny) -> transcript -> command classifier
                                      |
                                      +-- wake --> Piper Hindi TTS -> aplay
                                      |                         +-> ffplay music loop
                                      |
                                      +-- stop/ESC --> stop music and exit
```

- `astra/assistant.py` owns the small, testable state machine.
- `astra/audio.py` handles recording, conversion, and Whisper transcription.
- `astra/output.py` handles Piper speech and looping FFplay music.
- `astra/keyboard.py` provides the optional background ESC listener.
- `astra/demo.py` provides the hardware-free scripted demonstration.
- `astra/commands.py` performs side-effect-free command classification.

## Screenshots and video

- `docs/screenshots/astra-hud.png` — rendered red/gold interface preview.
- `docs/screenshots/astra-stop.png` — stopped-state interface preview.
- `docs/demo/astra-demo.mp4` — scripted activation, greeting, music, and stop sequence.

These are **demo assets**, not claims of a physical microphone or speaker test. The video is a simulated interface demonstration generated by `tools/render_demo.py`; real voice recognition still needs the setup above. The current application HUD is a clean console HUD; the red/gold desktop HUD remains a future interface goal.

## Current limitations and next stages

The prototype deliberately leaves general AI and sensitive computer control out of scope. A sensible next roadmap is:

1. Make microphone capture, wake-word detection, and Hindi/English recognition reliable.
2. Add a local or online AI brain for questions and natural conversation.
3. Add application/file/system control only with explicit confirmation for sensitive actions.
4. Add defensive cybersecurity explanations and lab-report helpers.
5. Add user preferences and conversation memory.
6. Build the futuristic red-and-gold desktop HUD and animations.

## Project layout

```text
astra/                 Python package
tests/                 dependency-free regression tests
docs/screenshots/      interface preview
docs/demo/             scripted MP4 demo and notes
tools/render_demo.py   reproducible visual asset generator
assets/                user-supplied audio (not committed)
models/                user-supplied Piper model (not committed)
```
