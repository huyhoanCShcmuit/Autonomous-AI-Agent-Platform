import concurrent.futures
import os

from agents.coder_pipeline.apply_changes import persist_proposed_file
from agents.coder_pipeline.generator import code_file_changes
from agents.coder_pipeline.planner import extract_files_to_modify


def run_coding(design_path="./system_knowledge_base/3_Architecture_Design.md", output_dir="./.sdlc_flow/proposed", target_project_path=".", feedback=""):
    print("\n🚀 [BƯỚC 4] Bắt đầu quá trình Lập trình Tự động (AI Coding)...")
    if not os.path.exists(design_path):
        print(f"❌ Lỗi: Không tìm thấy tài liệu thiết kế tại {design_path}")
        return False

    with open(design_path, "r", encoding="utf-8", errors="ignore") as file:
        design_content = file.read()

    files_to_modify = extract_files_to_modify(design_content) or ["gemini_rag_agent.py"]
    os.makedirs(output_dir, exist_ok=True)
    diffs = []

    def process_single_file(file_path):
        new_code = code_file_changes(file_path, design_content, target_project_path, feedback)
        if new_code is None:
            return None
        return persist_proposed_file(output_dir, file_path, new_code, target_project_path)

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(process_single_file, file_path) for file_path in files_to_modify]
        for future in concurrent.futures.as_completed(futures):
            file_diff = future.result()
            if file_diff:
                diffs.extend(file_diff)

    with open(os.path.join(output_dir, "changes.diff"), "w", encoding="utf-8") as file:
        file.write("".join(diffs))
    return True
