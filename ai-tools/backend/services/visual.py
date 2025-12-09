import requests
import os
import uuid
import time
import base64
import json
import datetime
import hashlib
import hmac
from backend.config import settings

class JimengService:
    def __init__(self):
        self.access_key = settings.JIMENG_ACCESS_KEY
        self.secret_key = settings.JIMENG_SECRET_KEY
        
        if not self.access_key or not self.secret_key:
            raise ValueError("Both JIMENG_ACCESS_KEY and JIMENG_SECRET_KEY are required")
        
        self.base_url = "https://visual.volcengineapi.com"
        self.host = "visual.volcengineapi.com"
        self.region = "cn-north-1"
        self.service = "cv"
        self.req_key = "jimeng_t2i_v40"
    
    def _sign(self, key, msg):
        """HMAC签名"""
        return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()
    
    def _get_signature_key(self, key, date_stamp, region_name, service_name):
        """生成签名密钥"""
        k_date = self._sign(key.encode('utf-8'), date_stamp)
        k_region = self._sign(k_date, region_name)
        k_service = self._sign(k_region, service_name)
        k_signing = self._sign(k_service, 'request')
        return k_signing
    
    def _format_query(self, parameters):
        """格式化Query参数"""
        request_parameters = ''
        for key in sorted(parameters):
            request_parameters += key + '=' + parameters[key] + '&'
        return request_parameters[:-1]
    
    def _sign_v4_request(self, query_params: dict, body_params: dict) -> dict:
        """生成V4签名请求头"""
        method = 'POST'
        canonical_uri = '/'
        canonical_querystring = self._format_query(query_params)
        
        t = datetime.datetime.utcnow()
        current_date = t.strftime('%Y%m%dT%H%M%SZ')
        datestamp = t.strftime('%Y%m%d')
        
        signed_headers = 'content-type;host;x-content-sha256;x-date'
        formatted_body = json.dumps(body_params, ensure_ascii=False)
        payload_hash = hashlib.sha256(formatted_body.encode('utf-8')).hexdigest()
        content_type = 'application/json'
        
        canonical_headers = f'content-type:{content_type}\nhost:{self.host}\nx-content-sha256:{payload_hash}\nx-date:{current_date}\n'
        canonical_request = f'{method}\n{canonical_uri}\n{canonical_querystring}\n{canonical_headers}\n{signed_headers}\n{payload_hash}'
        
        algorithm = 'HMAC-SHA256'
        credential_scope = f'{datestamp}/{self.region}/{self.service}/request'
        string_to_sign = f'{algorithm}\n{current_date}\n{credential_scope}\n{hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()}'
        
        signing_key = self._get_signature_key(self.secret_key, datestamp, self.region, self.service)
        signature = hmac.new(signing_key, string_to_sign.encode('utf-8'), hashlib.sha256).hexdigest()
        
        authorization_header = f'{algorithm} Credential={self.access_key}/{credential_scope}, SignedHeaders={signed_headers}, Signature={signature}'
        
        headers = {
            'X-Date': current_date,
            'Authorization': authorization_header,
            'X-Content-Sha256': payload_hash,
            'Content-Type': content_type
        }
        
        return headers, formatted_body
    
    def _submit_task(self, prompt: str, width: int = 1920, height: int = 1080) -> str:
        """提交生成任务，返回task_id"""
        query_params = {
            'Action': 'CVSync2AsyncSubmitTask',
            'Version': '2022-08-31',
        }
        
        body_params = {
            "req_key": self.req_key,
            "prompt": prompt,
            "width": width,
            "height": height,
            "force_single": True
        }
        
        headers, body = self._sign_v4_request(query_params, body_params)
        url = f"{self.base_url}?{self._format_query(query_params)}"
        
        response = requests.post(url, headers=headers, data=body.encode('utf-8'), timeout=30)
        response.raise_for_status()
        
        result = response.json()
        
        if result.get("code") != 10000:
            raise Exception(f"Submit task failed: {result.get('message', 'Unknown error')}, code: {result.get('code')}")
        
        task_id = result["data"]["task_id"]
        return task_id
    
    def _query_task(self, task_id: str) -> dict:
        """查询任务状态，返回任务结果"""
        query_params = {
            'Action': 'CVSync2AsyncGetResult',
            'Version': '2022-08-31',
        }
        
        req_json = json.dumps({"return_url": True}, ensure_ascii=False)
        body_params = {
            "req_key": self.req_key,
            "task_id": task_id,
            "req_json": req_json
        }
        
        headers, body = self._sign_v4_request(query_params, body_params)
        url = f"{self.base_url}?{self._format_query(query_params)}"
        
        response = requests.post(url, headers=headers, data=body.encode('utf-8'), timeout=30)
        response.raise_for_status()
        
        result = response.json()
        
        if result.get("code") != 10000:
            raise Exception(f"Query task failed: {result.get('message', 'Unknown error')}, code: {result.get('code')}")
        
        return result["data"]
    
    def generate_image(self, prompt: str, output_dir: str) -> str:
        """Generates an image using 即梦 (Jimeng) API via 火山引擎."""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                # 1. 提交任务
                task_id = self._submit_task(prompt, width=1920, height=1080)
                
                # 2. 轮询查询任务状态
                max_polls = 60
                poll_interval = 3
                
                for poll_count in range(max_polls):
                    time.sleep(poll_interval)
                    data = self._query_task(task_id)
                    status = data.get("status")
                    
                    if status == "done":
                        image_urls = data.get("image_urls", [])
                        binary_data_base64 = data.get("binary_data_base64", [])
                        
                        image_data = None
                        if image_urls and len(image_urls) > 0:
                            img_response = requests.get(image_urls[0], timeout=60)
                            img_response.raise_for_status()
                            image_data = img_response.content
                        elif binary_data_base64 and len(binary_data_base64) > 0:
                            image_data = base64.b64decode(binary_data_base64[0])
                        
                        if image_data:
                            filename = f"{uuid.uuid4()}.jpg"
                            filepath = os.path.join(output_dir, filename)
                            with open(filepath, "wb") as f:
                                f.write(image_data)
                            
                            if os.path.getsize(filepath) > 1000:
                                return filepath
                            else:
                                raise Exception("Downloaded image too small")
                        else:
                            raise Exception("No image data in response")
                    
                    elif status in ["not_found", "expired"]:
                        raise Exception(f"Task {status}")
                
                raise Exception("Task polling timeout")
                
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(5)
                else:
                    print(f"Jimeng API failed after {max_retries} attempts: {e}")
        
        return self._generate_mock(prompt, output_dir)

    def _generate_mock(self, prompt: str, output_dir: str) -> str:
        filename = f"{uuid.uuid4()}.png"
        filepath = os.path.join(output_dir, filename)
        from PIL import Image, ImageDraw
        img = Image.new('RGB', (1920, 1080), color = (73, 109, 137))
        d = ImageDraw.Draw(img)
        d.text((50,50), f"Gen Failed: {prompt[:20]}", fill=(255,255,0))
        img.save(filepath)
        return filepath
