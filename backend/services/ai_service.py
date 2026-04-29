import httpx
import json
import os
from typing import List, Dict, Any, AsyncGenerator

class OllamaService:
    def __init__(self):
        # Ensure we use exactly what's in .env, with local fallbacks
        self.base_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.main_model = os.getenv("OLLAMA_MAIN_MODEL", "llama3.2:latest")
        self.fast_model = os.getenv("OLLAMA_FAST_MODEL", "llama3.2:latest")

    async def classify_intent(self, user_message: str) -> str:
        """Uses the local model for fast intent classification."""
        prompt = f"Classify this accounting query into ONE word: [invoice, balance, tax, help, unknown]. Query: {user_message}"
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(f"{self.base_url}/api/generate", json={
                    "model": self.fast_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.1, "num_predict": 10}
                })
                result = response.json()
                return result.get("response", "unknown").strip().lower()
        except Exception as e:
            print(f"Ollama Intent Error: {e}")
            return "unknown"

    async def generate_stream_response(
        self, 
        system_prompt: str, 
        messages: List[Dict[str, str]]
    ) -> AsyncGenerator[str, None]:
        """Streams responses from the main model."""
        payload = {
            "model": self.main_model,
            "messages": [{"role": "system", "content": system_prompt}] + messages,
            "stream": True,
            "options": {"temperature": 0.7}
        }
        
        print(f"Calling Ollama model: {self.main_model}")
        
        try:
            async with httpx.AsyncClient(timeout=200.0) as client:
                async with client.stream("POST", f"{self.base_url}/api/chat", json=payload) as response:
                    async for line in response.aiter_lines():
                        if line:
                            try:
                                chunk = json.loads(line)
                                if "message" in chunk:
                                    yield chunk["message"]["content"]
                                if chunk.get("done"):
                                    break
                            except Exception as e:
                                continue
        except Exception as e:
            yield f"Error connecting to AI: {str(e)}. Please make sure Ollama is running."

    async def extract_invoice_data(self, ocr_text: str) -> Dict[str, Any]:
        """Extracts structured data from raw OCR text."""
        prompt = f"Extract JSON: {ocr_text}. Required: invoice_number, party_name, total_amount."
        
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(f"{self.base_url}/api/generate", json={
                    "model": self.main_model,
                    "prompt": prompt,
                    "stream": False,
                    "format": "json"
                })
                return json.loads(response.json()["response"])
        except Exception as e:
            return {"error": "Failed to extract data"}
