import os
import re
import uuid
import subprocess
from datetime import datetime
from pathlib import Path

import numpy as np
import soundfile as sf
from flask import Flask, request, jsonify, send_from_directory, make_response

APP = Flask(__name__)

BASE = Path(__file__).parent.resolve()
DATA_DIR = BASE / "piper_data"
OUT_DIR = BASE / "outputs"
OUT_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

VOICE = "tr_TR-dfki-medium"
MODEL_ONNX = DATA_DIR / f"{VOICE}.onnx"
MODEL_JSON = DATA_DIR / f"{VOICE}.onnx.json"

def add_cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resp

@APP.after_request
def _after(resp):
    return add_cors(resp)

@APP.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "model": VOICE,
        "voice": VOICE,
        "model_present": MODEL_ONNX.exists() and MODEL_JSON.exists()
    })

@APP.route("/tts", methods=["OPTIONS"])
def tts_options():
    return add_cors(make_response("", 204))

def safe_filename(name: str) -> str:
    name = (name or "").strip()
    name = re.sub(r"[^\w\-ğüşöçıİĞÜŞÖÇı]+", "_", name, flags=re.UNICODE)
    name = re.sub(r"_+", "_", name).strip("_")
    return name[:80] if name else ""

def build_output_filename(base_name: str, add_timestamp: bool) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    if base_name:
        return f"{base_name}_{ts}.wav" if add_timestamp else f"{base_name}.wav"
    return f"tts_{ts}.wav"

def ensure_voice_downloaded():
    if MODEL_ONNX.exists() and MODEL_JSON.exists():
        return
    # Piper voice indirme (pip install piper-tts sonrası gelir)
    subprocess.run(
        [os.sys.executable, "-m", "piper.download_voices", "--data-dir", str(DATA_DIR), VOICE],
        check=True
    )

def reduce_volume(path: Path, factor: float = 0.7):
    data, sr = sf.read(path, dtype="float32")
    data = np.clip(data * factor, -1.0, 1.0)
    sf.write(path, data, sr)

def run_piper(text: str, out_path: Path, length_scale: float, noise_scale: float, noise_w_scale: float):
    subprocess.run(
        [
            os.sys.executable, "-m", "piper",
            "-m", str(MODEL_ONNX),
            "-f", str(out_path),
            "--length_scale", str(length_scale),
            "--noise_scale", str(noise_scale),
            "--noise_w_scale", str(noise_w_scale),
            "--", text
        ],
        check=True
    )
    if (not out_path.exists()) or out_path.stat().st_size < 2000:
        raise RuntimeError("WAV üretilemedi veya dosya çok küçük.")

@APP.route("/tts", methods=["POST"])
def tts():
    d = request.get_json(force=True)
    text = (d.get("text") or "").strip()
    if not text:
        return ("Metin boş olamaz.", 400)

    ensure_voice_downloaded()

    name = safe_filename(d.get("name") or "")
    timestamp = bool(d.get("timestamp", True))
    want_download = bool(d.get("download", False))
    opts = d.get("opts") or {}

    # Presetler
    fast = bool(opts.get("fast"))
    slow = bool(opts.get("slow"))
    calm = bool(opts.get("calm"))
    lively = bool(opts.get("lively"))
    quiet = bool(opts.get("quiet"))

    length_scale = 1.0
    noise_scale = 0.67
    noise_w_scale = 0.80

    # Çakışma: slow baskın, calm baskın
    if fast:
        length_scale = 0.85
    if slow:
        length_scale = 1.25

    if lively:
        noise_scale, noise_w_scale = 0.85, 0.90
    if calm:
        noise_scale, noise_w_scale = 0.60, 0.70

    filename = build_output_filename(name, timestamp)
    out_path = OUT_DIR / filename
    if out_path.exists():
        out_path = OUT_DIR / f"{out_path.stem}_{uuid.uuid4().hex[:6]}.wav"
        filename = out_path.name

    try:
        run_piper(text, out_path, length_scale, noise_scale, noise_w_scale)
        if quiet:
            reduce_volume(out_path, factor=0.7)
    except Exception as e:
        return (f"TTS hatası: {e}", 500)

    if want_download:
        # Doğrudan dosyayı döndür
        resp = send_from_directory(OUT_DIR, filename, as_attachment=True, download_name=filename, mimetype="audio/wav")
        return add_cors(resp)

    return jsonify({
        "filename": filename,
        "url": f"/audio/{filename}"
    })

@APP.route("/audio/<path:filename>", methods=["GET"])
def audio(filename):
    resp = send_from_directory(OUT_DIR, filename, mimetype="audio/wav")
    return add_cors(resp)

if __name__ == "__main__":
    print("Local TTS server running: http://127.0.0.1:5005")
    APP.run(host="127.0.0.1", port=5005, debug=False)
