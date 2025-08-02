"""
Retrieval System Module
Combines vector search with LLM generation (Steps 2-4 of RAG)
"""

import time
from typing import List, Dict, Any, Tuple
import logging

logger = logging.getLogger(__name__)

class RetrievalSystem:
    def __init__(self, vector_store, llm_provider):
        self.vector_store = vector_store
        self.llm_provider = llm_provider

    def retrieve_documents(self, query: str, top_k: int = 5) -> Tuple[List[Dict[str, Any]], float]:
        """
        Step 2: Retrieve top-K relevant chunks
        """
        start_time = time.time()
        
        try:
            similar_docs = self.vector_store.search_similar(query, top_k)
            retrieval_time = time.time() - start_time
            
            logger.info(f"Retrieved {len(similar_docs)} documents in {retrieval_time:.2f}s")
            return similar_docs, retrieval_time
            
        except Exception as e:
            logger.error(f"Error retrieving documents: {str(e)}")
            raise

    def build_prompt(self, question: str, relevant_docs: List[Dict[str, Any]]) -> str:
        """
        Step 3: Build prompt with retrieved context
        """
        if not relevant_docs:
            return f"Question: {question}\n\nPlease answer the question based on your general knowledge."

        # Format context from retrieved documents
        context_parts = []
        for i, doc in enumerate(relevant_docs, 1):
            context_parts.append(f"Document {i} (from {doc['source']}):\n{doc['content']}")

        context = "\n\n".join(context_parts)

        # Build the complete prompt
        prompt = f"""You are a helpful AI assistant. Answer the question based on the provided context documents. If the context doesn't contain enough information to answer the question, say so clearly.

Context:
{context}

Question: {question}

Instructions:
- Provide a comprehensive answer based on the context
- If you quote or reference information, mention which document it came from
- If the context doesn't contain sufficient information, clearly state this
- Be concise but thorough in your response

Answer:"""

        return prompt

    def generate_response(self, question: str, relevant_docs: List[Dict[str, Any]], provider: str = 'gemini') -> Tuple[str, float]:
        """
        Steps 3-4: Build prompt and call language model
        """
        try:
            # Step 3: Build prompt with context
            prompt = self.build_prompt(question, relevant_docs)
            
            # Step 4: Call language model
            response, generation_time = self.llm_provider.generate_response(prompt, provider)
            
            logger.info(f"Generated response using {provider} in {generation_time:.2f}s")
            return response, generation_time
            
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            raise

    def get_response_with_sources(self, question: str, provider: str = 'gemini', top_k: int = 5) -> Dict[str, Any]:
        """
        Complete RAG pipeline: retrieve, build prompt, and generate response
        """
        try:
            # Step 2: Retrieve relevant documents
            relevant_docs, retrieval_time = self.retrieve_documents(question, top_k)
            
            # Steps 3-4: Generate response
            if relevant_docs:
                answer, generation_time = self.generate_response(question, relevant_docs, provider)
            else:
                answer = "I couldn't find any relevant information in the uploaded documents to answer your question. Please upload relevant documents first."
                generation_time = 0.0
            
            return {
                'answer': answer,
                'sources': relevant_docs,
                'retrieval_time': retrieval_time,
                'generation_time': generation_time,
                'total_time': retrieval_time + generation_time
            }
            
        except Exception as e:
            logger.error(f"Error in RAG pipeline: {str(e)}")
            raise
