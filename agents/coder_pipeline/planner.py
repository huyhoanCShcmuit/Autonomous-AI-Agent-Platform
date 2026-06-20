import re

from google import genai

from core.llm import generate_content_with_retry, get_api_key


def extract_files_to_modify(design_content):
    genai_client = genai.Client(api_key=get_api_key())
    prompt = f"""
    Dựa vào tài liệu thiết kế kiến trúc (Architecture Design) dưới đây, hãy liệt kê danh sách các đường dẫn file (relative path) cần được tạo mới hoặc chỉnh sửa.
    {design_content}
    Chỉ trả về danh sách file, mỗi dòng một file.
    """
    try:
        response = generate_content_with_retry(genai_client, model="gemini-2.5-flash", contents=prompt)
        files = [f.strip() for f in response.text.strip().split("\n") if f.strip()]
        cleaned = []
        for file_name in files:
            file_name = re.sub(r"^[-*#`\s]+", "", file_name)
            file_name = re.sub(r"[`\s]+$", "", file_name)
            if file_name and any(file_name.endswith(ext) for ext in [".py", ".js", ".json", ".md"]):
                cleaned.append(file_name)
        return cleaned
    except Exception:
        return []
