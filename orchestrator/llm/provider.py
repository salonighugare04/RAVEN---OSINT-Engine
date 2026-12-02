from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod
import time
import logging

from .. config import LLMConfig


logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
    
    @abstractmethod
    def generate(self, prompt: str, model: Optional[str] = None, **kwargs) -> str:
        """Generate text from prompt"""
        pass
    
    @abstractmethod
    def generate_structured(self, prompt: str, model: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """Generate structured output (JSON)"""
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI/GPT provider"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        
        if not config.openai_api_key:
            raise ValueError("OpenAI API key not found. Set OPENAI_API_KEY in .env")
        
        try:
            from langchain_openai import ChatOpenAI
            self.llm = ChatOpenAI(
                api_key=config.openai_api_key,
                model=config.supervisor_model,
                temperature=config.temperature,
                max_tokens=config.max_tokens
            )
        except ImportError: 
            raise ImportError("langchain-openai not installed. Run: pip install langchain-openai")
    
    def generate(self, prompt: str, model: Optional[str] = None, **kwargs) -> str:
        """Generate text completion"""
        start_time = time.time()
        
        try:
            if model:
                from langchain_openai import ChatOpenAI
                llm = ChatOpenAI(
                    api_key=self. config.openai_api_key,
                    model=model,
                    temperature=kwargs.get("temperature", self.config.temperature),
                    max_tokens=kwargs.get("max_tokens", self.config. max_tokens)
                )
                response = llm.invoke(prompt)
            else:
                response = self.llm.invoke(prompt)
            
            duration = time.time() - start_time
            self.logger.info(f"OpenAI call completed in {duration:.2f}s")
            
            return response. content
        
        except Exception as e:
            self.logger.error(f"OpenAI API error: {e}")
            raise
    
    def generate_structured(self, prompt: str, model: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """Generate JSON output"""
        import json
        
        json_prompt = f"{prompt}\n\nRespond ONLY with valid JSON. No other text."
        response = self.generate(json_prompt, model, **kwargs)
        
        # Extract JSON from response
        response = response.strip()
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
        
        try:
            return json.loads(response. strip())
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON: {response[: 200]}")
            raise ValueError(f"LLM did not return valid JSON: {e}")


class GeminiProvider(LLMProvider):
    """Google Gemini provider"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        
        if not config.gemini_api_key:
            raise ValueError("Gemini API key not found. Set GEMINI_API_KEY in .env")
        
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            self.llm = ChatGoogleGenerativeAI(
                model=config.supervisor_model or "gemini-1.5-flash",
                google_api_key=config.gemini_api_key,
                temperature=config.temperature,
                max_tokens=config.max_tokens
            )
        except ImportError:
            raise ImportError("langchain-google-genai not installed. Run: pip install langchain-google-genai")
    
    def generate(self, prompt: str, model: Optional[str] = None, **kwargs) -> str:
        """Generate text completion"""
        start_time = time.time()
        
        try:
            if model:
                from langchain_google_genai import ChatGoogleGenerativeAI
                llm = ChatGoogleGenerativeAI(
                    model=model,
                    google_api_key=self.config.gemini_api_key,
                    temperature=kwargs.get("temperature", self.config.temperature),
                    max_tokens=kwargs.get("max_tokens", self.config.max_tokens)
                )
                response = llm.invoke(prompt)
            else:
                response = self. llm.invoke(prompt)
            
            duration = time.time() - start_time
            self.logger.info(f"Gemini call completed in {duration:. 2f}s")
            
            return response.content
        
        except Exception as e:
            self.logger.error(f"Gemini API error: {e}")
            raise
    
    def generate_structured(self, prompt: str, model: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """Generate JSON output"""
        import json
        
        json_prompt = f"{prompt}\n\nRespond ONLY with valid JSON. No other text."
        response = self.generate(json_prompt, model, **kwargs)
        
        # Parse JSON
        response = response.strip()
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
        
        try:
            return json. loads(response. strip())
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON: {response[: 200]}")
            raise ValueError(f"LLM did not return valid JSON: {e}")


class OllamaProvider(LLMProvider):
    """Ollama local LLM provider"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        
        try:
            from langchain_ollama import ChatOllama
            self.llm = ChatOllama(
                model=config.supervisor_model or "llama3.1:8b",
                temperature=config. temperature,
                num_predict=config.max_tokens
            )
            self.logger.info(f" Ollama initialized with model: {config.supervisor_model or 'llama3.1:8b'}")
        except ImportError:
            raise ImportError("langchain-ollama not installed. Run: pip install langchain-ollama")
    
    def generate(self, prompt: str, model: Optional[str] = None, **kwargs) -> str:
        """Generate text completion"""
        start_time = time.time()
        
        try:
            if model:
                from langchain_ollama import ChatOllama
                llm = ChatOllama(
                    model=model,
                    temperature=kwargs.get("temperature", self.config.temperature),
                    num_predict=kwargs.get("max_tokens", self.config.max_tokens)
                )
                response = llm.invoke(prompt)
            else:
                response = self.llm.invoke(prompt)
            
            duration = time.time() - start_time
            self.logger.info(f"Ollama call completed in {duration:.2f}s")
            
            return response.content
        
        except Exception as e:
            self.logger.error(f"Ollama error: {e}")
            raise
    
    def generate_structured(self, prompt: str, model: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """Generate JSON output"""
        import json
        
        json_prompt = f"{prompt}\n\nRespond ONLY with valid JSON. No markdown, no explanations."
        response = self. generate(json_prompt, model, **kwargs)
        
        # Parse JSON
        response = response. strip()
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
        
        try: 
            return json.loads(response.strip())
        except json. JSONDecodeError as e: 
            self.logger.error(f"Failed to parse JSON: {response[:200]}")
            raise ValueError(f"Ollama did not return valid JSON: {e}")


class AnthropicProvider(LLMProvider):
    """Anthropic/Claude provider"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        
        if not config.anthropic_api_key:
            raise ValueError("Anthropic API key not found. Set ANTHROPIC_API_KEY in .env")
        
        try:
            from langchain_anthropic import ChatAnthropic
            self.llm = ChatAnthropic(
                api_key=config.anthropic_api_key,
                model=config.supervisor_model,
                temperature=config.temperature,
                max_tokens=config. max_tokens
            )
        except ImportError:
            raise ImportError("langchain-anthropic not installed. Run: pip install langchain-anthropic")
    
    def generate(self, prompt: str, model: Optional[str] = None, **kwargs) -> str:
        """Generate text completion"""
        start_time = time.time()
        
        try: 
            if model:
                from langchain_anthropic import ChatAnthropic
                llm = ChatAnthropic(
                    api_key=self.config. anthropic_api_key,
                    model=model,
                    temperature=kwargs.get("temperature", self.config.temperature),
                    max_tokens=kwargs. get("max_tokens", self. config.max_tokens)
                )
                response = llm. invoke(prompt)
            else:
                response = self.llm.invoke(prompt)
            
            duration = time.time() - start_time
            self.logger.info(f"Anthropic call completed in {duration:.2f}s")
            
            return response.content
        
        except Exception as e:
            self. logger.error(f"Anthropic API error: {e}")
            raise
    
    def generate_structured(self, prompt: str, model: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """Generate JSON output"""
        import json
        
        json_prompt = f"{prompt}\n\nRespond ONLY with valid JSON. No other text."
        response = self.generate(json_prompt, model, **kwargs)
        
        # Parse JSON
        response = response.strip()
        if response.startswith("```json"):
            response = response[7:]
        if response. startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]
        
        try:
            return json.loads(response.strip())
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse JSON: {response[:200]}")
            raise ValueError(f"LLM did not return valid JSON: {e}")


class MockProvider(LLMProvider):
    """Mock provider for testing without API keys"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.logger. info(" MockProvider initialized - using fake responses")
    
    def generate(self, prompt: str, model: Optional[str] = None, **kwargs) -> str:
        """Return mock response"""
        self.logger.info(f"MockProvider.generate() called (prompt length: {len(prompt)})")
        
        if "supervisor" in prompt.lower() or "tool selection" in prompt.lower():
            return self._mock_supervisor_response()
        elif "critic" in prompt.lower() or "validate" in prompt.lower():
            return self._mock_critic_response()
        else:
            return "Mock LLM response for testing"
    
    def generate_structured(self, prompt: str, model: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """Return mock JSON response"""
        self.logger. info(f"MockProvider.generate_structured() called")
        
        if "supervisor" in prompt.lower() or "tool selection" in prompt.lower():
            return self._mock_supervisor_json()
        elif "critic" in prompt.lower() or "validate" in prompt.lower():
            return self._mock_critic_json()
        else:
            return {"mock": True, "message": "Mock structured response"}
    
    def _mock_supervisor_response(self) -> str:
        return "Based on the input, I recommend: Sherlock, Holehe, Maigret"
    
    def _mock_supervisor_json(self) -> Dict[str, Any]:
        return {
            "tools_to_run": ["sherlock", "holehe", "maigret"],
            "reasoning": "Username and email provided, using fast tools",
            "parallel_groups": [["sherlock", "maigret"], ["holehe"]],
            "estimated_time": 60,
            "skip_tools": ["social_analyzer"],
            "skip_reasons": {"social_analyzer": "Too slow for fast mode"}
        }
    
    def _mock_critic_response(self) -> str:
        return "Validation Assessment: High confidence (85%)"
    
    def _mock_critic_json(self) -> Dict[str, Any]:
        return {
            "overall_status": "accepted",
            "adjusted_confidence": 0.85,
            "conflicts": [],
            "platform_assessments": [
                {
                    "platform": "GitHub",
                    "status": "accepted",
                    "confidence": 0.95,
                    "reasoning": "Verified account"
                }
            ],
            "summary": "High confidence match",
            "recommendations": ["Manually verify low-confidence platforms"]
        }


def create_llm_provider(config: LLMConfig) -> LLMProvider:
    """Factory function to create appropriate LLM provider"""
    if config.mock_mode:
        logger.info("Creating MockProvider (no API calls)")
        return MockProvider(config)
    
    if config.provider == "openai":
        logger.info(f"Creating OpenAIProvider (model: {config.supervisor_model})")
        return OpenAIProvider(config)
    
    elif config.provider == "gemini":
        logger.info(f"Creating GeminiProvider (model: {config.supervisor_model})")
        return GeminiProvider(config)
    
    elif config.provider == "ollama":
        logger.info(f"Creating OllamaProvider (model: {config.supervisor_model or 'llama3.1:8b'})")
        return OllamaProvider(config)
    
    elif config.provider == "anthropic":
        logger. info(f"Creating AnthropicProvider (model: {config. supervisor_model})")
        return AnthropicProvider(config)
    
    else:
        raise ValueError(f"Unsupported LLM provider: {config.provider}")
    