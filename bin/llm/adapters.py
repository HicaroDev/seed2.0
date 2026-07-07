#!/usr/bin/env python3
"""
Seed2.0 LLM Adapters — Interface unificada para qualquer backend LLM
"""

import json
import os
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode


class LLMAdapter(ABC):
    """Interface abstrata para qualquer LLM backend"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.api_url = config.get('api_url', '')
        self.api_key = config.get('api_key', '')
        self.model = config.get('model', '')
        self.max_tokens = config.get('max_tokens', 4096)
    
    @abstractmethod
    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Envia mensagens e retorna resposta"""
        pass
    
    def chat_with_tools(self, messages: List[Dict[str, str]], 
                       tools: List[Dict[str, Any]], **kwargs) -> Dict[str, Any]:
        """Chat com suporte a tools/functions (opcional)"""
        # Fallback para chat simples
        response = self.chat(messages, **kwargs)
        return {"role": "assistant", "content": response}
    
    def _make_request(self, data: Dict[str, Any], headers: Dict[str, str]) -> Dict[str, Any]:
        """Faz request HTTP para a API"""
        try:
            req = Request(
                self.api_url,
                data=json.dumps(data).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            with urlopen(req, timeout=30) as response:
                return json.loads(response.read().decode('utf-8'))
                
        except HTTPError as e:
            error_body = e.read().decode('utf-8')
            raise Exception(f"LLM API error {e.code}: {error_body}")
        except Exception as e:
            raise Exception(f"LLM request failed: {str(e)}")


class OpenAIAdapter(LLMAdapter):
    """Adapter para OpenAI API (GPT-4, GPT-4-turbo, GPT-3.5)"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        if not self.api_url:
            self.api_url = "https://api.openai.com/v1/chat/completions"
        if not self.model:
            self.model = "gpt-4-turbo"
    
    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Envia mensagens para OpenAI"""
        data = {
            "model": self.model,
            "messages": messages,
            "max_tokens": kwargs.get('max_tokens', self.max_tokens),
            "temperature": kwargs.get('temperature', 0.7)
        }
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        response = self._make_request(data, headers)
        return response['choices'][0]['message']['content']
    
    def chat_with_tools(self, messages: List[Dict[str, str]], 
                       tools: List[Dict[str, Any]], **kwargs) -> Dict[str, Any]:
        """Chat com function calling"""
        data = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "max_tokens": kwargs.get('max_tokens', self.max_tokens),
            "temperature": kwargs.get('temperature', 0.7)
        }
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        response = self._make_request(data, headers)
        return response['choices'][0]['message']


class ClaudeAdapter(LLMAdapter):
    """Adapter para Anthropic API (Claude 3.5 Sonnet, Claude 3 Opus)"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        if not self.api_url:
            self.api_url = "https://api.anthropic.com/v1/messages"
        if not self.model:
            self.model = "claude-sonnet-4-20250514"
    
    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Envia mensagens para Claude"""
        # Claude usa formato diferente: system separado
        system_msg = ""
        claude_messages = []
        
        for msg in messages:
            if msg['role'] == 'system':
                system_msg = msg['content']
            else:
                claude_messages.append(msg)
        
        data = {
            "model": self.model,
            "max_tokens": kwargs.get('max_tokens', self.max_tokens),
            "messages": claude_messages
        }
        
        if system_msg:
            data["system"] = system_msg
        
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01"
        }
        
        response = self._make_request(data, headers)
        return response['content'][0]['text']


class GeminiAdapter(LLMAdapter):
    """Adapter para Google Gemini API"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        if not self.model:
            self.model = "gemini-2.0-flash"
        # URL será construída com o model
        if not self.api_url:
            self.api_url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
    
    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Envia mensagens para Gemini"""
        # Converter formato para Gemini
        contents = []
        for msg in messages:
            role = "user" if msg['role'] == 'user' else "model"
            contents.append({
                "role": role,
                "parts": [{"text": msg['content']}]
            })
        
        data = {
            "contents": contents,
            "generationConfig": {
                "maxOutputTokens": kwargs.get('max_tokens', self.max_tokens),
                "temperature": kwargs.get('temperature', 0.7)
            }
        }
        
        url = f"{self.api_url}?key={self.api_key}"
        
        try:
            req = Request(
                url,
                data=json.dumps(data).encode('utf-8'),
                headers={"Content-Type": "application/json"},
                method='POST'
            )
            
            with urlopen(req, timeout=30) as response:
                result = json.loads(response.read().decode('utf-8'))
                return result['candidates'][0]['content']['parts'][0]['text']
                
        except Exception as e:
            raise Exception(f"Gemini request failed: {str(e)}")


class OllamaAdapter(LLMAdapter):
    """Adapter para Ollama (LLMs locais)"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        if not self.api_url:
            self.api_url = "http://localhost:11434/api/generate"
        if not self.model:
            self.model = "llama3"
    
    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Envia mensagens para Ollama"""
        # Converter para formato Ollama
        prompt = "\n".join([f"{m['role']}: {m['content']}" for m in messages])
        
        data = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": kwargs.get('max_tokens', self.max_tokens),
                "temperature": kwargs.get('temperature', 0.7)
            }
        }
        
        headers = {"Content-Type": "application/json"}
        
        response = self._make_request(data, headers)
        return response['response']


class CustomAdapter(LLMAdapter):
    """Adapter genérico para qualquer API HTTP compatível"""
    
    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """Envia mensagens para API customizada"""
        data = {
            "model": self.model,
            "messages": messages,
            "max_tokens": kwargs.get('max_tokens', self.max_tokens),
            "temperature": kwargs.get('temperature', 0.7)
        }
        
        headers = {
            "Content-Type": "application/json"
        }
        
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        response = self._make_request(data, headers)
        
        # Tentar extrair resposta de vários formatos possíveis
        if 'choices' in response:
            return response['choices'][0]['message']['content']
        elif 'content' in response:
            return response['content'][0]['text']
        elif 'response' in response:
            return response['response']
        elif 'message' in response:
            return response['message']
        else:
            return str(response)


# ============================================================
# Adapter Factory
# ============================================================
class LLMAdapterFactory:
    """Factory para criar adapters"""
    
    ADAPTERS = {
        "openai": OpenAIAdapter,
        "claude": ClaudeAdapter,
        "gemini": GeminiAdapter,
        "ollama": OllamaAdapter,
        "custom": CustomAdapter
    }
    
    @classmethod
    def create(cls, backend: str, config: Dict[str, Any]) -> LLMAdapter:
        """Cria adapter para o backend especificado"""
        adapter_class = cls.ADAPTERS.get(backend)
        if not adapter_class:
            raise ValueError(f"Backend desconhecido: {backend}. Disponíveis: {list(cls.ADAPTERS.keys())}")
        
        return adapter_class(config)
    
    @classmethod
    def register(cls, name: str, adapter_class: type):
        """Registra novo adapter"""
        cls.ADAPTERS[name] = adapter_class


# ============================================================
# LLM Manager
# ============================================================
class LLMManager:
    """Gerencia múltiplos backends LLM"""
    
    def __init__(self, config_path: str = None):
        self.backends = {}
        self.default_backend = None
        
        if config_path:
            self.load_config(config_path)
    
    def load_config(self, config_path: str):
        """Carrega configuração de backends"""
        # Em uma implementação real, leria YAML/JSON
        # Por ora, aceita dict
        if isinstance(config_path, dict):
            config = config_path
        else:
            # Ler arquivo
            with open(config_path, 'r') as f:
                config = json.load(f)
        
        self.default_backend = config.get('default_backend', 'openai')
        
        for name, backend_config in config.get('backends', {}).items():
            adapter = LLMAdapterFactory.create(name, backend_config)
            self.backends[name] = adapter
    
    def get_backend(self, name: str = None) -> LLMAdapter:
        """Retorna backend específico ou o padrão"""
        backend_name = name or self.default_backend
        return self.backends.get(backend_name)
    
    def chat(self, messages: List[Dict[str, str]], 
             backend: str = None, **kwargs) -> str:
        """Chat usando backend específico ou padrão"""
        adapter = self.get_backend(backend)
        if not adapter:
            raise ValueError(f"Backend não encontrado: {backend or self.default_backend}")
        
        return adapter.chat(messages, **kwargs)
    
    def list_backends(self) -> List[str]:
        """Lista backends disponíveis"""
        return list(self.backends.keys())


# ============================================================
# Exemplo de uso
# ============================================================
if __name__ == "__main__":
    # Exemplo de uso
    config = {
        "default_backend": "openai",
        "backends": {
            "openai": {
                "api_key": os.environ.get("OPENAI_API_KEY", ""),
                "model": "gpt-4-turbo"
            },
            "ollama": {
                "api_url": "http://localhost:11434/api/generate",
                "model": "llama3"
            }
        }
    }
    
    manager = LLMManager(config)
    
    print("Backends disponíveis:", manager.list_backends())
    
    # Testar chat
    messages = [
        {"role": "system", "content": "Você é um assistente útil."},
        {"role": "user", "content": "Olá! Como vai?"}
    ]
    
    try:
        response = manager.chat(messages)
        print("Resposta:", response)
    except Exception as e:
        print(f"Erro: {e}")
