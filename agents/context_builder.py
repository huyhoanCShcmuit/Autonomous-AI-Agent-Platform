import os
import re
import sys
import json
import argparse
import chromadb
from pathlib import Path

# Add workspace root to sys.path if run directly
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from core.llm import generate_content_with_retry, get_api_key
from google import genai

def extract_dependencies(file_path):
    """Parses Python file imports to find local dependencies."""
    dependencies = []
    if not os.path.exists(file_path):
        return dependencies
        
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if line.startswith("import ") or line.startswith("from "):
                    parts = line.split()
                    if len(parts) >= 2:
                        dep = parts[1].split(".")[0]
                        if dep not in ["os", "sys", "time", "json", "re", "shutil", "argparse", "traceback", "requests"]:
                            dependencies.append(dep)
    except Exception:
        pass
    return list(set(dependencies))

def build_context(user_request, db_path="./project_vectors", docs_dir="./system_knowledge_base", n_results=5):
    print(f"\n🔍 [BƯỚC 1 - CONTEXT BUILDER] Đang trích xuất ngữ cảnh liên quan cho yêu cầu: '{user_request}'...")
    os.makedirs(docs_dir, exist_ok=True)
    
    # 1. Semantic Search in Vector DB (Digital Twin)
    client = chromadb.PersistentClient(path=db_path)
    collection = client.get_collection(name="sdlc_code_base")
    
    results = collection.query(
        query_texts=[user_request],
        n_results=n_results
    )
    
    matched_files = []
    if results['documents'] and results['documents'][0]:
        for doc in results['documents'][0]:
            # Extract file name from header: ========== FILE: path ==========
            match = re.search(r'={5,}\s*FILE:\s*([^\s=]+)\s*={5,}', doc)
            if match:
                file_path = match.group(1)
                # Keep relative path or filename
                rel_path = os.path.basename(file_path)
                if rel_path not in matched_files:
                    matched_files.append(rel_path)
                    
    if not matched_files:
        # Fallback to defaults if no vectors found
        matched_files = ["app_dashboard.py", "core/orchestrator.py"]
        
    # 2. Dependency Analysis
    all_dependencies = []
    for f in matched_files:
        # Search for file locally to parse imports
        for root, _, files in os.walk("."):
            if "venv" in root or ".git" in root or "__pycache__" in root:
                continue
            if f in files:
                deps = extract_dependencies(os.path.join(root, f))
                all_dependencies.extend(deps)
                
    all_dependencies = list(set(all_dependencies))
    
    # 3. Call LLM to refine the context package (Cheap Task Routing)
    api_key = get_api_key()
    genai_client = genai.Client(api_key=api_key)
    
    prompt = f"""
    Bạn là một Context Builder Agent.
    Nhiệm vụ của bạn là tối ưu hóa ngữ cảnh (Token Optimization) cho yêu cầu thay đổi: "{user_request}"
    Dựa trên các file trùng khớp ngữ nghĩa sơ bộ: {matched_files} và thư viện liên quan: {all_dependencies}.
    
    Hãy xuất ra danh sách các file mã nguồn, API, và Database Tables chính xác cần tập trung sửa đổi.
    
    YÊU CẦU ĐẦU RA (Định dạng JSON thuần túy, không có thẻ markdown ```json hay giải thích):
    {{
        "files": ["tên_file_1.py", "tên_file_2.py"],
        "apis": ["/api/route1", "/api/route2"],
        "tables": ["table_users", "table_logs"],
        "dependencies": ["tên_thư_viện_1", "tên_thư_viện_2"],
        "estimated_tokens": 15000
    }}
    """
    
    context_data = {
        "files": matched_files,
        "apis": [],
        "tables": [],
        "dependencies": all_dependencies,
        "estimated_tokens": len(matched_files) * 2000
    }
    
    try:
        response = generate_content_with_retry(
            genai_client,
            model="gemini-1.5-flash",
            contents=prompt,
            task_type="cheap",
            task_name="Context Builder refinement"
        )
        
        # Parse JSON from response
        clean_text = response.text.replace("```json", "").replace("```", "").strip()
        context_data = json.loads(clean_text)
    except Exception as e:
        print(f"⚠️ Không thể tối ưu hóa qua LLM: {e}. Sử dụng dữ liệu trích xuất tĩnh.")
        
    # Write JSON context data
    json_path = os.path.join(docs_dir, "context.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(context_data, f, indent=2, ensure_ascii=False)
        
    # Write Markdown version for user display (Gate A)
    md_path = os.path.join(docs_dir, "context.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# BÁO CÁO NGỮ CẢNH CỦA TÍNH NĂNG (CONTEXT BUILDING REPORT)\n\n")
        f.write("> **Mục tiêu**: Hạn chế số lượng Token đưa vào AI. Chỉ tập trung vào các file cần thiết nhất.\n\n")
        f.write("### 📂 Các file mã nguồn cần tập trung:\n")
        for file in context_data.get("files", []):
            f.write(f"- `{file}`\n")
        f.write("\n### 🔗 Các API bị ảnh hưởng:\n")
        for api in context_data.get("apis", []):
            f.write(f"- `{api}`\n")
        f.write("\n### 🗄️ Các bảng Database liên quan:\n")
        for table in context_data.get("tables", []):
            f.write(f"- `{table}`\n")
        f.write("\n### 📦 Thư viện phụ thuộc:\n")
        for dep in context_data.get("dependencies", []):
            f.write(f"- `{dep}`\n")
        f.write(f"\n\n**Ước tính Token sử dụng:** ~`{context_data.get('estimated_tokens', 10000)}` tokens (Tối ưu hóa thành công ✅)\n")
        
    print(f"✅ Đã tạo thành công ngữ cảnh tính năng: {json_path}")
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Step 1.5 - Context Builder")
    parser.add_argument("request", help="Raw feature request")
    parser.add_argument("--db-path", default="./project_vectors", help="Path to DB")
    parser.add_argument("--docs-dir", default="./system_knowledge_base", help="Output docs folder")
    args = parser.parse_args()
    
    build_context(user_request=args.request, db_path=args.db_path, docs_dir=args.docs_dir)
