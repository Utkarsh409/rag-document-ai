"""
rag_engine.py
Core RAG engine — uses Groq for fast, free answer generation.
Gemini is used only for embeddings (vector_store.py).
"""

from groq import Groq
from typing import List, Dict, Optional
from vector_store import VectorStore


class RAGEngine:
    def __init__(self, groq_api_key: str, vector_store: VectorStore, model_name: str = "llama-3.1-8b-instant"):
        self.vector_store = vector_store
        self.model_name = model_name
        self.client = Groq(api_key=groq_api_key)
        print(f"RAG Engine ready with Groq ({model_name})")

    def answer_question(self, question: str, n_context_docs: int = 5, doc_filter: Optional[str] = None) -> Dict:
        print(f"\nQuestion: {question}")

        # Step 1: Retrieve relevant chunks
        retrieved_chunks = self.vector_store.search(
            query=question,
            n_results=n_context_docs,
            doc_filter=doc_filter
        )

        if not retrieved_chunks:
            return {
                "answer": "I couldn't find relevant information in the uploaded documents. Please upload a document first.",
                "sources": [],
                "context_used": 0
            }

        # Step 2: Build context
        context_text = self._build_context(retrieved_chunks)
        print(f"  Found {len(retrieved_chunks)} relevant chunks")

        # Step 3: Ask Groq
        prompt = self._create_prompt(question, context_text)
        print(f"  Asking Groq...")

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful AI assistant that answers questions based on provided document context. Always cite sources like [Source 1], [Source 2] when referencing information."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=1024,
            )
            answer = response.choices[0].message.content.strip()
        except Exception as e:
            return {
                "answer": f"Error generating answer: {str(e)}",
                "sources": [],
                "context_used": 0
            }

        print(f"  Answer generated!")
        return {
            "answer": answer,
            "sources": self._format_sources(retrieved_chunks),
            "context_used": len(retrieved_chunks)
        }

    def _build_context(self, chunks: List[Dict]) -> str:
        parts = []
        for i, chunk in enumerate(chunks, 1):
            source = chunk["metadata"].get("source", "Unknown")
            parts.append(f"[Source {i}: {source}]\n{chunk['text']}\n")
        return "\n".join(parts)

    def _create_prompt(self, question: str, context: str) -> str:
        return f"""Answer the question using ONLY the information from the context below.
If the answer is not in the context, say "I cannot find this in the provided documents".
Reference sources like [Source 1], [Source 2] when using their information.

Context:
{context}

Question: {question}

Answer:"""

    def _format_sources(self, chunks: List[Dict]) -> List[Dict]:
        sources = []
        for i, chunk in enumerate(chunks, 1):
            sources.append({
                "source_number": i,
                "document": chunk["metadata"].get("source", "Unknown"),
                "chunk_index": chunk["metadata"].get("chunk_index", 0),
                "similarity_score": chunk.get("score", 0),
                "preview": chunk["text"][:200] + "..." if len(chunk["text"]) > 200 else chunk["text"]
            })
        return sources

    def get_available_documents(self) -> List[str]:
        return self.vector_store.list_documents()
