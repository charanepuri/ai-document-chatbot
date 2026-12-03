# AI Document Chatbot

An AI-powered Django web application (styled with a **Tom & Jerry Cartoon Theme**) that lets you upload documents, extract their text locally, and ask strictly document-grounded questions using the **Google Gemini API**.

- **Live Demo:** [https://ai-document-chatbot-c4he.onrender.com/](https://ai-document-chatbot-c4he.onrender.com/)
- **Project Documentation:** [PDF](AI_Document_Chatbot_Documentation.pdf) | [Word (.docx)](AI_Document_Chatbot_Documentation.docx)

---

## Features

- **Multi-Format Document Upload (up to 10 MB):**
  Supports 18 file formats: `.pdf`, `.docx`, `.txt`, `.md`, `.csv`, `.json`, `.py`, `.js`, `.jsx`, `.ts`, `.tsx`, `.html`, `.css`, `.xml`, `.yaml`, `.yml`, `.sql`, and `.log`.
- **Local Text Extraction:**
  - **PDF:** Extracted page-by-page with **PyMuPDF** (`pymupdf`).
  - **DOCX:** Extracts both paragraphs and table cells via **python-docx**.
  - **JSON & CSV:** Pretty-printed JSON and pipe-delimited CSV rows.
  - **Plain Text & Code:** Automatic fallback across `utf-8`, `utf-8-sig`, `cp1252`, and `latin-1`.
- **Interactive Document Workspace:**
  - **Document Library Switcher:** Switch seamlessly between all processed documents with per-document question counts.
  - **Readability Stats & Text Preview:** View word count, line count, estimated reading time, and toggle a live preview of the extracted document text.
  - **Quick AI Prompt Chips:** One-click prompts (*Summarize Document*, *Key Takeaways*, *Explain Simply*, *Important Facts*) plus `Ctrl + Enter` / `Cmd + Enter` keyboard submission.
- **Persistent Multi-Turn Chat & Controls:**
  - Saves Q&A history per document in SQLite (`ChatMessage`).
  - Copy individual AI responses, export conversations as `.md` files, clear chat history, or remove uploaded documents (cleaning up both database records and files in `media/documents/`).
- **Document-Grounded AI Responses:**
  Uses `google-genai` to answer questions strictly from the uploaded document's content without inventing unsupported facts.
- **Dedicated About Page:**
  Overview, mission, key features, technical details, and developer profile at `/about/`.

---

## Tech Stack

- **Backend:** Django 6.1, Python
- **AI SDK:** `google-genai` (`gemini-3.5-flash-lite` default)
- **Document Parsing:** `pymupdf`, `python-docx`, Python `csv` & `json`
- **Database:** SQLite (`db.sqlite3`)
- **Frontend:** Django Templates, HTML5, CSS3 (Tom & Jerry Cartoon Theme), Vanilla JavaScript
- **Configuration:** `python-dotenv`
- **Deployment & Static Files:** `Gunicorn`, `WhiteNoise`

---

## Project Structure

```text
ai-document-chatbot/
├── chatbot/
│   ├── migrations/
│   ├── services/
│   │   ├── document_processor.py   # PDF, DOCX, CSV, JSON, and text extractors
│   │   └── gemini_service.py       # Gemini API integration and error handling
│   ├── admin.py                    # Django admin registrations
│   ├── forms.py                    # Upload validation & query form
│   ├── models.py                   # Document & ChatMessage models
│   ├── tests.py                    # Unit & view test suite
│   ├── urls.py                     # App URL routes
│   └── views.py                    # Upload, Q&A, switcher, export, delete, about
├── config/
│   ├── settings.py                 # Django & Gemini configuration
│   └── urls.py                     # Root URL configuration
├── static/
│   ├── css/style.css               # Tom & Jerry cartoon theme styles
│   ├── docs/AI_Document_Chatbot_Documentation.pdf
│   ├── images/AI Document Chatbot.png
│   └── js/app.js                   # Preview toggle, prompt chips, copy, shortcuts
├── templates/
│   ├── base.html                   # Shared navbar, favicon, footer
│   └── chatbot/
│       ├── home.html               # Upload & interactive document workspace
│       └── about.html              # Project & developer information
├── AI_Document_Chatbot_Documentation.docx
├── AI_Document_Chatbot_Documentation.pdf
├── manage.py
└── requirements.txt
```

---

## Local Setup

### 1. Clone the repository
```bash
git clone https://github.com/charanepuri/ai-document-chatbot.git
cd ai-document-chatbot
```

### 2. Create and activate a virtual environment
**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
Create a `.env` file in the project root:
```env
SECRET_KEY=your-django-secret-key
DEBUG=True
GEMINI_API_KEY=your-google-gemini-api-key
GEMINI_MODEL=gemini-3.5-flash-lite
```

### 5. Run database migrations
```bash
python manage.py migrate
```

### 6. Start the development server
```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

---

## Available Routes

| Route | View | Description |
| :--- | :--- | :--- |
| `/` | `home` | Document workspace (`?doc=<id>` to select a document, `?new=1` to upload a new one) |
| `/upload/` | `upload_document` | `POST` endpoint to validate, store, and extract uploaded documents |
| `/ask/` | `ask_question` | `POST` endpoint to query Gemini against the selected document |
| `/delete/<id>/` | `delete_document` | `POST` endpoint to remove a document, its file, and its chat history |
| `/clear-chat/<id>/` | `clear_chat` | `POST` endpoint to clear chat history for a document |
| `/export-chat/<id>/` | `export_chat` | Downloads the document's Q&A session as a Markdown (`.md`) file |
| `/about/` | `about` | Project overview, features, specifications, and developer profile |
| `/admin/` | Django Admin | Manage `Document` and `ChatMessage` records |

---

## Running Tests

```bash
python manage.py test -v 2
```

---

## Deploying Live (e.g., Render)

- **Build Command:**
  ```bash
  pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate
  ```
- **Start Command:**
  ```bash
  gunicorn config.wsgi:application
  ```
- **Environment Variables:**
  - `SECRET_KEY` — long random Django secret key
  - `DEBUG` — `False`
  - `GEMINI_API_KEY` — your Google Gemini API key
  - `GEMINI_MODEL` — `gemini-3.5-flash-lite`
  - `ALLOWED_HOSTS` — comma-separated domains (defaults to `127.0.0.1,localhost,.onrender.com`)
  - `CSRF_TRUSTED_ORIGINS` — comma-separated HTTPS origins (defaults to `https://*.onrender.com`)

---

## Developer

**Epuri Charan Teja** — *Aspiring Full Stack Developer*

- **GitHub:** [https://github.com/charanepuri](https://github.com/charanepuri)
- **LinkedIn:** [https://www.linkedin.com/in/charan-teja-972aa9231](https://www.linkedin.com/in/charan-teja-972aa9231)
- **Django Portfolio:** [https://portfolio-site-django.onrender.com/](https://portfolio-site-django.onrender.com/)
- **React Portfolio:** [https://charan-react-portfolio.vercel.app](https://charan-react-portfolio.vercel.app)
- **Flask Portfolio:** [https://flask-developer-dashboard-portfolio.onrender.com/](https://flask-developer-dashboard-portfolio.onrender.com/)
