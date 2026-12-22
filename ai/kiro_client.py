import os
import json
import base64
import mimetypes
import requests
from dotenv import load_dotenv

load_dotenv()

# Telegram tools definition
CLOUDMIND_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "Menampilkan file cloud milik user berdasarkan tipe (foto, video, dokumen, audio)",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_type": {
                        "type": "string",
                        "enum": ["photo", "video", "document", "audio", "all"],
                        "description": "Tipe file yang ingin ditampilkan"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Jumlah file maksimal yang ditampilkan (default 10)"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Mencari file cloud milik user berdasarkan nama atau keyword",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Kata kunci pencarian"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Jumlah hasil maksimal (default 10)"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "download_file",
            "description": "Mengirim file cloud ke Telegram user",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_id": {
                        "type": "integer",
                        "description": "ID file database"
                    }
                },
                "required": ["file_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_file",
            "description": "Menghapus file cloud milik user (memerlukan konfirmasi user)",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_id": {
                        "type": "integer",
                        "description": "ID file database"
                    }
                },
                "required": ["file_id"]
            }
        }
    }
]


class KiroAI:
    """Client untuk AI assistant CloudMind via 9router dengan tool support"""
    
    def __init__(self):
        self.api_key = os.getenv('NINE_ROUTER_API_KEY')
        self.base_url = os.getenv('NINE_ROUTER_BASE_URL', 'http://localhost:20128/v1')
        self.model = os.getenv('NINE_ROUTER_MODEL', 'CloudMind')
        
        if not self.api_key:
            raise ValueError("NINE_ROUTER_API_KEY tidak ditemukan di .env")
    
    def chat_with_tools(self, messages: list, max_tokens: int = 1000) -> dict:
        """
        Chat dengan AI dan tool support.
        Return: {
            'content': str,
            'tool_calls': [{
                'id': str,
                'function': {
                    'name': str,
                    'arguments': dict
                }
            }] atau []
        }
        """
        url = f"{self.base_url}/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": messages,
            "tools": CLOUDMIND_TOOLS,
            "tool_choice": "auto",
            "max_tokens": max(1000, max_tokens),
            "temperature": 0.7,
            "stream": False
        }
        
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            
            try:
                data = response.json()
            except ValueError:
                preview = response.text[:300] if response.text else "empty response"
                return {
                    'content': f"❌ Error AI: response bukan JSON. Status {response.status_code}.",
                    'tool_calls': []
                }
            
            # Extract response
            choice = data['choices'][0]
            msg = choice['message']
            
            content = msg.get('content', '')
            tool_calls = []
            
            # Parse tool calls jika ada
            if 'tool_calls' in msg:
                for tc in msg['tool_calls']:
                    tool_calls.append({
                        'id': tc['id'],
                        'function': {
                            'name': tc['function']['name'],
                            'arguments': json.loads(tc['function']['arguments']) if isinstance(tc['function']['arguments'], str) else tc['function']['arguments']
                        }
                    })
            
            return {
                'content': content or '✅ Siap membantu.',
                'tool_calls': tool_calls
            }
        
        except requests.exceptions.RequestException as e:
            return {
                'content': f"❌ Error AI: {str(e)}",
                'tool_calls': []
            }
        except (KeyError, IndexError, TypeError) as e:
            return {
                'content': f"❌ Error AI: format response tidak sesuai: {str(e)}",
                'tool_calls': []
            }
    
    def chat(self, prompt: str, max_tokens: int = 500) -> str:
        """Simple chat tanpa tools"""
        url = f"{self.base_url}/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max(500, max_tokens),
            "temperature": 0.7,
            "stream": False
        }
        
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            return data['choices'][0]['message']['content'] or "AI tidak memberikan respons."
        except Exception as e:
            return f"Error AI: {str(e)}"
    
    def analyze_file_with_caption(self, file_path: str, file_type: str, filename: str, caption: str) -> str:
        """Kirim gambar ke model vision bersama caption user. File lain memakai teks."""
        instruction = (
            "Kamu CloudMind, asisten cloud pribadi. Jawab bahasa Indonesia. "
            "Analisis file yang user kirim dan jawab pertanyaan user berdasarkan isi file. "
            "Jangan meminta user upload ulang karena file sudah dilampirkan. "
            "Jika isi tidak terlihat atau jenis file bukan gambar, jelaskan batasannya dengan jujur.\n\n"
            f"Nama file: {filename}\nTipe: {file_type}\nPertanyaan user: {caption}"
        )

        if file_type != "photo":
            return self.chat(instruction, max_tokens=1000)

        try:
            mime_type = mimetypes.guess_type(filename)[0] or "image/jpeg"
            with open(file_path, "rb") as image_file:
                encoded_image = base64.b64encode(image_file.read()).decode("utf-8")

            messages = [{
                "role": "user",
                "content": [
                    {"type": "text", "text": instruction},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime_type};base64,{encoded_image}"},
                    },
                ],
            }]
            url = f"{self.base_url}/chat/completions"
            response = requests.post(
                url,
                json={"model": self.model, "messages": messages, "max_tokens": 1000, "temperature": 0.4, "stream": False},
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                timeout=60,
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"].get("content") or "AI tidak memberikan respons."
        except Exception as e:
            return f"Error analisis gambar: {str(e)}"

    def classify_file(self, filename: str, file_type: str) -> dict:
        """Klasifikasi file dan generate tags"""
        prompt = f"""Analisis file ini dan buat klasifikasi:

Nama file: {filename}
Tipe: {file_type}

Berikan response dalam format:
- Kategori: [kategori utama]
- Tags: [tag1, tag2, tag3]
- Deskripsi: [deskripsi singkat]

Response singkat, langsung ke poin."""

        response = self.chat(prompt, max_tokens=200)
        
        return {
            "filename": filename,
            "file_type": file_type,
            "ai_analysis": response
        }
    
    def analyze_image(self, filename: str, caption: str = "") -> dict:
        """Analisis gambar"""
        prompt = f"""Analisis gambar ini:

Nama file: {filename}
Caption: {caption if caption else "tidak ada"}

Buat analisis berdasarkan nama file dan context. Berikan:
- Kemungkinan isi gambar
- Tags yang sesuai
- Kategori

Response singkat."""

        response = self.chat(prompt, max_tokens=300)
        
        return {
            "filename": filename,
            "ai_analysis": response
        }
    
    def search_assistant(self, query: str) -> str:
        """Assistant untuk pencarian file"""
        prompt = f"""User mencari file dengan query: "{query}"

Bantu interpretasi query ini dan suggest filter/kategori yang relevan.
Response singkat dan actionable."""

        return self.chat(prompt, max_tokens=200)
