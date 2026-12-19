"""
document_processor.py
Handles PDF upload, text extraction, and splitting into chunks.
"""

import os
import pdfplumber
import PyPDF2
from pathlib import Path
from typing import List, Dict


class DocumentProcessor:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract all text from a PDF file."""
        text = ""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                print(f"  Reading {len(pdf.pages)} pages...")
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            print(f"  pdfplumber failed: {e}. Trying PyPDF2...")
            try:
                with open(pdf_path, "rb") as f:
                    reader = PyPDF2.PdfReader(f)
                    for page in reader.pages:
                        text += page.extract_text() + "\n"
            except Exception as e2:
                raise ValueError(f"Could not extract text: {e2}")
        return text.strip()

    def split_into_chunks(self, text: str, doc_name: str) -> List[Dict]:
        """Split text into overlapping chunks."""
        chunks = []
        start = 0
        chunk_index = 0

        while start < len(text):
            end = min(start + self.chunk_size, len(text))

            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append({
                    "text": chunk_text,
                    "metadata": {
                        "source": doc_name,
                        "chunk_index": chunk_index,
                        "start_char": start,
                        "end_char": end,
                    }
                })
                chunk_index += 1

            # Move forward — ensure we always progress
            next_start = end - self.chunk_overlap
            if next_start <= start:
                next_start = start + 1
            start = next_start

        return chunks

    def process_pdf(self, pdf_path: str) -> List[Dict]:
        """Full pipeline: extract text and split into chunks."""
        pdf_name = Path(pdf_path).name
        print(f"\nProcessing: {pdf_name}", flush=True)

        text = self.extract_text_from_pdf(pdf_path)
        if not text:
            raise ValueError(f"No text found in {pdf_name}. Is it a scanned PDF?")

        print(f"  Extracted {len(text):,} characters", flush=True)
        print(f"  Splitting into chunks...", flush=True)
        chunks = self.split_into_chunks(text, pdf_name)
        print(f"  Split into {len(chunks)} chunks — returning to main...", flush=True)
        return chunks
