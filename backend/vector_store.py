"""
Vector Store Module
Handles embeddings and vector database operations
"""

import os
import time
from typing import List, Dict, Any, Optional
import logging

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

class VectorStore:
    def __init__(self, persist_directory: str = "vectordb", model_name: str = "all-MiniLM-L6-v2"):
        self.persist_directory = persist_directory
        self.model_name = model_name
        
        # Initialize embedding model
        self.embedding_model = SentenceTransformer(model_name)
        
        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(path=persist_directory)
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={"description": "RAG document collection"}
        )
        
        logger.info(f"Vector store initialized with model: {model_name}")

    def add_documents(self, chunks: List[Dict[str, Any]], source_filename: str) -> List[str]:
        """Add document chunks to vector store with embeddings"""
        if not chunks:
            raise ValueError(f"No chunks provided for {source_filename}")
            
        try:
            documents = []
            metadatas = []
            ids = []
            
            for i, chunk in enumerate(chunks):
                if not chunk.get('content') or not chunk['content'].strip():
                    logger.warning(f"Skipping empty chunk {i} from {source_filename}")
                    continue
                    
                doc_id = f"{source_filename}_{i}_{int(time.time())}"
                
                documents.append(chunk['content'].strip())
                metadatas.append({
                    'source': source_filename,
                    'chunk_id': chunk['chunk_id'],
                    'word_count': chunk['metadata']['word_count'],
                    'char_count': chunk['metadata']['char_count']
                })
                ids.append(doc_id)
            
            if not documents:
                raise ValueError(f"No valid content found in chunks for {source_filename}")
            
            logger.info(f"Processing {len(documents)} valid chunks for embeddings")
            
            # Generate embeddings
            embeddings = self.embedding_model.encode(documents).tolist()
            
            if not embeddings or len(embeddings) != len(documents):
                raise ValueError(f"Failed to generate embeddings for {source_filename}")
            
            # Add to ChromaDB
            self.collection.add(
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Successfully added {len(chunks)} chunks from {source_filename} to vector store")
            return ids
            
        except Exception as e:
            logger.error(f"Error adding documents to vector store: {str(e)}")
            raise

    def search_similar(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search for similar documents using vector similarity"""
        try:
            # Generate query embedding
            query_embedding = self.embedding_model.encode([query]).tolist()
            
            # Search in ChromaDB
            results = self.collection.query(
                query_embeddings=query_embedding,
                n_results=top_k,
                include=['documents', 'metadatas', 'distances']
            )
            
            # Format results
            similar_docs = []
            if results['documents'] and results['documents'][0]:
                for i in range(len(results['documents'][0])):
                    similar_docs.append({
                        'content': results['documents'][0][i],
                        'source': results['metadatas'][0][i]['source'],
                        'score': 1.0 - results['distances'][0][i],  # Convert distance to similarity
                        'metadata': results['metadatas'][0][i]
                    })
            
            return similar_docs
            
        except Exception as e:
            logger.error(f"Error searching vector store: {str(e)}")
            raise

    def get_documents_list(self) -> List[str]:
        """Get list of unique source documents"""
        try:
            # Get all documents
            results = self.collection.get(include=['metadatas'])
            
            # Extract unique sources
            sources = set()
            if results['metadatas']:
                for metadata in results['metadatas']:
                    sources.add(metadata['source'])
            
            return list(sources)
            
        except Exception as e:
            logger.error(f"Error getting documents list: {str(e)}")
            return []

    def delete_document(self, source_filename: str) -> bool:
        """Delete all chunks from a specific document"""
        try:
            # Get all documents from this source
            results = self.collection.get(
                where={"source": source_filename},
                include=['ids']
            )
            
            if results['ids']:
                # Delete the documents
                self.collection.delete(ids=results['ids'])
                logger.info(f"Deleted {len(results['ids'])} chunks from {source_filename}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error deleting document: {str(e)}")
            return False

    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the collection"""
        try:
            count = self.collection.count()
            documents_list = self.get_documents_list()
            
            return {
                'total_chunks': count,
                'unique_documents': len(documents_list),
                'documents': documents_list
            }
            
        except Exception as e:
            logger.error(f"Error getting collection stats: {str(e)}")
            return {'total_chunks': 0, 'unique_documents': 0, 'documents': []}
