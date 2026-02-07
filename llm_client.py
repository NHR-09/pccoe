import json
import os
import time
from typing import Dict, Any, Callable
from datetime import datetime
from pathlib import Path
from groq import Groq
from jsonschema import validate, ValidationError
from dotenv import load_dotenv

load_dotenv()

class GroqLLMClient:
    """10.2 Rate-limiting, retries, fallback logic with 10.4 Temperature control"""
    
    def __init__(self, api_key: str = None, log_dir: str = "logs"):
        self.client = Groq(api_key=api_key or os.environ.get("GROQ_API_KEY"))
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        self.call_count = 0
        self.last_call_time = 0
        self.min_interval = 1.0  # Rate limiting
    
    def _rate_limit(self):
        """Simple rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self.last_call_time
        if time_since_last < self.min_interval:
            time.sleep(self.min_interval - time_since_last)
        self.last_call_time = time.time()
    
    def call(self, system_prompt: str, user_prompt: str, validator: Callable[[Dict], bool], 
             max_tokens: int = 512, max_retries: int = 2, schema: Dict = None) -> Dict[str, Any]:
        """6.3 Anti-hallucination & retry logic with validation"""
        
        self._rate_limit()
        self.call_count += 1
        
        for attempt in range(max_retries + 1):
            try:
                response = self.client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0.0,  # 10.4 Deterministic outputs
                    max_tokens=max_tokens,
                    response_format={"type": "json_object"}
                )
                
                result = json.loads(response.choices[0].message.content)
                
                # Schema validation if provided
                if schema:
                    validate(instance=result, schema=schema)
                
                # Custom validation
                if validator(result):
                    self._log_call(system_prompt, user_prompt, result)
                    return result
                else:
                    if attempt == max_retries:
                        self._log_call(system_prompt, user_prompt, {"error": "Validation failed", "result": result})
                        raise ValueError(f"LLM output validation failed after {max_retries + 1} attempts")
                    
                    time.sleep(2 ** attempt)  # Exponential backoff
                    
            except (json.JSONDecodeError, ValidationError) as e:
                if attempt == max_retries:
                    self._log_call(system_prompt, user_prompt, {"error": str(e)})
                    raise ValueError(f"Invalid JSON/Schema after {max_retries + 1} attempts: {str(e)}")
                
                time.sleep(2 ** attempt)
                
            except Exception as e:
                if attempt == max_retries:
                    self._log_call(system_prompt, user_prompt, {"error": str(e)})
                    raise
                
                time.sleep(2 ** attempt)
        
        raise ValueError("Unexpected error in LLM call")
    
    def _log_call(self, system: str, user: str, output: Dict) -> None:
        """10.3 LLM input/output provenance logs"""
        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "system": system[:200] + "..." if len(system) > 200 else system,
            "user": user[:500] + "..." if len(user) > 500 else user,
            "output": output,
            "call_count": self.call_count
        }
        
        log_file = self.log_dir / f"{timestamp.replace(':', '-').replace('.', '-')}.json"
        with open(log_file, "w") as f:
            json.dump(log_entry, f, indent=2)
