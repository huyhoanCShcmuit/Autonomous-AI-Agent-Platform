import os
import re

from google import genai

from agents.coder_pipeline.file_locator import find_file_in_paths
from core.llm import generate_content_with_retry, get_api_key


def code_file_changes(file_path, design_content, target_project_path=".", feedback=""):
    _project_root, full_path = find_file_in_paths(file_path, target_project_path)
    original_content = ""
    is_new = True
    if os.path.exists(full_path):
        is_new = False
        with open(full_path, "r", encoding="utf-8", errors="ignore") as file:
            original_content = file.read()

    genai_client = genai.Client(api_key=get_api_key())
    status_msg = "Đây là file mới hoàn toàn." if is_new else "Nội dung file hiện tại như sau:"
    feedback_msg = f"\nPHẢN HỒI TỪ KIỂM THỬ:\n{feedback}\n" if feedback else ""
    prompt = f"""
    Bạn là Coder Agent. Chỉnh sửa/tạo file `{file_path}` theo thiết kế.
    {feedback_msg}
    THIẾT KẾ:
    {design_content}
    TRẠNG THÁI FILE: {status_msg}
    {original_content if not is_new else ""}
    Chỉ trả về code trong khối markdown.
    """
    response = generate_content_with_retry(genai_client, model="gemini-2.5-flash", contents=prompt)
    content = response.text
    code_blocks = re.findall(r"```(?:\w+)?\n(.*?)\n```", content, re.DOTALL)
    if code_blocks:
        return code_blocks[0]
    return content.replace("```python", "").replace("```", "").strip()
