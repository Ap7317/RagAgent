"""
Complete RAG Agent Backend with FastAPI
Implements the 4 core RAG steps:
1. Document Ingestion & Storage
2. Retrieval System
3. Prompt Building
4. LLM Integration
"""

import os
import tempfile
from typing import List, Optional, Dict, Any
from pathlib import Path
import logging

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from document_processor import DocumentProcessor
from vector_store import VectorStore
from llm_provider import LLMProvider
from retrieval_system import RetrievalSystem

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="RAG Agent API", version="1.0.0")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for frontend (relative to parent directory)
import os
frontend_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
app.mount("/static", StaticFiles(directory=frontend_path), name="static")

# Global variables for RAG components
doc_processor = None
vector_store = None
llm_provider = None
retrieval_system = None

@app.on_event("startup")
async def startup_event():
    """Initialize RAG components on startup"""
    global doc_processor, vector_store, llm_provider, retrieval_system
    
    logger.info("Initializing RAG components...")
    
    try:
        # Initialize components with proper error handling
        doc_processor = DocumentProcessor()
        logger.info("✓ Document processor initialized")
        
        vector_store = VectorStore(persist_directory="vectordb")
        logger.info("✓ Vector store initialized")
        
        llm_provider = LLMProvider()
        logger.info("✓ LLM provider initialized")
        
        retrieval_system = RetrievalSystem(vector_store, llm_provider)
        logger.info("✓ Retrieval system initialized")
        
        logger.info("All RAG components initialized successfully!")
        
    except Exception as e:
        logger.error(f"Failed to initialize RAG components: {str(e)}")
        raise

class QueryRequest(BaseModel):
    question: str
    llm_provider: str = "gemini"  # gemini, openai, anthropic
    top_k: int = 5

class QueryResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]]
    retrieval_time: float
    generation_time: float

@app.get("/health")
async def health_check():
    """Health check endpoint to verify all components are initialized"""
    status = {
        "status": "healthy",
        "components": {
            "document_processor": doc_processor is not None,
            "vector_store": vector_store is not None,
            "llm_provider": llm_provider is not None,
            "retrieval_system": retrieval_system is not None
        }
    }
    
    all_initialized = all(status["components"].values())
    if not all_initialized:
        status["status"] = "initializing"
        
    return status

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the frontend HTML page"""
    frontend_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "index.html")
    with open(frontend_file, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    Step 1: Ingest and Store Documents
    - Load document
    - Chunk into smaller parts
    - Create embeddings
    - Store in vector database
    """
    # Check if components are initialized
    if not all([doc_processor, vector_store, llm_provider, retrieval_system]):
        raise HTTPException(
            status_code=503, 
            detail="System is still initializing. Please wait a moment and try again."
        )
    
    try:
        logger.info(f"Received file: {file.filename}, content type: {file.content_type}")
        
        # Check file size
        content = await file.read()
        file_size = len(content)
        logger.info(f"File size: {file_size} bytes")
        
        if file_size == 0:
            raise HTTPException(status_code=400, detail="Empty file uploaded")
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{file.filename}") as temp_file:
            temp_file.write(content)
            temp_file_path = temp_file.name
            
        logger.info(f"Saved temporary file: {temp_file_path}")

        # Process document
        chunks = doc_processor.process_document(temp_file_path, file.filename)
        logger.info(f"Created {len(chunks)} chunks")
        
        # Store in vector database
        doc_ids = vector_store.add_documents(chunks, file.filename)
        logger.info(f"Stored {len(doc_ids)} document chunks")
        
        # Clean up temp file
        os.unlink(temp_file_path)
        
        return {
            "message": f"Successfully processed {file.filename}",
            "chunks_created": len(chunks),
            "document_ids": doc_ids
        }
        
    except Exception as e:
        logger.error(f"Error processing document: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")

@app.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """
    Steps 2-4: Complete RAG Pipeline
    2. Retrieve top-K relevant chunks
    3. Build prompt with context
    4. Call language model
    """
    # Check if components are initialized
    if not all([doc_processor, vector_store, llm_provider, retrieval_system]):
        raise HTTPException(
            status_code=503, 
            detail="System is still initializing. Please wait a moment and try again."
        )
    
    try:
        # Step 2: Retrieve relevant documents
        relevant_docs, retrieval_time = retrieval_system.retrieve_documents(
            request.question, 
            top_k=request.top_k
        )
        
        if not relevant_docs:
            return QueryResponse(
                answer="I couldn't find any relevant information in the uploaded documents to answer your question.",
                sources=[],
                retrieval_time=retrieval_time,
                generation_time=0.0
            )
        
        # Steps 3-4: Build prompt and generate response
        answer, generation_time = retrieval_system.generate_response(
            request.question,
            relevant_docs,
            provider=request.llm_provider
        )
        
        # Format sources for response
        sources = [
            {
                "content": doc["content"][:200] + "..." if len(doc["content"]) > 200 else doc["content"],
                "source": doc["source"],
                "score": doc["score"]
            }
            for doc in relevant_docs
        ]
        
        return QueryResponse(
            answer=answer,
            sources=sources,
            retrieval_time=retrieval_time,
            generation_time=generation_time
        )
        
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

@app.get("/documents")
async def list_documents():
    """Get list of uploaded documents"""
    try:
        documents = vector_store.get_documents_list()
        return {"documents": documents}
    except Exception as e:
        logger.error(f"Error listing documents: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error listing documents: {str(e)}")

@app.delete("/documents/{document_name}")
async def delete_document(document_name: str):
    """Delete a document from the vector store"""
    try:
        success = vector_store.delete_document(document_name)
        if success:
            return {"message": f"Document {document_name} deleted successfully"}
        else:
            raise HTTPException(status_code=404, detail="Document not found")
    except Exception as e:
        logger.error(f"Error deleting document: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error deleting document: {str(e)}")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "message": "RAG Agent is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
