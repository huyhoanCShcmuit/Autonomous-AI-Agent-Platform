import os
import sys
from pathlib import Path

# Add workspace root to sys.path if run directly
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from core.llm import generate_content_with_retry, get_api_key
import argparse
from google import genai
from config.env import load_env_file


def analyze_requirement(user_request, docs_dir="./system_knowledge_base", output_filename="1_Requirement_BRD.md"):
    print(f"\n📋 [BƯỚC 2 - REQUIREMENT] Đang phân tích yêu cầu nghiệp vụ và sinh đặc tả ngắn gọn...")
    os.makedirs(docs_dir, exist_ok=True)
    
    genai_client = genai.Client(api_key=get_api_key())
    
    prompt = f"""
    Bạn là một Business Analyst & Requirement Agent xuất sắc.
    Nhiệm vụ của bạn là phân tích yêu cầu thô và sinh tài liệu Đặc tả Yêu cầu Nghiệp vụ (Business Requirement Document - BRD) cực kỳ ngắn gọn và súc tích (Tối ưu Token).
    
    YÊU CẦU THÔ CỦA KHÁCH HÀNG:
    "{user_request}"
    
    YÊU CẦU OUTPUT (Trình bày dạng Markdown tiếng Việt chuyên nghiệp, ngắn dưới 1 trang, tập trung vào trọng tâm):
    1. **Mục tiêu tính năng (Objective):** Ngắn gọn trong 2-3 câu.
    2. **User Story:** Chuẩn (As a... I want to... So that...).
    3. **Tiêu chí nghiệm thu (Acceptance Criteria):** Liệt kê rõ dưới dạng Scenario: Given... When... Then...
    4. **Ràng buộc nghiệp vụ (Constraints):** Các ràng buộc hệ thống cốt lõi.
    
    Lưu ý: 
    - Không tạo tài liệu dài dòng, tránh lan man.
    - Tuyệt đối KHÔNG sử dụng nghệ thuật ASCII (như các ký tự ┌, ─, │) để vẽ biểu đồ. Nếu cần vẽ minh họa luồng nghiệp vụ, BẮT BUỘC phải dùng code Mermaid.
    """
    
    try:
        response = generate_content_with_retry(genai_client, 
            model='gemini-2.5-flash',
            contents=prompt,
            task_type='medium',
            task_name='Generate BRD'
        )
        
        file_path = os.path.join(docs_dir, output_filename)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(response.text)
            
        print(f"✅ Đã tạo thành công BRD (Token Optimized): {file_path}")
        return True
    except Exception as e:
        print(f"❌ Lỗi khi phân tích yêu cầu: {str(e)}")
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Step 2 - Requirement Agent")
    parser.add_argument("request", help="Raw feature request text")
    parser.add_argument("--docs-dir", default="./system_knowledge_base", help="Output docs directory")
    args = parser.parse_args()
    
    analyze_requirement(user_request=args.request, docs_dir=args.docs_dir)
