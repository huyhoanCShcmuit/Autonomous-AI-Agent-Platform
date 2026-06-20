import json
import os
from google import genai

from core.llm import generate_content_with_retry, get_api_key


def generate_directory_tree(startpath, max_depth=3):
    tree = []
    ignored_dirs = {".git", "node_modules", ".next", "venv", "__pycache__", ".sdlc_flow", "project_vectors", "dist", "build"}

    def walk(directory, depth):
        if depth > max_depth:
            return
        try:
            names = os.listdir(directory)
        except Exception:
            return

        dirs = []
        files = []
        for name in names:
            path = os.path.join(directory, name)
            if os.path.isdir(path):
                if name not in ignored_dirs:
                    dirs.append(name)
            else:
                files.append(name)

        dirs.sort()
        files.sort()

        for name in dirs:
            tree.append("  " * depth + "📁 " + name + "/")
            walk(os.path.join(directory, name), depth + 1)
        for name in files:
            tree.append("  " * depth + "📄 " + name)

    tree.append("📁 " + os.path.basename(startpath) + "/")
    walk(startpath, 1)
    return "\n".join(tree)


def get_project_stats(startpath):
    ignored_dirs = {".git", "node_modules", ".next", "venv", "__pycache__", ".sdlc_flow", "project_vectors", "dist", "build"}
    total_files = 0
    total_size = 0
    file_types = {}

    if os.path.exists(startpath):
        for root, dirs, files in os.walk(startpath):
            dirs[:] = [d for d in dirs if d not in ignored_dirs]
            for file_name in files:
                total_files += 1
                path = os.path.join(root, file_name)
                try:
                    total_size += os.path.getsize(path)
                    ext = os.path.splitext(file_name)[1].lower()
                    if ext:
                        file_types[ext] = file_types.get(ext, 0) + 1
                except Exception:
                    pass
    return total_files, total_size, file_types


def get_project_readme(startpath):
    readme_names = ["README.md", "README.txt", "readme.md", "readme.txt"]
    for name in readme_names:
        path = os.path.join(startpath, name)
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as file:
                    return file.read()
            except Exception:
                pass
    return None


def get_project_package_json(startpath):
    path = os.path.join(startpath, "package.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as file:
                return json.load(file)
        except Exception:
            pass
    return None


def generate_ai_project_description_local(proj_path):
    total_files, _total_size, _ = get_project_stats(proj_path)
    tree_str = generate_directory_tree(proj_path, max_depth=2)
    proj_name = os.path.basename(proj_path)

    prompt = f"""
    Bạn là một trợ lý AI phân tích dự án. Dưới đây là thông tin và cấu trúc thư mục của một dự án phần mềm:
    
    - Tên thư mục dự án: {proj_name}
    - Số lượng tệp: {total_files}
    
    CẤU TRÚC THƯ MỤC:
    {tree_str}
    
    Nhiệm vụ: Hãy viết một đoạn mô tả cực kỳ ngắn gọn (2-3 câu bằng tiếng Việt) giới thiệu xem dự án này làm gì, sử dụng công nghệ gì (dựa vào cấu trúc thư mục).
    Trả lời súc tích, chuyên nghiệp. Không thêm các lời chào hỏi hay diễn giải dài dòng.
    """

    try:
        api_key = get_api_key()
        genai_client = genai.Client(api_key=api_key)
        response = generate_content_with_retry(
            genai_client,
            contents=prompt,
            task_name="Generate Project Description On-Demand",
            task_type="cheap",
        )
        return response.text.strip()
    except Exception as exc:
        return f"Không thể tạo mô tả tự động bằng AI: {str(exc)}"
