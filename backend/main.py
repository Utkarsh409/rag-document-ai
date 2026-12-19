"""
main.py
FastAPI backend server for the RAG Document Intelligence System.
"""

import os
import sys
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from document_processor import DocumentProcessor
from vector_store import VectorStore
from rag_engine import RAGEngine

# Load .env from parent folder
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

GEMINI_API_KEY  = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY    = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL      = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
CHUNK_SIZE      = int(os.getenv("CHUNK_SIZE", 1000))
CHUNK_OVERLAP   = int(os.getenv("CHUNK_OVERLAP", 200))
MAX_DOCS        = int(os.getenv("MAX_RETRIEVED_DOCS", 5))

BASE_DIR    = Path(__file__).parent.parent
UPLOAD_DIR  = BASE_DIR / "uploads"
DATA_DIR    = BASE_DIR / "data"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Validate API key
if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key_here":
    print("\nERROR: GEMINI_API_KEY not set in .env file!\n")
    sys.exit(1)

if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_key_here":
    print("\nERROR: GROQ_API_KEY not set in .env file!\n")
    sys.exit(1)

print("\n" + "="*50)
print("  RAG Document Intelligence System")
print("="*50)

doc_processor = DocumentProcessor(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
vector_store  = VectorStore(data_dir=str(DATA_DIR))
rag_engine    = RAGEngine(groq_api_key=GROQ_API_KEY, vector_store=vector_store, model_name=GROQ_MODEL)

print("="*50)
print("  All systems ready!")
print("="*50 + "\n")

app = FastAPI(title="RAG Document Intelligence API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class QuestionRequest(BaseModel):
    question: str
    doc_filter: Optional[str] = None

class ChatResponse(BaseModel):
    answer: str
    sources: list
    context_used: int

@app.get("/")
async def root():
    return {"status": "running", "message": "RAG Document Intelligence API is live!"}

@app.get("/api/stats")
async def get_stats():
    stats = vector_store.get_stats()
    return {
        "total_documents": stats["total_documents"],
        "total_chunks":    stats["total_chunks"],
        "documents":       stats["documents"],
        "embedding_model": stats["embedding_model"],
        "llm_model":       GROQ_MODEL
    }

@app.get("/api/documents")
async def list_documents():
    docs = vector_store.list_documents()
    return {"documents": docs, "count": len(docs)}

@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    if vector_store.document_exists(file.filename):
        return {
            "status": "already_exists",
            "message": f"'{file.filename}' is already uploaded",
            "filename": file.filename
        }

    file_path = UPLOAD_DIR / file.filename
    try:
        content = await file.read()
        file_path.write_bytes(content)
        print(f"  File saved to disk: {file_path}", flush=True)

        chunks = doc_processor.process_pdf(str(file_path))
        print(f"  process_pdf done, got {len(chunks)} chunks. Now adding to vector store...", flush=True)
        added  = vector_store.add_chunks(chunks, file.filename)
        print(f"  add_chunks done! added={added}", flush=True)

        return {
            "status":         "success",
            "message":        f"Successfully processed '{file.filename}'",
            "filename":       file.filename,
            "chunks_created": added,
        }
    except Exception as e:
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/ask", response_model=ChatResponse)
async def ask_question(request: QuestionRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    if vector_store.get_stats()["total_documents"] == 0:
        raise HTTPException(status_code=400, detail="No documents uploaded yet. Please upload a PDF first.")

    try:
        result = rag_engine.answer_question(
            question=request.question,
            n_context_docs=MAX_DOCS,
            doc_filter=request.doc_filter
        )
        return ChatResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/documents/{doc_name}")
async def delete_document(doc_name: str):
    deleted = vector_store.delete_document(doc_name)
    if deleted == 0:
        raise HTTPException(status_code=404, detail=f"'{doc_name}' not found")
    file_path = UPLOAD_DIR / doc_name
    if file_path.exists():
        file_path.unlink()
    return {"status": "success", "message": f"Deleted '{doc_name}'", "chunks_deleted": deleted}

if __name__ == "__main__":
    import uvicorn
    host = os.getenv("APP_HOST", "127.0.0.1")
    port = int(os.getenv("APP_PORT", 8000))
    print(f"Server → http://{host}:{port}")
    print(f"API docs → http://{host}:{port}/docs\n")
    uvicorn.run(app, host=host, port=port)
