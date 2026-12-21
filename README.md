# ReproducibilityAI

### An Intelligent Research Experiment Planning and Validation Agent

ReproducibilityAI is an AI-powered research assistant that helps researchers understand, analyse, and prepare machine learning experiment reproduction plans from research papers.

The system extracts important research information from PDF papers, analyses the methodology, identifies missing or ambiguous details, and uses an intelligent decision-making workflow to determine the next steps. With a Human-in-the-Loop review mechanism, researchers can verify and correct extracted information before generating a structured reproduction plan and Python starter-code project.

The goal is to make the research reproduction process more structured, transparent, and efficient.

---

## Features

- **PDF Processing:** Upload research papers, validate PDF files, and extract selectable text using PyMuPDF.
- **AI-Powered Information Extraction:** Use Google Gemini to extract structured research details from academic papers.
- **Methodology Analysis:** Identify available, missing, and ambiguous information and potential contradictions.
- **Agent-Based Decision Making:** Determine the next action based on the extracted research information and methodology analysis.
- **Human-in-the-Loop Review:** Allow researchers to accept, edit, reject, or request clarification on extracted information.
- **Reproduction Plan Generation:** Generate a structured experiment reproduction plan using reviewed research details.
- **Python Starter-Code Generation:** Generate a downloadable project containing modular Python files for dataset handling, preprocessing, model development, training, and evaluation.
- **SQLite Persistence:** Store project information and stage-wise results for future access.
- **Project History:** View, load, and delete previously processed research projects.
- **Automated Testing:** Test the major modules and end-to-end workflow using Pytest.

---

## System Workflow

```text
             Research Paper (PDF)
                      |
                      v
              PDF Processing
                      |
                      v
             Text Extraction
                      |
                      v
          Gemini AI Information Extraction
                      |
                      v
             Methodology Analysis
                      |
                      v
              Agent Decision
                      |
                      v
            Human-in-the-Loop Review
                      |
                      v
            Reproduction Plan
                      |
                      v
               Plan Approval
                      |
                      v
          Python Starter-Code Generation
                      |
                      v
             SQLite Persistence
                      |
                      v
              Project History
```

---

## Development Stages

| Stage | Description | Status |
|---|---|---|
| 1 | Project Setup and Streamlit Interface | Completed |
| 2 | PDF Upload and Text Extraction | Completed |
| 3 | Gemini API Integration and Research Information Extraction | Completed |
| 4 | Methodology Analysis and Missing Information Detection | Completed |
| 5 | Agent Decision-Making | Completed |
| 6 | Human-in-the-Loop Review and Approval | Completed |
| 7 | Reproduction Plan and Python Starter-Code Generation | Completed |
| 8 | SQLite Database and Project History | Completed |
| 9 | Automated Testing | Completed |
| 10 | Real-World Validation and Final Documentation | In Progress |

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Streamlit | Interactive web interface |
| PyMuPDF | PDF processing and text extraction |
| Google Gemini API | Research information extraction |
| Google Gen AI SDK | Gemini API integration |
| SQLite | Database and project persistence |
| JSON | Structured information storage |
| Pytest | Automated testing |

---

## Project Structure

```text
reproducibility_ai/
│
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
│
├── agent/
│   ├── __init__.py
│   └── decision_agent.py
│
├── tools/
│   ├── __init__.py
│   ├── pdf_processor.py
│   ├── gemini_extractor.py
│   ├── methodology_analyzer.py
│   └── reproduction_generator.py
│
├── human_review/
│   ├── __init__.py
│   └── review_manager.py
│
├── database/
│   ├── __init__.py
│   └── db_manager.py
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_pdf_processor.py
│   ├── test_gemini_extractor.py
│   ├── test_methodology_analyzer.py
│   ├── test_decision_agent.py
│   ├── test_human_review.py
│   ├── test_reproduction_generator.py
│   ├── test_database.py
│   └── test_end_to_end.py
│
├── uploads/
│
└── generated_experiments/
```

---

## Installation and Setup

### Prerequisites

- Python 3.10 or newer
- pip package manager
- Google Gemini API key
- Internet connection for Gemini API requests

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/reproducibility_ai.git
cd reproducibility_ai
```

Replace `YOUR_USERNAME` with your GitHub username.

### 2. Create a virtual environment

**Windows PowerShell:**

```powershell
py -3 -m venv .venv
```

### 3. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Configure the Gemini API

Create a `.env` file in the project root using `.env.example` as a reference.

Add your Gemini API key and the model configuration expected by the application.

**Important:** Never upload your `.env` file or expose your API key in the repository.

### 6. Run the application

```powershell
streamlit run app.py
```

Open the local URL displayed in the terminal:

```text
http://localhost:8501
```

---

## Running Tests

The project includes automated tests for the main application modules.

Run the following command from the project root:

```powershell
python -m pytest tests -v
```

### Test Summary

<escape>```text
Total Tests: 20
Passed:      20
Failed:       0
Result:      All tests passed
```</escape>

The automated test suite covers:

- PDF processing
- Gemini information extraction
- Methodology analysis
- Agent decision-making
- Human review and approval
- Reproduction plan generation
- SQLite database operations
- End-to-end workflow

---

## Important Limitations

- OCR is not currently supported. Scanned PDFs without selectable text cannot be processed through the standard extraction workflow.
- Gemini extraction requires a valid API key and internet connectivity.
- The current extraction implementation supports up to 120,000 characters per request.
- Extracted research information must be verified against the original paper.
- Contradiction detection currently uses basic rule-based checks.
- The agent uses rule-based decision logic to select the next action.
- Generated Python files are starter templates and may contain TODOs or incomplete implementations.
- Generating a reproduction plan or starter project does not guarantee successful reproduction of the original experiment.
- Real-world validation and execution of generated experiments remain necessary.

---

## Future Enhancements

- OCR integration for scanned research papers.
- Improved extraction of equations, tables, figures, and references.
- Advanced methodology validation and contradiction detection.
- Dataset availability and accessibility verification.
- Automated experiment execution.
- Integration with experiment tracking platforms.
- Comparison between reproduced and paper-reported results.
- Reproducibility scoring and detailed validation reports.

---

## Security

- Store API keys in a local `.env` file.
- Keep `.env` excluded from Git using `.gitignore`.
- Do not commit credentials, private datasets, or sensitive documents.
- Use `.env.example` to document the required environment variables without including actual secrets.

---

## Project Goal

ReproducibilityAI aims to simplify the process of translating machine learning research papers into structured and reviewable experiment reproduction plans.

By combining AI-powered extraction, methodology analysis, agent-based decision-making, human feedback, and code generation, the project provides a guided approach towards more transparent and reproducible machine learning research.

**ReproducibilityAI — From Research Paper to Reproduction Plan.**