"""
Fake Internship Certificate Detection Tool
-------------------------------------------
Flask backend that accepts an uploaded certificate (image or PDF) and runs
it through a multi-signal detection pipeline to flag it as:
    - Likely Genuine
    - Likely Altered / Tampered
    - Possibly AI-Generated
    - Likely Fake

Run with:  python app.py
Then open: http://127.0.0.1:5000
"""

import os
import uuid
import traceback
from flask import Flask, request, jsonify, render_template

from detection.ocr_extract import extract_text
from detection.ela_analysis import run_ela
from detection.metadata_analysis import analyze_metadata
from detection.copy_move import detect_copy_move
from detection.text_verification import verify_text
from detection.classifier import classify

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "pdf", "webp"}
MAX_CONTENT_LENGTH = 12 * 1024 * 1024  # 12 MB cap, keeps things light on low-power machines

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def analyze():
    if "certificate" not in request.files:
        return jsonify({"error": "No file part named 'certificate' in the request."}), 400

    file = request.files["certificate"]

    if file.filename == "":
        return jsonify({"error": "No file selected."}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Unsupported file type. Use PNG, JPG, JPEG, WEBP, or PDF."}), 400

    ext = file.filename.rsplit(".", 1)[1].lower()
    saved_name = f"{uuid.uuid4().hex}.{ext}"
    saved_path = os.path.join(app.config["UPLOAD_FOLDER"], saved_name)
    file.save(saved_path)

    try:
        report = run_pipeline(saved_path, ext)
        return jsonify(report), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": f"Analysis failed: {str(e)}"}), 500
    finally:
        # Clean up the uploaded file after analysis (comment out if you want to keep an audit trail)
        try:
            os.remove(saved_path)
        except OSError:
            pass


def run_pipeline(file_path, ext):
    """
    Runs every detection module and hands the combined signals to the
    classifier for a final verdict. Each module is isolated in a try/except
    so that one failing module (e.g. Tesseract not installed) degrades
    gracefully instead of crashing the whole analysis.
    """
    signals = {}

    # 1. OCR text extraction (works for image or PDF)
    try:
        signals["ocr"] = extract_text(file_path, ext)
    except Exception as e:
        signals["ocr"] = {"text": "", "error": str(e)}

    # 2. Text-content verification (only meaningful for images/pdf-with-text)
    try:
        signals["text_verification"] = verify_text(signals["ocr"].get("text", ""))
    except Exception as e:
        signals["text_verification"] = {"score": 0.5, "flags": [f"text check failed: {e}"]}

    is_image = ext in {"png", "jpg", "jpeg", "webp"}

    # 3. Error Level Analysis (image tampering / recompression artifacts)
    if is_image:
        try:
            signals["ela"] = run_ela(file_path)
        except Exception as e:
            signals["ela"] = {"score": 0.5, "flags": [f"ELA failed: {e}"]}
    else:
        signals["ela"] = {"score": None, "flags": ["ELA skipped: not an image"]}

    # 4. Metadata / EXIF analysis
    if is_image:
        try:
            signals["metadata"] = analyze_metadata(file_path)
        except Exception as e:
            signals["metadata"] = {"score": 0.5, "flags": [f"metadata check failed: {e}"]}
    else:
        signals["metadata"] = {"score": None, "flags": ["Metadata check skipped: not an image"]}

    # 5. Copy-move forgery detection (duplicated regions -> pasted seal/signature/text)
    if is_image:
        try:
            signals["copy_move"] = detect_copy_move(file_path)
        except Exception as e:
            signals["copy_move"] = {"score": 0.5, "flags": [f"copy-move check failed: {e}"]}
    else:
        signals["copy_move"] = {"score": None, "flags": ["Copy-move check skipped: not an image"]}

    # 6. Combine everything into one verdict
    verdict = classify(signals)

    return {
        "verdict": verdict["label"],
        "confidence": verdict["confidence"],
        "summary": verdict["summary"],
        "signals": signals,
    }


if __name__ == "__main__":
    app.run(debug=True, port=5000)
