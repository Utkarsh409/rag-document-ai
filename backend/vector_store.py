"""
vector_store.py
Manages ChromaDB vector database using Google Gemini embeddings.
"""

import os
import sys
import time
import chromadb
import google.generativeai as genai
from chromadb.config import Settings
from typing import List, Dict, Optional
from pathlib import Path
from dotenv import load_dotenv


class VectorStore:
    def __init__(self, data_dir: str = "../data", embedding_model: str = "all-MiniLM-L6-v2"):
        self.data_dir = data_dir
        self.embedding_model_name = "gemini-embedding-001"

        Path(data_dir).mkdir(parents=True, exist_ok=True)

        env_path = Path(__file__).parent.parent / ".env"
        load_dotenv(dotenv_path=env_path)
        self.api_key = os.getenv("GEMINI_API_KEY", "")
        genai.configure(api_key=self.api_key)

        print("Using Gemini embeddings — no download needed!", flush=True)

        self.client = chromadb.PersistentClient(
            path=data_dir,
            settings=Settings(anonymized_telemetry=False)
        )

        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"}
        )

        print(f"Vector store ready! ({self.collection.count()} chunks stored)", flush=True)

    def _get_embedding(self, text: str) -> List[float]:
        result = genai.embed_content(
            model="models/gemini-embedding-001",
            content=text,
            task_type="retrieval_document"
        )
        return result["embedding"]

    def _get_query_embedding(self, text: str) -> List[float]:
        result = genai.embed_content(
            model="models/gemini-embedding-001",
            content=text,
            task_type="retrieval_query"
        )
        return result["embedding"]

    def add_chunks(self, chunks: List[Dict], doc_id: str) -> int:
        if not chunks:
            return 0

        texts     = [chunk["text"] for chunk in chunks]
        metadatas = [chunk["metadata"] for chunk in chunks]
        ids       = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]

        print(f"  STEP 1: Starting embeddings for {len(texts)} chunks...", flush=True)
        sys.stdout.flush()

        embeddings = []
        for i, text in enumerate(texts):
            print(f"  STEP 2: Embedding chunk {i+1}/{len(texts)}...", flush=True)
            sys.stdout.flush()
            emb = self._get_embedding(text)
            print(f"  STEP 3: Chunk {i+1} done! size={len(emb)}", flush=True)
            embeddings.append(emb)
            time.sleep(0.1)

        print(f"  STEP 4: Saving {len(embeddings)} embeddings to ChromaDB...", flush=True)
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )

        print(f"  DONE! Added {len(chunks)} chunks.", flush=True)
        return len(chunks)

    def search(self, query: str, n_results: int = 5, doc_filter: Optional[str] = None) -> List[Dict]:
        query_embedding = self._get_query_embedding(query)

        where_filter = None
        if doc_filter:
            where_filter = {"source": doc_filter}

        count = self.collection.count()
        if count == 0:
            return []

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(n_results, count),
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )

        retrieved_chunks = []
        if results["documents"] and results["documents"][0]:
            for i in range(len(results["documents"][0])):
                retrieved_chunks.append({
                    "text":     results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "score":    round(1 - results["distances"][0][i], 4)
                })

        return retrieved_chunks

    def document_exists(self, doc_id: str) -> bool:
        results = self.collection.get(where={"source": doc_id}, limit=1)
        return len(results["ids"]) > 0

    def delete_document(self, doc_id: str) -> int:
        results = self.collection.get(where={"source": doc_id})
        if results["ids"]:
            self.collection.delete(ids=results["ids"])
            return len(results["ids"])
        return 0

    def list_documents(self) -> List[str]:
        if self.collection.count() == 0:
            return []
        results = self.collection.get(include=["metadatas"])
        sources = set()
        for metadata in results["metadatas"]:
            if "source" in metadata:
                sources.add(metadata["source"])
        return sorted(list(sources))

    def get_stats(self) -> Dict:
        total_chunks = self.collection.count()
        documents    = self.list_documents()
        return {
            "total_chunks":     total_chunks,
            "total_documents":  len(documents),
            "documents":        documents,
            "embedding_model":  self.embedding_model_name
        }
