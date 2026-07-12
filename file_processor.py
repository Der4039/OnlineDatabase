import os
import json
import re
import requests
from PIL import Image
import easyocr
import pdfplumber
import docx
import io

# 初始化 OCR（支持中文和英文）
reader = easyocr.Reader(['ch_sim', 'en'], gpu=False)

# DeepSeek 配置 - 从环境变量获取 API Key
DEEPSEEK_API_KEY = os.environ.get('DeepSeekAPIKey')
if not DEEPSEEK_API_KEY:
    raise RuntimeError("环境变量 DeepSeekAPIKey 未设置，请在终端 export DeepSeekAPIKey=your_key")
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"   # 通用 URL，若为 flash 版本可能相同，可自行调整

def parse_text_to_key_values(text: str) -> list:
    """
    调用 DeepSeek API，自动修正 OCR 错误并提取键值对。
    返回修正后的键值对列表。
    """
    prompt = f"""
你是一个数据提取和修正助手。从以下 OCR 识别的文本中提取键值对，并自动修正其中的错误（例如错别字、漏字、多余空格、数字识别错误等）。
然后以 JSON 数组格式返回修正后的键值对，每个元素包含 "key" 和 "value" 字段。
如果文本中没有键值对，返回空数组 []。
只输出 JSON 数组，不要包含任何其他文字或解释。

文本内容：
{text[:2000]}
"""
    # 调用 DeepSeek API（代码与之前相同）
    headers = {
        'Authorization': f'Bearer {DEEPSEEK_API_KEY}',
        'Content-Type': 'application/json'
    }
    payload = {
        'model': 'deepseek-chat',
        'messages': [{'role': 'user', 'content': prompt}],
        'temperature': 0.3,
        'max_tokens': 2000
    }
    try:
        resp = requests.post(DEEPSEEK_API_URL, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        result = resp.json()
        ai_text = result['choices'][0]['message']['content']
    except Exception as e:
        raise Exception(f"DeepSeek API 调用失败: {str(e)}")

    # 提取 JSON（兼容 markdown 代码块等）
    import re
    json_str = None
    match = re.search(r'```(?:json)?\s*\n(.*?)\n```', ai_text, re.DOTALL)
    if match:
        json_str = match.group(1)
    else:
        json_str = ai_text.strip()
        # 尝试截取方括号内的内容
        if not (json_str.startswith('[') or json_str.startswith('{')):
            bracket_match = re.search(r'(\[.*\])', ai_text, re.DOTALL)
            if bracket_match:
                json_str = bracket_match.group(1)
            else:
                bracket_match = re.search(r'(\{.*\})', ai_text, re.DOTALL)
                if bracket_match:
                    json_str = bracket_match.group(1)
    if not json_str:
        raise Exception("无法从 AI 响应中提取 JSON 内容")
    try:
        data_list = json.loads(json_str)
    except json.JSONDecodeError as e:
        raise Exception(f"JSON 解析失败: {e}\n内容片段: {json_str[:200]}")
    if not isinstance(data_list, list):
        data_list = [data_list]
    return data_list

def add_key_values_to_db(db_name: str, key_value_list: list, progress_callback=None) -> tuple:
    """
    批量添加，每添加一条调用一次 progress_callback(当前条数, 总数)
    """
    from ele_add import ElementAdd
    total = len(key_value_list)
    added = 0
    errors = []
    for idx, item in enumerate(key_value_list):
        key = item.get('key')
        value = item.get('value')
        if not key or value is None:
            continue
        try:
            ElementAdd(db_name, {key: value})
            added += 1
        except Exception as e:
            errors.append(f"{key}: {str(e)}")
        if progress_callback:
            progress_callback(idx + 1, total)
    return added, errors

def extract_text_from_bytes(file_bytes: bytes, filename: str) -> str:
    """
    从文件字节流中提取文字，支持图片、PDF、Word。
    """
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    text = ''
    if ext in ('png', 'jpg', 'jpeg', 'bmp', 'tiff'):
        # 图片 OCR
     # EasyOCR 可以直接接受图片的字节数据
        result = reader.readtext(file_bytes, detail=0)
        text = ' '.join(result)
    elif ext == 'pdf':
        # PDF 文字提取
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + '\n'
    elif ext in ('doc', 'docx'):
        # Word 文档
        doc = docx.Document(io.BytesIO(file_bytes))
        for para in doc.paragraphs:
            text += para.text + '\n'
    else:
        raise ValueError(f"不支持的文件类型: {ext}")
    return text.strip()