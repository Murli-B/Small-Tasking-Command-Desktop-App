# ASTRA

ASTRA ek chhota **Python voice-assistant prototype** hai jo Kali Linux par chalta hai. Ye microphone se wake phrase sunta hai, Hindi greeting bolta hai, apni music file loop karta hai, aur stop phrase ya ESC par band hota hai.

> **Scope:** Ye complete JARVIS nahi hai. Abhi general questions, internet search, application/file control, cybersecurity tools, ya conversation memory nahi hai.

![ASTRA interface preview](docs/screenshots/astra-hud.png)

[Demo video dekhein](docs/demo/astra-demo.mp4) · [Customization guide](docs/CUSTOMIZATION.md) · [Demo notes](docs/demo/README.md)

## Pehle demo chala kar dekho

Python 3.10+ chahiye. Repository root se:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m astra --demo
```

Demo mein scripted transcripts use hote hain. Ismein microphone, Whisper download, speech synthesis, ya music playback nahi hota.

Tests:

```bash
python -m unittest discover -s tests -v
# Development extras install hone ke baad:
pytest
```

## Real voice setup on Kali Linux

System audio tools aur Python dependencies install karein:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip ffmpeg alsa-utils libportaudio2
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Local asset folders banayein aur apni files rakhein:

```bash
mkdir -p models assets
# Hindi Piper voice:
#   models/hi_IN-pratham-medium.onnx
# Apni music file (ya ASTRA_MUSIC_FILE se doosra path):
#   assets/back_in_black_intro.mp3
```

Model aur music files intentionally commit nahi kiye gaye hain. Piper ke liye `hi_IN-pratham-medium` voice use karein; uske matching `.onnx.json` config ko `ASTRA_PIPER_CONFIG` se de sakte hain. Whisper `tiny` pehli real run par `faster-whisper` se download hota hai, isliye pehle run mein internet chahiye.

Setup check aur start:

```bash
python -m astra --check
python -m astra
```

Music ke bina chalana ho to:

```bash
python -m astra --no-music
```

Real runtime ke liye working microphone, ALSA output, Piper, aur configured model chahiye. Hardware ke bina command flow ke liye `--demo` use karein.

## Commands

| Input | ASTRA behavior |
| --- | --- |
| `activate Astra` ya `activate` | Hindi greeting sunaaye aur configured music loop start kare |
| `stop`, `stop Astra`, ya `exit Astra` | Stop message sunaaye, music band kare, aur exit ho |
| `ESC` | Safe shutdown request (desktop session aur `pynput` chahiye) |
| `Ctrl+C` | Cleanly stop kare |
| Doosra kuch bhi | Ignore kare aur listening continue rahe |

Stop phrases pehle check hote hain, isliye wake aur stop dono language ek transcript mein hone par bhi safe shutdown path chalta hai.

## Apne hisaab se customize karein

Common changes ke liye environment variables ya CLI flags ka use karein. Relative paths us directory se resolve hote hain jahan ASTRA launch hota hai.

| Variable | Default | Kaam |
| --- | --- | --- |
| `ASTRA_WHISPER_MODEL` | `tiny` | faster-whisper model size |
| `ASTRA_WHISPER_DEVICE` | `cpu` | Whisper compute device |
| `ASTRA_WHISPER_COMPUTE_TYPE` | `int8` | Whisper compute type |
| `ASTRA_WHISPER_LANGUAGE` | `en` | command recognition language |
| `ASTRA_AUDIO_DEVICE` | system default | PortAudio input name/index |
| `ASTRA_RECORD_SECONDS` | `3` | har recording ki length |
| `ASTRA_INPUT_SAMPLE_RATE` | `48000` | microphone sample rate |
| `ASTRA_WHISPER_SAMPLE_RATE` | `16000` | Whisper input sample rate |
| `ASTRA_PIPER_MODEL` | `models/hi_IN-pratham-medium.onnx` | Hindi Piper model |
| `ASTRA_PIPER_CONFIG` | unset | optional Piper JSON config |
| `ASTRA_MUSIC_FILE` | `assets/back_in_black_intro.mp3` | loop hone wali music; khali = off |
| `ASTRA_WAKE_WORDS` | `activate astra,activate` | comma-separated wake phrases |
| `ASTRA_STOP_WORDS` | `stop,stop astra,exit astra` | comma-separated stop phrases |
| `ASTRA_GREETING` | Hindi greeting | activation par bolne wala text |
| `ASTRA_STOP_MESSAGE` | Hindi stop message | shutdown par bolne wala text |

Example:

```bash
export ASTRA_WAKE_WORDS="hello astra,activate"
export ASTRA_RECORD_SECONDS="2"
export ASTRA_MUSIC_FILE="$PWD/assets/my-track.mp3"
python -m astra --whisper-model tiny
```

Microphone devices, voice models, GPU settings, naye command actions, HUD colors, aur troubleshooting ke detailed examples ke liye **[customization guide](docs/CUSTOMIZATION.md)** dekhein. Settings process start par padhi jaati hain; change ke baad restart karein.

## Kaam kaise karta hai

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

- `astra/assistant.py` command-loop state machine handle karta hai.
- `astra/audio.py` recording, conversion, aur Whisper transcription karta hai.
- `astra/output.py` Piper speech aur looping FFplay music handle karta hai.
- `astra/keyboard.py` optional background ESC listener deta hai.
- `astra/demo.py` hardware-free scripted demonstration deta hai.
- `astra/commands.py` side-effect-free command classification karta hai.

## Screenshots aur video

- `docs/screenshots/astra-hud.png` — rendered red/gold interface preview.
- `docs/screenshots/astra-stop.png` — stopped-state interface preview.
- `docs/demo/astra-demo.mp4` — scripted activation, greeting, music, aur stop sequence.

Ye **demo assets** hain, physical microphone/speaker test ka claim nahi. Video `tools/render_demo.py` se banaya gaya simulated interface demonstration hai. Current application HUD console-based hai; red/gold desktop HUD future goal hai.

## Abhi kya limited hai

Prototype deliberately general AI aur sensitive computer control se bahar rakhta hai. Agla sensible roadmap:

1. Microphone, wake-word detection, aur Hindi/English recognition reliable banana.
2. Questions/natural conversation ke liye local ya online AI brain add karna.
3. Application/file/system control sirf explicit confirmation ke saath add karna.
4. Defensive cybersecurity explanations aur lab-report helpers.
5. User preferences aur conversation memory.
6. Futuristic red-and-gold desktop HUD aur animations.

## Project layout

```text
astra/                 Python package
tests/                 regression tests
docs/CUSTOMIZATION.md  customization examples
docs/screenshots/      interface previews
docs/demo/             scripted MP4 demo aur notes
tools/render_demo.py   visual asset generator
assets/                user-supplied audio (not committed)
models/                user-supplied Piper model (not committed)
```
