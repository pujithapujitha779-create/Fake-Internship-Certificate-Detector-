# Fake Internship Certificate Detector

A lightweight, explainable web tool that checks an uploaded internship certificate (image or PDF) and tells you whether it looks **genuine, altered, AI-generated or fake**, with the evidence behind every verdict.

> Mini project for *Statistical Machine Learning for Data Science (BAD702)*, Department of Artificial Intelligence & Data Science, East Point College of Engineering and Technology (2026-27).

![System overview](docs/system-overview.png)

## Why this project

With image editors and AI image generators, a convincing fake internship certificate takes minutes to make. Recruiters and colleges usually check them by eye, which is slow, subjective and gives no evidence for a decision. This tool gives a fast first-pass screening with a confidence score and the specific red flags that led to the result.

## How it works

The certificate goes through four independent checks. Each returns a suspicion score from 0 (clean) to 1 (suspicious) plus human-readable flags. A weighted classifier then combines them.

| Signal | File | What it checks | Weight |
|---|---|---|---|
| Error Level Analysis (ELA) | `detection/ela_analysis.py` | Re-compresses the image and diffs it to reveal locally edited or pasted regions | 30% |
| Text verification | `detection/text_verification.py` | Missing certificate fields (company, role, duration), generic AI-style phrasing, garbled OCR, odd spacing | 30% |
| Copy-move detection | `detection/copy_move.py` | ORB keypoint matching to find duplicated regions such as a pasted signature or stamp | 25% |
| Metadata / EXIF analysis | `detection/metadata_analysis.py` | Editing-software or AI-tool signatures in the file metadata | 15% |

OCR (`detection/ocr_extract.py`, Tesseract) feeds the text check. For PDFs it uses embedded text first and falls back to OCR on the rendered page.

`detection/classifier.py` outputs one of four verdicts: **Likely Genuine**, **Possibly AI-Generated**, **Likely Altered / Tampered** or **Likely Fake**, plus a confidence score and the top flags.

No GPU and no labelled training dataset are needed, and the whole pipeline runs offline.

## Tech stack

Python, Flask, OpenCV, Pillow, NumPy, Tesseract OCR (pytesseract), PyPDF2, pdf2image, HTML/CSS/JavaScript, Docker.

## Project structure

```
fake-internship-certificate-detector/
├── app.py                  # Flask app and pipeline orchestration
├── requirements.txt
├── Dockerfile
├── detection/
│   ├── ocr_extract.py
│   ├── ela_analysis.py
│   ├── metadata_analysis.py
│   ├── copy_move.py
│   ├── text_verification.py
│   └── classifier.py
├── templates/index.html    # Upload UI
├── static/                 # CSS and JS
├── docs/                   # Diagrams, screenshots and review presentation
└── uploads/                # Temporary storage (files deleted after analysis)
```

## Getting started

### 1. Install Tesseract OCR (separate from the pip package)

- **Windows:** download from https://github.com/UB-Mannheim/tesseract/wiki. The app finds the default install path automatically, or set `TESSERACT_CMD` to your `tesseract.exe`.
- **Linux:** `sudo apt install tesseract-ocr`
- **macOS:** `brew install tesseract`

### 2. (Optional) Poppler, for scanned PDFs

Only needed for image-only PDFs. Image files (PNG/JPG/WEBP) work without it.

### 3. Install and run

```bash
git clone https://github.com/pujithapujitha779-create/Fake-Internship-Certificate-Detector-.git
cd Fake-Internship-Certificate-Detector-

python -m venv venv
venv\Scripts\activate          # Windows  (Linux/macOS: source venv/bin/activate)
pip install -r requirements.txt

python app.py
```

Open **http://127.0.0.1:5000**, upload a certificate and click **Analyze Certificate**.

### Run with Docker

```bash
docker build -t certificate-detector .
docker run -p 5000:5000 certificate-detector
```

## API

`POST /api/analyze` with form-data field `certificate` (PNG, JPG, JPEG, WEBP or PDF, max 12 MB).

```json
{
  "verdict": "Likely Altered / Tampered",
  "confidence": 0.62,
  "summary": "Verdict: Likely Altered / Tampered. Key indicators: ...",
  "signals": {
    "ocr": { "text": "...", "source": "image_ocr" },
    "text_verification": { "score": 0.15, "flags": ["..."] },
    "ela": { "score": 0.5, "flags": ["..."] },
    "metadata": { "score": 0.1, "flags": ["..."] },
    "copy_move": { "score": 0.4, "flags": ["..."] }
  }
}
```

## Limitations and future work

- The classifier weights are hand-tuned heuristics, not learned from data. A natural next step is training a small model (logistic regression or random forest) on these signal scores using a labelled set of genuine and fake certificates.
- ELA is most informative on JPEGs. PNGs (lossless) give a weaker signal.
- Copy-move detection catches obvious duplication, not expertly blended edits.
- There is no live company or registry verification. Results are a screening aid, not proof, so always confirm important certificates with the issuing organisation.

## Team

- **Pujitha G V** ([@pujithapujitha779-create](https://github.com/pujithapujitha779-create))
- **Prem**

## References

- H. Farid, *Photo Forensics*, MIT Press, 2016.
- N. Krawetz, *A Picture's Worth: Digital Image Analysis and Forensics*, Hacker Factor, 2007.
- [OpenCV](https://docs.opencv.org) · [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) · [Flask](https://flask.palletsprojects.com)
