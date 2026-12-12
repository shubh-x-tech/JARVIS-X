# JARVIS X — Offline Neural Voice

JARVIS X uses Kokoro-82M through ONNX Runtime for natural offline speech synthesis.

## Voice routing

- English: British male voice `bm_george` (`en-gb`).
- Hindi: male Hindi voice `hm_omega` (`hi`).
- Devanagari text is routed to Hindi automatically. Common Roman-script Hinglish words are also detected; other Roman-script Hinglish may be interpreted as English.
- If the neural engine cannot initialize, JARVIS X falls back to Windows SAPI through `pyttsx3`.

## Install

From the project root in PowerShell:

```powershell
python -m pip install -r requirements.txt
python main.py
```

The first spoken response downloads the ONNX model and voice pack from the Kokoro ONNX release into:

```text
%LOCALAPPDATA%\JARVIS X\models\voice
```

The download is approximately a few hundred megabytes and requires internet access once. After both files are present, speech synthesis runs locally without cloud APIs or an internet connection.

To use another writable model directory, set `JARVISX_VOICE_DIR` before launching JARVIS X.

## Hardware note

The ONNX CPU runtime is selected by default. First model load and synthesis can take longer on entry-level CPUs. Keep other memory-heavy applications closed if the system has 8 GB RAM.

## Licensing

The `kokoro-onnx` Python package is MIT-licensed and the Kokoro model is Apache-2.0. See the upstream project and model voice documentation for the complete notices and voice details:

- https://github.com/thewh1teagle/kokoro-onnx
- https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md
