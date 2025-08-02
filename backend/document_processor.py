"""
Document Processing Module
Handles document ingestion and chunking (Step 1 of RAG)
"""

import os
from typing import List, Dict, Any
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

# Document loaders
try:
    import PyPDF2
except ImportError:
    PyPDF2 = None
    logger.warning("PyPDF2 not available - PDF processing disabled")

try:
    from docx import Document as DocxDocument
except ImportError:
    DocxDocument = None
    logger.warning("python-docx not available - DOCX processing disabled")

import json

class DocumentProcessor:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def process_document(self, file_path: str, filename: str) -> List[Dict[str, Any]]:
        """Process a document and return chunks"""
        try:
            # Extract text based on file type
            text = self._extract_text(file_path, filename)
            
            if not text or not text.strip():
                raise ValueError(f"No text could be extracted from {filename}. The file might be empty, corrupted, or contain only images.")
            
            logger.info(f"Extracted {len(text)} characters from {filename}")
            
            # Chunk the text
            chunks = self._chunk_text(text, filename)
            
            if not chunks:
                raise ValueError(f"No chunks were created from {filename}. The document might be too short.")
            
            logger.info(f"Created {len(chunks)} chunks from {filename}")
            return chunks
            
        except Exception as e:
            logger.error(f"Error processing document {filename}: {str(e)}")
            raise

    def _extract_text(self, file_path: str, filename: str) -> str:
        """Extract text from different file types"""
        file_extension = Path(filename).suffix.lower()
        
        if file_extension == '.pdf':
            return self._extract_from_pdf(file_path)
        elif file_extension == '.docx':
            return self._extract_from_docx(file_path)
        elif file_extension in ['.txt', '.md']:
            return self._extract_from_text(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_extension}")

    def _extract_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF"""
        if PyPDF2 is None:
            raise ValueError("PyPDF2 package not available. Install with: pip install PyPDF2")
            
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                if len(pdf_reader.pages) == 0:
                    raise ValueError("PDF file contains no pages")
                
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
                        else:
                            logger.warning(f"No text extracted from page {page_num + 1}")
                    except Exception as e:
                        logger.warning(f"Error extracting text from page {page_num + 1}: {str(e)}")
                        continue
                
                if not text.strip():
                    raise ValueError("No text could be extracted from PDF. The PDF might contain only images or be password-protected.")
                    
        except Exception as e:
            logger.error(f"Error extracting from PDF: {str(e)}")
            raise
        return text.strip()

    def _extract_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX"""
        if DocxDocument is None:
            raise ValueError("python-docx package not available. Install with: pip install python-docx")
        
        try:
            doc = DocxDocument(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        except Exception as e:
            logger.error(f"Error extracting from DOCX: {str(e)}")
            raise
        return text

    def _extract_from_text(self, file_path: str) -> str:
        """Extract text from plain text files"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                text = file.read()
        except Exception as e:
            logger.error(f"Error extracting from text file: {str(e)}")
            raise
        return text

    def _chunk_text(self, text: str, source: str) -> List[Dict[str, Any]]:
        """Chunk text into smaller pieces with overlap"""
        if not text or not text.strip():
            logger.warning(f"Empty text provided for chunking from {source}")
            return []
            
        chunks = []
        # Clean the text
        text = text.strip()
        
        # For very short documents, create a single chunk
        if len(text) < self.chunk_size:
            chunks.append({
                'content': text,
                'source': source,
                'chunk_id': 0,
                'metadata': {
                    'word_count': len(text.split()),
                    'char_count': len(text)
                }
            })
            return chunks
        
        words = text.split()
        
        # Calculate approximate chunk size in words
        words_per_chunk = max(50, self.chunk_size // 4)  # Minimum 50 words per chunk
        overlap_words = max(10, self.chunk_overlap // 4)  # Minimum 10 words overlap
        
        for i in range(0, len(words), words_per_chunk - overlap_words):
            chunk_words = words[i:i + words_per_chunk]
            chunk_text = ' '.join(chunk_words)
            
            if chunk_text.strip():  # Only add non-empty chunks
                chunks.append({
                    'content': chunk_text.strip(),
                    'source': source,
                    'chunk_id': len(chunks),
                    'metadata': {
                        'word_count': len(chunk_words),
                        'char_count': len(chunk_text)
                    }
                })
        
        logger.info(f"Created {len(chunks)} chunks from {source}")
        return chunks
