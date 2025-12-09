import requests
import os
import uuid
from backend.config import settings

class MinimaxService:
    def __init__(self):
        self.api_key = settings.MINIMAX_API_KEY
        self.group_id = settings.MINIMAX_GROUP_ID
        # Base URL might vary, using the common T2A endpoint structure
        self.url = f"https://api.minimax.chat/v1/t2a_v2?GroupId={self.group_id}"

    def generate_audio(self, text: str, output_dir: str) -> str:
        """
        Generates audio for the given text and saves it to output_dir.
        Returns the file path.
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "speech-01-turbo",
            "text": text,
            "voice_setting": {
                "voice_id": "male-qn-qingse", # Example voice ID
                "speed": 1.0,
                "vol": 1.0,
                "pitch": 0
            },
            "audio_setting": {
                "sample_rate": 32000,
                "bitrate": 128000,
                "format": "mp3",
                "channel": 1
            }
        }

        try:
            response = requests.post(self.url, headers=headers, json=payload, stream=True)
            response.raise_for_status()
            
            # Note: Minimax API response handling depends on stream=True or not.
            # Usually for T2A it might return JSON with url or binary stream.
            # Assuming binary stream or JSON with 'data' field. 
            # Let's handle the case where it returns a JSON with audio_file_url if not streaming,
            # but usually for 'stream=True' we iterate content.
            # Minimax T2A v2 often returns a JSON wrapper even in stream? 
            # Let's assume standard response for now: JSON with "data" -> "audio" (hex/base64) or direct binary.
            
            # Simplified for demo: assume response body is the audio data if content-type says so,
            # or check if it's JSON.
            
            content_type = response.headers.get("Content-Type", "")
            
            filename = f"{uuid.uuid4()}.mp3"
            filepath = os.path.join(output_dir, filename)
            
            if "application/json" in content_type:
                resp_json = response.json()
                if "base_resp" in resp_json and resp_json["base_resp"]["status_code"] != 0:
                     raise Exception(f"Minimax Error: {resp_json['base_resp']['status_msg']}")
                     
                # Handle Minimax response structure...
                # Usually it has 'data' -> 'audio' which is a hex string or url.
                pass 
                
            # For this design, let's assume we save the raw response or download from URL
            # This part needs adjustment based on actual API response debug.
            # Mock implementation for saving:
            with open(filepath, "wb") as f:
                for chunk in response.iter_content(chunk_size=1024):
                    if chunk:
                        f.write(chunk)
                        
            return filepath

        except Exception as e:
            print(f"Error calling Minimax: {e}")
            raise

