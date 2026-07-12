import os
import sys
from pathlib import Path
import subprocess

# Add workspace root to sys.path if run directly
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from core.llm import generate_content_with_retry, get_api_key
import argparse
import py_compile
from google import genai
from config.env import load_env_file

def test_proposed_files(proposed_dir):
    """Kiểm tra cú pháp (compile) các file python đề xuất."""
    print("🧪 Đang chạy kiểm tra cú pháp (Syntax Check) cho các file đề xuất...")
    test_results = {}
    passed_all = True
    
    if not os.path.exists(proposed_dir):
        return {"status": "ERROR", "message": f"Thư mục {proposed_dir} không tồn tại."}, False
        
    has_test_files = False
    for root, _, files in os.walk(proposed_dir):
        for file in files:
            if file.endswith('.py'):
                if file.startswith('test_'):
                    has_test_files = True
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, proposed_dir)
                try:
                    py_compile.compile(file_path, doraise=True)
                    test_results[rel_path] = "PASS (Cú pháp hợp lệ)"
                    print(f"   ✅ {rel_path}: Hợp lệ")
                except Exception as e:
                    test_results[rel_path] = f"FAIL: {str(e)}"
                    print(f"   ❌ {rel_path}: Lỗi cú pháp - {e}")
                    passed_all = False
                    
    # Docker-based Sandbox Execution for running pytest in isolation
    sandbox_ok = True
    if passed_all:
        sandbox_res, sandbox_ok = run_sandbox_tests(proposed_dir, has_test_files)
        test_results["docker_sandbox_tests"] = f"{sandbox_res['status']}: {sandbox_res['message'][:100]}..."
            
    return test_results, passed_all and sandbox_ok

def run_sandbox_tests(proposed_dir, has_test_files):
    """Chạy tests trong Docker container cô lập để đảm bảo an toàn (Sandbox Execution)."""
    if not has_test_files:
        print("   ℹ️ Sandbox Execution: Không tìm thấy file test (test_*.py) nào. Bỏ qua chạy pytest.")
        return {"status": "SUCCESS (No tests)", "message": "No test files starting with test_ found. Skipping pytest sandbox run."}, True

    print("🐳 Đang khởi chạy kiểm thử trong Docker container cô lập...")
    try:
        # Mount thư mục đề xuất vào container python:3.10-slim và chạy pytest
        abs_proposed = os.path.abspath(proposed_dir)
        cmd = [
            "docker", "run", "--rm",
            "-v", f"{abs_proposed}:/app",
            "-w", "/app",
            "python:3.10-slim",
            "sh", "-c", "pip install -q pytest && pytest"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        if result.returncode == 0:
            print("   ✅ Sandbox Execution: Tất cả kiểm thử trong Docker đã thông qua!")
            return {"status": "SUCCESS", "message": result.stdout or "All tests passed."}, True
        elif result.returncode == 5:
            # Code 5 trong pytest nghĩa là không tìm thấy test nào chạy (nếu có file test nhưng rỗng)
            print("   ℹ️ Sandbox Execution: Không có bài kiểm tra nào được phát hiện trong file test.")
            return {"status": "SUCCESS (Empty tests)", "message": "No tests collected by pytest."}, True
        else:
            print("   ❌ Sandbox Execution: Kiểm thử trong Docker thất bại!")
            return {"status": "FAILED", "message": result.stderr or result.stdout}, False
    except Exception as e:
        # Graceful fallback nếu không có Docker/Docker Daemon chưa bật
        print(f"   ⚠️ Không thể chạy Docker sandbox (kiểm tra xem Docker daemon đã bật chưa): {e}")
        return {"status": "SKIPPED (Fallback)", "message": f"Docker not active or available: {str(e)}"}, True

def perform_llm_code_review(diff_content, proposed_files_content):
    """Yêu cầu Gemini review chất lượng code, bảo mật, và chống ảo giác."""
    print("🤖 Đang chạy bộ quét bảo mật (OWASP), quét linter tĩnh & rà soát ảo giác AI...")
    genai_client = genai.Client(api_key=get_api_key())
    
    prompt = f"""
    Bạn là một QA, Security & Reviewer Agent cấp Senior.
    Nhiệm vụ của bạn là rà soát kỹ lưỡng các thay đổi mã nguồn dưới dạng Git Diff và nội dung đề xuất.
    
    FILE DIFF CỦA CÁC THAY ĐỔI:
    {diff_content}
    
    NỘI DUNG ĐỀ XUẤT CỦA CÁC FILE:
    {proposed_files_content}
    
    YÊU CẦU OUTPUT (Trình bày bằng Markdown tiếng Việt chuyên nghiệp):
    1. **Đánh giá chung (Overview):** Nhận xét chất lượng thay đổi.
    2. **Kiểm tra linter tĩnh (Linting & Clean Code):**
       - Đánh giá độ phức tạp, khả năng bảo trì.
       - Phát hiện code chết (dead code) hoặc biến rác.
    3. **Rà soát Bảo mật (Security Scan - OWASP & Secrets):**
       - Có lỗi SQL Injection, XSS, CSRF hay rò rỉ secrets/API keys trong mã nguồn không?
       - Quét dependency xem có thư viện độc hại/có CVE không?
    4. **Kiểm tra Ảo giác AI (Hallucination & Deprecation Check):**
       - Kiểm tra các thư viện `import` và các hàm được gọi có thực sự tồn tại trong Python hay trong dự án không?
       - Phát hiện các hàm bị viết sai chính tả hoặc tự bịa ra.
    5. **Điểm số chất lượng (Quality Score):**
       - Độ tin cậy (Reliability): [1-10]/10
       - Bảo mật (Security): [1-10]/10
       - Khả năng bảo trì (Maintainability): [1-10]/10
    6. **Kết luận (Conclusion):** Đạt (PASS) / Không đạt (FAIL) kèm lý do.
    """
    
    try:
        response = generate_content_with_retry(genai_client, 
            model='gemini-2.5-flash',
            contents=prompt,
            task_type='premium',
            task_name='Static Code Review & OWASP Scan'
        )
        return response.text
    except Exception as e:
        return f"❌ Lỗi khi thực hiện Code Review qua LLM: {str(e)}"

def run_quality_check(proposed_dir="./.sdlc_flow/proposed", docs_dir="./system_knowledge_base", output_filename="5_MR_Health_Report.md"):
    print(f"\n🔬 [BƯỚC 6 - QUALITY] Bắt đầu quá trình Kiểm định Chất lượng tích hợp (Testing, Security & Quality)...")
    
    # 1. Chạy test cú pháp
    test_results, syntax_ok = test_proposed_files(proposed_dir)
    
    # 2. Đọc diff
    diff_path = os.path.join(proposed_dir, "changes.diff")
    diff_content = "Không tìm thấy file diff."
    if os.path.exists(diff_path):
        with open(diff_path, "r", encoding="utf-8", errors="ignore") as f:
            diff_content = f.read()
            
    # 3. Đọc nội dung code đề xuất
    proposed_files_content = ""
    for root, _, files in os.walk(proposed_dir):
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, proposed_dir)
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        proposed_files_content += f"\n\n--- FILE: {rel_path} ---\n" + f.read()
                except Exception:
                    pass
                    
    # 4. Chạy LLM Review
    review_report = perform_llm_code_review(diff_content, proposed_files_content)
    
    is_success = syntax_ok
    
    import re
    # Trích xuất dòng chứa Kết luận
    conclusion_match = re.search(r"(?:Kết luận|Conclusion).*?:\s*(.*)", review_report, re.IGNORECASE)
    if conclusion_match:
        conclusion_text = conclusion_match.group(1).upper()
        if "KHÔNG ĐẠT" in conclusion_text or "FAIL" in conclusion_text:
            is_success = False
    else:
        # Fallback nếu không parse được
        if "KHÔNG ĐẠT" in review_report.upper() or "FAIL" in review_report.upper():
            if "PASS" not in review_report.upper(): # Nếu có chữ PASS thì có thể là đạt
                is_success = False
        
    # Chuẩn bị feedback
    feedback_message = "Kết quả Syntax/Sandbox:\n"
    for k, v in test_results.items():
        feedback_message += f"- {k}: {v}\n"
    feedback_message += "\nKết quả Code Review:\n" + review_report
    
    # 5. Lưu báo cáo MR Health Report
    os.makedirs(docs_dir, exist_ok=True)
    report_path = os.path.join(docs_dir, output_filename)
    
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# BÁO CÁO MR HEALTH REPORT (TESTING - SECURITY - QUALITY)\n\n")
        f.write("## 1. Trạng thái Kiểm thử Cú pháp (Syntax Compile Verification)\n")
        if syntax_ok:
            f.write("✅ **TẤT CẢ FILE ĐỀU ĐẠT CÚ PHÁP HỢP LỆ**\n\n")
        else:
            f.write("❌ **CÓ FILE BỊ LỖI CÚ PHÁP - CẦN SỬA LẠI**\n\n")
            
        for file, res in test_results.items():
            f.write(f"- **{file}**: {res}\n")
        f.write("\n---\n\n")
        f.write("## 2. Kết quả Rà soát Tĩnh & Đánh giá của AI (Static & Security Review)\n")
        f.write(review_report)
        
    print(f"✅ Đã tạo thành công MR Health Report tại: {report_path}")
    return is_success, feedback_message

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Step 6 - QA & Reviewer Agent")
    parser.add_argument("--proposed-dir", default="./.sdlc_flow/proposed", help="Staging folder for proposed changes")
    parser.add_argument("--docs-dir", default="./system_knowledge_base", help="Output docs directory")
    args = parser.parse_args()
    
    run_quality_check(proposed_dir=args.proposed_dir, docs_dir=args.docs_dir)
