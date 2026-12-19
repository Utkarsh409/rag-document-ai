# 🤖 RAG Document Intelligence System

A full-stack AI application that lets you upload PDF documents and ask questions about them using **Retrieval Augmented Generation (RAG)**.

Built as a **B.Tech Final Year Project** — CSE with AI & ML specialization.

---

## 🎥 Demo

Upload any PDF → Ask questions in natural language → Get AI answers with source citations!

---

## ✨ Features

- 📄 **PDF Upload** — Drag & drop or click to upload
- 🔍 **Smart Search** — Semantic search using Gemini embeddings
- 🤖 **AI Q&A** — Intelligent answers using Groq LLM
- 📎 **Source Citations** — See exactly which part of the document was used
- 🗑️ **Document Management** — View and delete uploaded documents
- ⚡ **Fast** — Groq inference is extremely fast

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI (Python) |
| Embeddings | Google Gemini API |
| LLM | Groq (openai/gpt-oss-20b) |
| Vector DB | ChromaDB |
| PDF Processing | pdfplumber + PyPDF2 |
| Frontend | HTML + CSS + JavaScript |

---

## 🚀 Quick Start

### 1. Clone the repo
```bash
git clone https://github.com/yourusername/rag-document-ai.git
cd rag-document-ai
```

### 2. Install dependencies
```bash
pip install -r backend/requirements.txt
pip install groq
```

### 3. Set up API keys
```bash
# Copy the example env file
cp .env.example .env

# Edit .env and add your keys:
# GEMINI_API_KEY — get free at https://aistudio.google.com/apikey
# GROQ_API_KEY   — get free at https://console.groq.com
```

### 4. Start the backend
```bash
python backend/main.py
```

### 5. Open the frontend
Open `frontend/index.html` in your browser

---

## 📁 Project Structure

```
rag-document-ai/
│
├── backend/
│   ├── main.py                 # FastAPI server
│   ├── rag_engine.py           # RAG logic with Groq
│   ├── document_processor.py   # PDF extraction & chunking
│   ├── vector_store.py         # ChromaDB + Gemini embeddings
│   └── requirements.txt        # Python dependencies
│
├── frontend/
│   ├── index.html              # Main UI
│   ├── style.css               # Styling
│   └── app.js                  # Frontend logic
│
├── uploads/                    # Uploaded PDFs (gitignored)
├── data/                       # Vector database (gitignored)
├── .env.example                # Environment variables template
└── README.md
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/stats` | System statistics |
| GET | `/api/documents` | List uploaded documents |
| POST | `/api/upload` | Upload a PDF |
| POST | `/api/ask` | Ask a question |
| DELETE | `/api/documents/{name}` | Delete a document |

Full interactive API docs: `http://127.0.0.1:8000/docs`

---

## 🔑 Getting API Keys

**Gemini API Key (Free):**
1. Go to https://aistudio.google.com/apikey
2. Sign in with Google
3. Click Create API Key

**Groq API Key (Free):**
1. Go to https://console.groq.com
2. Sign up
3. Go to API Keys → Create

---

## 👨‍💻 Author

**Utkarsh**
B.Tech CSE (AI & ML) — Final Year Project

---

## 📄 License

MIT License — feel free to use and modify!
