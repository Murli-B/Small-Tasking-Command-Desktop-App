# ASTRA customization guide

ASTRA ko apne setup ke hisaab se badalne ke liye zyada code likhne ki zaroorat nahi hai. Zyada tar cheezein environment variables aur CLI flags se badal sakti hain. **Har change ke baad ASTRA ko restart karein**; running process settings ko hot-reload nahi karta.

## 1. Wake word aur stop command badlein

Phrases ko comma se alag karein. Matching case aur punctuation ko ignore karta hai.

```bash
export ASTRA_WAKE_WORDS="hello astra,activate"
export ASTRA_STOP_WORDS="stop,quit astra,exit"
python -m astra
```

Stop phrases pehle check hote hain, isliye ek transcript mein wake aur stop dono phrase hone par safe shutdown path chalta hai.

> Nayi phrase add karne se sirf recognition change hota hai. Naya action—jaise application kholna—ke liye `astra/commands.py`, `astra/assistant.py`, aur tests mein bhi change chahiye. Sensitive system actions ke liye explicit confirmation design karein.

## 2. Greeting aur stop message badlein

```bash
export ASTRA_GREETING="ASTRA active hai. Main sun raha hoon."
export ASTRA_STOP_MESSAGE="ASTRA band ho rahi hai."
python -m astra
```

Ye text Piper ko diya jata hai. Hindi voice ke liye model aur text language compatible honi chahiye.

## 3. Microphone aur recording length badlein

Pehle available PortAudio devices dekhein (real voice dependencies install hone ke baad):

```bash
python - <<'PY'
import sounddevice as sd
print(sd.query_devices())
PY
```

Phir device index/name aur clip length set karein:

```bash
export ASTRA_AUDIO_DEVICE="1"
export ASTRA_RECORD_SECONDS="2"
python -m astra
```

Ya ek dafa ke liye:

```bash
python -m astra --device 1 --record-seconds 2
```

Khali `ASTRA_AUDIO_DEVICE` system default device use karta hai. Recording kam ya zyada lambi karne se wake-word accuracy aur latency donon affect ho sakte hain.

## 4. Whisper model aur compute device badlein

```bash
# CPU par thoda bada model
python -m astra --whisper-model base

# Environment se bhi set kar sakte hain
export ASTRA_WHISPER_MODEL="small"
export ASTRA_WHISPER_DEVICE="cpu"
export ASTRA_WHISPER_COMPUTE_TYPE="int8"
python -m astra
```

GPU use karna ho to compatible CUDA/PyTorch/ctranslate2 setup bhi chahiye; sirf `ASTRA_WHISPER_DEVICE=cuda` set karna kaafi nahi hai. Model download pehli real run par hota hai.

Command recognition language badalne ke liye `ASTRA_WHISPER_LANGUAGE` set karein aur uske hisaab se wake/stop phrases bhi update karein. Advanced audio settings `ASTRA_INPUT_SAMPLE_RATE` (default `48000`) aur `ASTRA_WHISPER_SAMPLE_RATE` (default `16000`) hain; rates badalne se FFmpeg conversion path bhi affected hota hai.

## 5. Piper Hindi voice badlein

Apni ONNX model file `models/` mein rakhein. Model aur uske matching JSON config ko saath use karein:

```bash
export ASTRA_PIPER_MODEL="$PWD/models/hi_IN-pratham-medium.onnx"
export ASTRA_PIPER_CONFIG="$PWD/models/hi_IN-pratham-medium.onnx.json"
python -m astra --check
python -m astra
```

Agar config optional hai to `ASTRA_PIPER_CONFIG` khali chhod sakte hain. Do different voices ke model/config files ko mix na karein.

## 6. Background music badlein ya band karein

```bash
# Apni file use karein
export ASTRA_MUSIC_FILE="$PWD/assets/my-track.mp3"
python -m astra

# Ek dafa ke liye specific file
python -m astra --music "$PWD/assets/my-track.mp3"

# Music ke bina
python -m astra --no-music
```

`ASTRA_MUSIC_FILE` ko khali chhodne par bhi music disable hota hai. Music file Git mein commit na karein jab tak uski license aur size allowed na ho.

## 7. Console HUD aur demo colors badlein

- Real console status lines: `astra/hud.py`
- Demo preview ke red/gold colors: `tools/render_demo.py` mein `RED`, `GOLD`, `GREEN`, aur `BACKGROUND` constants

Demo assets dobara banane ke liye:

```bash
python -m pip install -e '.[dev]'
python tools/render_demo.py
```

Ye generator simulated UI assets banata hai; real desktop HUD abhi implement nahi hai.

## 8. Naya command action add karna

Current prototype sirf wake, stop, aur ignore commands samajhta hai. Naya action add karne ke liye:

1. `astra/commands.py` mein command type/classification dekhein.
2. `astra/assistant.py` mein us action ka handler aur cleanup logic add karein.
3. `tests/` mein normal, error, aur shutdown cases add karein.
4. `README.md` aur is guide mein supported commands update karein.

Application/file/system control ko sirf tab add karein jab uske liye confirmation, permissions, aur safe defaults clearly define hon.

## 9. Change ke baad checks

```bash
python -m unittest discover -s tests -v
python -m astra --check
python -m astra --demo
```

`--check` real dependencies, model files, aur audio tools verify karta hai. `--demo` hardware ke bina command flow test karta hai.

## Common problems

| Problem | Pehle ye check karein |
| --- | --- |
| ASTRA setup incomplete dikhta hai | `python -m astra --check` ka output; missing model/music paths aur executables |
| Microphone kaam nahi kar raha | `ASTRA_AUDIO_DEVICE`, PortAudio device, aur recording permissions |
| Hindi awaaz nahi aa rahi | Piper model, matching config, `aplay`, aur output device |
| Music start nahi ho rahi | `ASTRA_MUSIC_FILE`, file path, `ffplay`, aur `--no-music` na ho |
| ESC kaam nahi kar raha | Desktop session mein `pynput`; backup ke liye `stop` ya Ctrl+C use karein |
| recognition slow hai | Chhota model, CPU device, ya kam `ASTRA_RECORD_SECONDS` try karein |
