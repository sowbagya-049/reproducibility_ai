# ReproducibilityAI

An intelligent research experiment planning and validation agent.

## Current progress

**Stage 1 complete:** project scaffold and basic Streamlit dashboard.

The PDF uploader is intentionally disabled until Stage 2. Gemini integration,
methodology analysis, human approval, code generation, and SQLite persistence
will be implemented in their planned stages.

## Requirements

- Python 3.10 or newer
- pip

## Windows PowerShell setup

Open PowerShell in the directory containing `app.py`:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks virtual-environment activation, run this once in the
current PowerShell session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Project structure

```text
reproducibility_ai/
├── app.py
├── agent/
├── tools/
├── human_review/
├── database/
├── generated_experiments/
├── uploads/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Stage plan

1. Project setup and Streamlit interface
2. PDF upload and text extraction with PyMuPDF
3. Gemini API integration and structured research extraction
4. Methodology analysis and missing-information detection
5. Agent decision-making and tool selection
6. Human-in-the-Loop review, editing, approval, and rejection
7. Experiment plan and Python starter-code generation
8. SQLite persistence and project history
9. End-to-end testing with sample research papers

## Security

Create a local `.env` file from `.env.example` when API integration is added.
Do not commit API keys or other credentials.

# ReproducibilityAI — Stage 2 update

## What's included
- Functional PDF uploader in Streamlit.
- PDF signature, size, readability, page-count, and password checks.
- Page-by-page selectable text extraction using PyMuPDF.
- Basic classification for text-based, mixed, low-text, likely scanned, and no-extractable-text PDFs.
- Saves successfully processed PDFs in `uploads/` with a unique safe filename.
- Displays metadata, extraction statistics, page details, and extracted text.
- Allows extracted text to be downloaded as a `.txt` file.

## Important limitation
This stage does **not** run OCR. A scanned PDF is identified when it contains image pages but no selectable text. OCR support can be considered as a later feature.

## Apply this update
Copy the files from this update into your existing `reproducibility_ai` project, keeping the folder structure:
- Replace `app.py`.
- Replace `requirements.txt`.
- Add `tools/pdf_processor.py`.

Do not delete your existing `.env`, `.gitignore`, `README.md`, or package folders.

## Windows PowerShell commands
Run these commands from the `reproducibility_ai` project folder, with your virtual environment activated:

```powershell
pip install -r requirements.txt
python -m py_compile app.py tools\pdf_processor.py
streamlit run app.py
```

## Suggested tests
1. Upload a normal text-based research paper PDF.
2. Upload a scanned/image-only PDF.
3. Upload an empty or damaged `.pdf` file.
4. Try a password-protected PDF, if available.
5. Check that the extracted text can be downloaded.

A successful normal PDF test should show its page count, extracted character count, page details, and text.

# ReproducibilityAI — Stage 3 update

## What's included
- Gemini API integration using Google's current `google-genai` Python SDK.
- Structured JSON extraction for research objective, problem, dataset, preprocessing,
  model, algorithms, hyperparameters, training, evaluation, results, and limitations.
- Every extracted section includes a status (`available`, `missing`, or `ambiguous`)
  and evidence snippets.
- Explicit instruction not to infer or invent missing research details.
- UI button to run Gemini analysis after PDF text extraction.
- JSON download of the extracted research details.

## Apply this update
Copy these files into the existing `reproducibility_ai` folder:
- Replace `app.py`.
- Replace `requirements.txt`.
- Add `tools/gemini_extractor.py`.
- Keep your existing `tools/pdf_processor.py`.

Copy `.env.example` into your project root and rename the copy to `.env`.
Add your Gemini API key to `.env`. Do not paste the key into chat or commit `.env` to Git.

## Install
With your virtual environment activated, run:

```powershell
pip install -r requirements.txt
```

## Verify imports and syntax

```powershell
python -m py_compile app.py tools\pdf_processor.py tools\gemini_extractor.py
python -c "from google import genai; print('Google Gen AI SDK import successful')"
```

## Run

```powershell
streamlit run app.py
```

Upload a text-based research paper, click **Validate and extract PDF text**, then
click **Extract research details with Gemini**.

## API key
Create or manage a Gemini API key in Google AI Studio:
https://aistudio.google.com/app/apikey

## Limitations in Stage 3
- OCR is not included. Scanned PDFs cannot be sent for text extraction until OCR is added.
- The current implementation sends up to 120,000 extracted characters in one request.
  Longer papers are rejected with a clear message; text is not silently truncated.
- Extraction is AI-assisted and must be checked against the paper. Evidence snippets
  help review the output but are not a guarantee of perfect extraction.
- No methodology consistency analysis, agent decisions, or human approval workflow
  is implemented yet; those belong to later stages.
