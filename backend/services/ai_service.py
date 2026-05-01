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

    async def analyze_intent(self, user_message: str) -> Dict[str, Any]:
        """Uses the local model for fast intent classification and entity extraction."""
        prompt = """Analyze this accounting query. Return JSON strictly in this format:
{
    "intent": "query_balance" | "query_unpaid_invoices" | "mark_invoice_paid" | "query_tax" | "query_tasks" | "unknown",
    "entities": {"invoice_number": "...", "party_name": "..."}
}
Query: """ + user_message
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(f"{self.base_url}/api/generate", json={
                    "model": self.fast_model,
                    "prompt": prompt,
                    "stream": False,
                    "format": "json",
                    "options": {"temperature": 0.0, "num_predict": 100}
                })
                result = response.json()
                return json.loads(result.get("response", "{}"))
        except Exception as e:
            print(f"Ollama Intent Error: {e}")
            return {"intent": "unknown", "entities": {}}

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
        """
        Extracts structured data from raw OCR text using the main AI model.
        Includes self-correction instructions for the LLM.
        """
        prompt = f"""Extract high-precision accounting data from this raw OCR text. 
Return ONLY a valid JSON object. If a field is missing, use null or 0.

Required Fields:
- invoice_number (string)
- party_name (string)
- total_amount (number)
- currency (string, default "INR")
- tax_amount (number)

OCR TEXT:
{ocr_text}

JSON RESPONSE:"""
        
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(f"{self.base_url}/api/generate", json={
                    "model": self.main_model,
                    "prompt": prompt,
                    "stream": False,
                    "format": "json",
                     "options": {"temperature": 0.1}
                })
                
                resp_json = response.json()
                raw_resp = resp_json.get("response", "{}")
                data = json.loads(raw_resp)
                
                # Basic validation/normalization
                if not data.get("total_amount"):
                    data["total_amount"] = 0.0
                else:
                    try:
                        data["total_amount"] = float(data["total_amount"])
                    except:
                        data["total_amount"] = 0.0
                        
                return data
        except Exception as e:
            print(f"Extraction Error: {e}")
            return {"error": "Failed to extract data", "total_amount": 0.0}
