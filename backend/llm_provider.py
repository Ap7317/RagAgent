"""
LLM Provider Module
Supports multiple language models (GPT-4, Claude, Gemini)
"""

import os
import time
from typing import Dict, Any, Optional
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

class LLMProvider:
    def __init__(self):
        self.providers = {
            'openai': self._init_openai,
            'anthropic': self._init_anthropic,
            'gemini': self._init_gemini
        }
        
        # Initialize available providers
        self.clients = {}
        for provider_name, init_func in self.providers.items():
            try:
                client = init_func()
                if client:
                    self.clients[provider_name] = client
                    logger.info(f"Initialized {provider_name} provider")
            except Exception as e:
                logger.warning(f"Failed to initialize {provider_name}: {str(e)}")

    def _init_openai(self):
        """Initialize OpenAI client"""
        try:
            import openai
            api_key = os.getenv('OPENAI_API_KEY')
            if api_key:
                return openai.OpenAI(api_key=api_key)
        except ImportError:
            logger.warning("OpenAI library not installed")
        except Exception as e:
            logger.error(f"Error initializing OpenAI: {str(e)}")
        return None

    def _init_anthropic(self):
        """Initialize Anthropic client"""
        try:
            import anthropic
            api_key = os.getenv('ANTHROPIC_API_KEY')
            if api_key:
                return anthropic.Anthropic(api_key=api_key)
        except ImportError:
            logger.warning("Anthropic library not installed")
        except Exception as e:
            logger.error(f"Error initializing Anthropic: {str(e)}")
        return None

    def _init_gemini(self):
        """Initialize Google Gemini client"""
        try:
            import google.generativeai as genai
            api_key = os.getenv('GOOGLE_API_KEY')
            if api_key:
                genai.configure(api_key=api_key)
                return genai
        except ImportError:
            logger.warning("Google Generative AI library not installed")
        except Exception as e:
            logger.error(f"Error initializing Gemini: {str(e)}")
        return None

    def generate_response(self, prompt: str, provider: str = 'gemini') -> tuple[str, float]:
        """Generate response using specified provider"""
        if provider not in self.clients:
            available = list(self.clients.keys())
            if not available:
                raise ValueError("No LLM providers available. Please check your API keys.")
            provider = available[0]  # Use first available provider
            logger.warning(f"Requested provider not available, using {provider}")

        start_time = time.time()
        
        try:
            if provider == 'openai':
                response = self._generate_openai(prompt)
            elif provider == 'anthropic':
                response = self._generate_anthropic(prompt)
            elif provider == 'gemini':
                response = self._generate_gemini(prompt)
            else:
                raise ValueError(f"Unknown provider: {provider}")
            
            generation_time = time.time() - start_time
            return response, generation_time
            
        except Exception as e:
            logger.error(f"Error generating response with {provider}: {str(e)}")
            raise

    def _generate_openai(self, prompt: str) -> str:
        """Generate response using OpenAI GPT (Free tier)"""
        try:
            response = self.clients['openai'].chat.completions.create(
                model="gpt-3.5-turbo",  # Free tier model
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that answers questions based on the provided context."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,  # Reduced for free tier
                temperature=0.7
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI API error: {str(e)}")
            raise

    def _generate_anthropic(self, prompt: str) -> str:
        """Generate response using Anthropic Claude"""
        try:
            response = self.clients['anthropic'].messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=1000,
                temperature=0.7,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"Anthropic API error: {str(e)}")
            raise

    def _generate_gemini(self, prompt: str) -> str:
        """Generate response using Google Gemini (Free tier)"""
        try:
            # Use the free model - gemini-1.5-flash is free with rate limits
            model = self.clients['gemini'].GenerativeModel('gemini-1.5-flash')
            response = model.generate_content(
                prompt,
                generation_config=self.clients['gemini'].types.GenerationConfig(
                    temperature=0.7,
                    max_output_tokens=500  # Reduced for free tier
                )
            )
            return response.text
        except Exception as e:
            logger.error(f"Gemini API error: {str(e)}")
            raise

    def get_available_providers(self) -> list[str]:
        """Get list of available providers"""
        return list(self.clients.keys())
