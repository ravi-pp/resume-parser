# 📄 Resume Parser

An AI-powered resume parsing system that extracts structured information from PDF and DOCX resumes using **Anthropic Claude** for testing perpose i used **groq api**. Exposes a **FastAPI** REST API and a **Streamlit** web interface.

---

## Features

- Upload PDF or DOCX resumes
- Extract: Contact Info, Professional Summary, Work Experience, Education, Skills, Certifications
- REST API with auto-generated Swagger docs
- Streamlit UI with organised result cards
- Lookup previously parsed resumes by document ID
- Structured logging via loguru

---

## Project Structure

```
resume-parser/
├── README.md
├── requirements.txt
├── .env.example
├── app/
│   ├── main.py            # FastAPI app & routes
│   ├── models.py          # Pydantic request/response models
│   ├── services/
│   │   ├── parser.py      # PDF/DOCX text extraction
│   │   └── llm_service.py # Claude API integration
|   |   |___llm_service_groq.py # for testing perpose use this service
│   └── utils/
│       └── logger.py      # Loguru setup
├── ui/
│   └── streamlit_app.py   # Streamlit frontend
└── data/
    └── uploads/           # Uploaded files saved here
```

---

## Setup

### 1. Clone / unzip the project

```bash
cd resume-parser
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and add your Anthropic API key:

```
ANTHROPIC_API_KEY=sk-ant-...
```

Get your key at: https://console.anthropic.com/

---

## Running the App

### Start the FastAPI backend

```bash
uvicorn app.main:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

### Start the Streamlit UI (new terminal)

```bash
streamlit run ui/streamlit_app.py
```

UI available at: http://localhost:8501

---

## API Reference

### `POST /api/upload`

Upload a resume file for parsing.

**Request:** `multipart/form-data` with field `file` (PDF or DOCX)

**Response:**
```json
{
  "document_id": "uuid-string",
  "message": "Resume parsed successfully.",
  "resume": { ... }
}
```

### `GET /api/resume/{document_id}`

Retrieve a previously parsed resume.

**Response:** Full `ParsedResume` object, or `404` if not found.

### `GET /api/resumes`

List all stored document IDs.

---

## Notes

- **In-memory storage:** Parsed resumes are stored in memory. Restarting the server clears them. For production, replace the `resume_store` dict with PostgreSQL or MongoDB.
- **File size limit:** 10 MB maximum.
- **Text limit:** Only the first ~12,000 characters of extracted text are sent to the LLM to stay within token limits.
- **Logs:** Written to `logs/app.log` (auto-created).

---

## Tech Stack

| Layer | Technology |
|---|---|
| API | FastAPI + Uvicorn |
| UI | Streamlit |
| LLM | Anthropic Claude (claude-opus-4) | groq
| PDF parsing | PyMuPDF |
| DOCX parsing | python-docx |
| Validation | Pydantic v2 |
| Logging | loguru |

## sample pdf resume

Sample pdf resume added path: logs/sample_resume.pdf
