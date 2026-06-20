import os
import argparse
import sys
from pathlib import Path

# Add workspace root to sys.path if run directly
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from core.llm import generate_content_with_retry, get_api_key
from google import genai

def update_living_docs(target_dir=".", db_path="./project_vectors", docs_dir="./system_knowledge_base", proposed_dir="./.sdlc_flow/proposed"):
    print("\n📚 [BƯỚC 9 - DOCUMENTATION] Đang cập nhật tài liệu sống dựa trên thay đổi thực tế (Diff-Based)...")
    
    # 1. Đọc file changes.diff để xem thay đổi
    diff_path = os.path.join(proposed_dir, "changes.diff")
    diff_content = ""
    if os.path.exists(diff_path):
        try:
            with open(diff_path, "r", encoding="utf-8", errors="ignore") as f:
                diff_content = f.read()
        except Exception:
            pass
            
    if not diff_content:
        print("ℹ️ Không tìm thấy file changes.diff hoặc file trống. Tiến hành tạo Release Notes trống.")
        diff_content = "Không có thay đổi mã nguồn nào được ghi nhận."
        
    # 2. Gọi LLM để sinh tài liệu dạng Diff-Based (Cheap Task Routing)
    genai_client = genai.Client(api_key=get_api_key())
    
    prompt = f"""
    Bạn là một Living Documentation Agent.
    Nhiệm vụ của bạn là đọc file Git Diff dưới đây và tự động cập nhật tài liệu kiến trúc hệ thống (API Documentation, Release Notes, Architecture Change Log).
    
    MÃ NGUỒN THAY ĐỔI (GIT DIFF):
    {diff_content}
    
    YÊU CẦU OUTPUT (Trình bày bằng Markdown tiếng Việt chuyên nghiệp):
    1. **Nhật ký thay đổi kiến trúc (Architecture Change Log):** Ghi rõ file nào bị sửa, hàm nào bị sửa và lý do.
    2. **Đặc tả API cập nhật (API Documentation):** Nếu có API mới/sửa đổi. Nếu không đổi, ghi "Không ảnh hưởng tới API contract".
    3. **Release Notes (Bản tin phát hành):** Tóm tắt tính năng mới này cho người dùng cuối và các bộ phận vận hành.
    
    Lưu ý: 
    - Chỉ viết tài liệu dựa trên đúng thay đổi trong file diff. Không bịa thêm thông tin.
    - Tuyệt đối KHÔNG sử dụng nghệ thuật ASCII (như các ký tự ┌, ─, │) để vẽ biểu đồ. Nếu cần vẽ biểu đồ trực quan, BẮT BUỘC phải dùng code Mermaid.
    """
    
    os.makedirs(docs_dir, exist_ok=True)
    report_path = os.path.join(docs_dir, "8_Living_Docs_Update.md")
    
    try:
        response = generate_content_with_retry(genai_client, 
            model='gemini-2.5-flash',
            contents=prompt,
            task_type='cheap',
            task_name='Generate Diff-based Living Docs'
        )
        
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("# BÁO CÁO CẬP NHẬT TÀI LIỆU SỐNG (LIVING DOCUMENTATION UPDATE)\n\n")
            f.write(f"> **Trạng thái**: Đồng bộ thành công dựa trên Git Diff. (Token Optimized ✅)\n\n")
            f.write(response.text)
            
        print(f"✅ Đã cập nhật tài liệu sống thành công tại: {report_path}")
        return True
    except Exception as e:
        print(f"❌ Lỗi khi cập nhật tài liệu sống: {str(e)}")
        return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Step 9 - Documentation Agent")
    parser.add_argument("--target-dir", default=".", help="Target project folder")
    parser.add_argument("--db-path", default="./project_vectors", help="Path to ChromaDB")
    parser.add_argument("--docs-dir", default="./system_knowledge_base", help="Output docs directory")
    args = parser.parse_args()
    
    update_living_docs(target_dir=args.target_dir, db_path=args.db_path, docs_dir=args.docs_dir)
