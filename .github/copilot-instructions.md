<!-- Use this file to provide workspace-specific custom instructions to Copilot. For more details, visit https://code.visualstudio.com/docs/copilot/copilot-customization#_use-a-githubcopilotinstructionsmd-file -->

# RAG Agent Development Instructions

This is a complete RAG (Retrieval-Augmented Generation) system with the following architecture:

## Core Components
1. **Document Processing** - Handles PDF, DOCX, TXT, MD file ingestion and chunking
2. **Vector Store** - ChromaDB with Sentence Transformers embeddings
3. **LLM Integration** - Supports Google Gemini, OpenAI GPT, and Anthropic Claude
4. **Web Frontend** - Modern HTML/CSS/JS interface with drag-drop functionality
5. **FastAPI Backend** - RESTful API with comprehensive error handling

## Technology Stack
- **Backend**: FastAPI, ChromaDB, Sentence Transformers
- **LLMs**: Google Gemini Pro, GPT-3.5/4, Claude 3
- **Frontend**: Vanilla HTML/CSS/JavaScript with modern design
- **Vector DB**: ChromaDB with persistent storage
- **Document Processing**: PyPDF2, python-docx

## Key Design Patterns
- **4-Step RAG Pipeline**: Ingest → Retrieve → Build Prompt → Generate
- **Multi-provider LLM support** with fallback mechanisms
- **Modular architecture** with clear separation of concerns
- **Error handling** at every layer with user-friendly messages
- **Performance tracking** for retrieval and generation times

## Development Guidelines
- Follow the established modular structure
- Add comprehensive error handling for new features
- Include performance timing for new operations
- Update both API and frontend when adding new capabilities
- Use type hints and docstrings for all new functions
- Test with multiple document types and LLM providers

## File Structure Context
- `backend/main.py` - FastAPI app with API endpoints
- `backend/document_processor.py` - Document loading and chunking
- `backend/vector_store.py` - Embeddings and vector operations
- `backend/llm_provider.py` - Multi-LLM integration
- `backend/retrieval_system.py` - RAG pipeline coordination
- `frontend/index.html` - Complete web interface
- `start_rag_agent.py` - Application startup script
