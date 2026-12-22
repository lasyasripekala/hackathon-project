# SMART CAMPUS AI — Intelligent College Information Chatbot

*Hackathon Project (`hackathon-project`)*

An intelligent, student-friendly college information chatbot built with **Python**, **Flask**, **HTML**, **CSS**, **JavaScript**, **JSON**, and **Sentence Transformers** (with a built-in offline fallback).

> **Note:** The current answers inside `faq.json` are clearly labelled **`[SAMPLE DATA]`**. Replace them with your college's verified information before an official launch.

---

## Features

- Student-friendly, responsive **blue-and-white** chatbot interface.
- **AI Semantic Matching** using Sentence Transformers (`all-MiniLM-L6-v2`) when available locally.
- **Offline Fallback Mode** (keyword + spelling similarity) so the demo works without internet or extra AI installs.
- Structured **JSON FAQ database** (`faq.json`) with categories, keywords, and a `language` field.
- Safe **fallback message** when confidence is too low (prevents guessing wrong answers).
- One-click **suggested questions** for smooth hackathon demos.
- **Student feedback collection** (👍 Yes / 👎 No + optional comment saved locally to `feedback.json`).
- **English supported now**, with **Telugu support planned** for the next version.

---

## Project Structure

```text
hackathon-project/
├── app.py              # Flask backend server & API routes
├── retrieval.py        # AI semantic matcher + offline fallback engine
├── faq.json            # Sample college FAQ database
├── requirements.txt    # Python library dependencies
├── README.md           # Project guide & setup instructions
├── .gitignore          # Files ignored by GitHub (.venv, feedback.json, etc.)
├── templates/
│   └── index.html      # Main chatbot webpage
└── static/
    ├── style.css       # Modern blue-and-white styling
    └── script.js       # Frontend chat & feedback interactivity
```

---

## How to Run Locally (Windows VS Code Terminal)

1. Open the project folder:
   ```powershell
   cd "C:\Users\Lasya sri\Documents\GitHub\hackathon-project"
   ```

2. Create and activate a virtual environment (recommended):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install required Python libraries:
   ```powershell
   pip install -r requirements.txt
   ```

4. *(Optional — enable AI Semantic Mode)*
   To switch from Offline Fallback Mode to full AI embeddings (downloads PyTorch + the model once; works offline after that):
   ```powershell
   pip install sentence-transformers
   $env:ALLOW_MODEL_DOWNLOAD="true"
   python retrieval.py
   ```
   After the model downloads once to your computer, normal runs work completely offline in **AI Semantic Mode**.

5. Start the chatbot server:
   ```powershell
   python app.py
   ```

6. Open your browser and visit:
   `http://127.0.0.1:5000`

---

## API Endpoints

| Route | Method | Purpose |
| --- | --- | --- |
| `/` | `GET` | Serves the chatbot webpage |
| `/api/chat` | `POST` | Accepts `{"message": "..."}` and returns the best answer + match score |
| `/api/feedback` | `POST` | Saves helpful/not-helpful feedback to `feedback.json` |
| `/api/status` | `GET` | Shows active mode (`ai` or `fallback`), FAQ count, and languages |

---

## Roadmap

- Replace `[SAMPLE DATA]` in `faq.json` with verified college information.
- Add **Telugu (`"te"`)** FAQs and multilingual semantic model support.
- Add an admin page to review saved feedback and add new FAQs easily.
