# ASTRA demo video

`astra-demo.mp4` is a short, scripted interface demonstration of the documented flow:

1. ASTRA is ready to listen.
2. The transcript `activate astra` is recognized.
3. The Hindi greeting step is shown.
4. The background music loop is shown as active.
5. The transcript `stop` is recognized.
6. ASTRA stops and cleans up.

This is a **simulated UI demo**, not a recording of a physical microphone, Whisper inference, Piper synthesis, or speaker output. The Python regression tests and `python -m astra --demo` exercise the actual command-loop logic without hardware.

The video and screenshot can be regenerated after installing the development extras:

```bash
python -m pip install -e '.[dev]'
python tools/render_demo.py
```

The generator uses Pillow for frames and imageio-ffmpeg for MP4 encoding. No model or audio files are needed.
