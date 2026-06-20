import os
import sys
import json
from pathlib import Path

# Add workspace root to sys.path if run directly
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from core.llm import generate_content_with_retry, get_api_key
import argparse
import chromadb
from google import genai
from config.env import load_env_file


def design_architecture(brd_path, impact_path, db_path="./project_vectors", docs_dir="./system_knowledge_base", output_filename="3_Architecture_Design.md", n_results=6):
    print(f"\n🏗️ [BƯỚC 4 - ARCHITECTURE] Đang kiểm tra điều kiện chạy thiết kế...")
    
    # Check conditional execution based on Risk Level in impact.json
    impact_json_path = os.path.join(docs_dir, "impact.json")
    if os.path.exists(impact_json_path):
        try:
            with open(impact_json_path, "r", encoding="utf-8") as f:
                impact_data = json.load(f)
                if impact_data.get("risk_level") == "LOW":
                    print("✅ Rủi ro được đánh giá là THẤP (LOW). Tự động BỎ QUA bước Thiết kế Kiến trúc (Token Optimized).")
                    
                    # Create a shortcut dummy design file
                    design_path = os.path.join(docs_dir, output_filename)
                    with open(design_path, "w", encoding="utf-8") as df:
                        df.write("# THIẾT KẾ KIẾN TRÚC & SECURITY DESIGN\n\n")
                        df.write("> **Trạng thái**: Tự động bỏ qua do Mức độ Rủi ro Thấp (LOW).\n\n")
                        df.write("### Hướng dẫn triển khai:\n")
                        df.write("- Đi thẳng tới bước Code. Coder Agent sẽ trực tiếp chỉnh sửa các file dựa trên B BRD và Báo cáo đánh giá tác động.\n")
                    return True
        except Exception as e:
            print(f"⚠️ Lỗi đọc impact.json: {e}. Tiến hành chạy thiết kế bình thường.")

    # 1. Đọc nội dung BRD và Impact Report
    brd_content = ""
    impact_content = ""
    
    if os.path.exists(brd_path):
        with open(brd_path, "r", encoding="utf-8", errors="ignore") as f:
            brd_content = f.read()
    else:
        print(f"⚠️ Cảnh báo: Không tìm thấy file BRD tại {brd_path}")
        
    if os.path.exists(impact_path):
        with open(impact_path, "r", encoding="utf-8", errors="ignore") as f:
            impact_content = f.read()
    else:
        print(f"⚠️ Cảnh báo: Không tìm thấy file Impact Report tại {impact_path}")
        
    # 2. Truy xuất code liên quan từ Vector DB để làm context thiết kế
    code_context = ""
    try:
        client = chromadb.PersistentClient(path=db_path)
        collection = client.get_collection(name="sdlc_code_base")
        
        query_text = f"{brd_content[:500]} {impact_content[:500]}"
        results = collection.query(query_texts=[query_text], n_results=n_results)
        if results['documents'] and results['documents'][0]:
            code_context = "\n\n".join(results['documents'][0])
    except Exception as e:
        print(f"⚠️ Không thể kết nối hoặc truy vấn ChromaDB: {str(e)}. Sử dụng context trống.")

    # 3. Gọi Gemini API để sinh tài liệu Thiết kế (Premium Task Routing)
    genai_client = genai.Client(api_key=get_api_key())
    
    prompt = f"""
    Bạn là một Solution Architect & Security Agent cấp Senior.
    Nhiệm vụ của bạn là thiết kế kiến trúc kỹ thuật chi tiết cho sự thay đổi tính năng được mô tả trong tài liệu yêu cầu (BRD) và báo cáo tác động (Impact Report).
    
    ĐẶC TẢ NGHIỆP VỤ (BRD):
    {brd_content}
    
    BÁO CÁO ĐÁNH GIÁ TÁC ĐỘNG:
    {impact_content}
    
    MÃ NGUỒN LIÊN QUAN (CONTEXT):
    {code_context}
    
    YÊU CẦU OUTPUT (Trình bày bằng Markdown tiếng Việt chuyên nghiệp, súc tích):
    1. **Mô tả Giải pháp Kiến trúc (Solution Overview):** Giải pháp đề xuất để thực hiện tính năng này. Nếu cần minh họa kiến trúc tổng thể, hãy dùng sơ đồ Mermaid (Architecture/Graph).
    2. **Thay đổi Cơ sở dữ liệu (Database Design):** Nếu có thay đổi bảng. Nếu không đổi, ghi rõ "Không thay đổi".
    3. **Thiết kế API / Contract (Interface Design):** Cấu trúc API, hàm mới, tham số truyền vào, giá trị trả về.
    4. **Sơ đồ luồng (Sequence Diagram):** BẮT BUỘC vẽ bằng Mermaid (mở đầu khối lệnh bằng ```mermaid và xuống dòng viết sequenceDiagram).
    5. **Security Checklist:** Liệt kê các biện pháp bảo mật cần áp dụng.

    LƯU Ý QUAN TRỌNG: 
    - Tuyệt đối KHÔNG sử dụng nghệ thuật ASCII (như các ký tự ┌, ─, │, +, -) để vẽ box hay biểu đồ. 
    - Mọi biểu đồ trực quan bắt buộc phải viết bằng chuẩn code Mermaid.
    """
    
    try:
        response = generate_content_with_retry(genai_client, 
            model='gemini-2.5-flash',
            contents=prompt,
            task_type='premium',
            task_name='Generate Architecture Design'
        )
        
        os.makedirs(docs_dir, exist_ok=True)
        file_path = os.path.join(docs_dir, output_filename)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(response.text)
            
        print(f"✅ Đã tạo thành công tài liệu Thiết kế Kiến trúc: {file_path}")
        return True
    except Exception as e:
        print(f"❌ Lỗi khi thiết kế kiến trúc: {str(e)}")
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Step 4 - Architecture Agent")
    parser.add_argument("--brd", default="./system_knowledge_base/1_Requirement_BRD.md", help="Path to BRD file")
    parser.add_argument("--impact", default="./impact_reports/1_Impact_Report.md", help="Path to Impact Report file")
    parser.add_argument("--db-path", default="./project_vectors", help="Path to ChromaDB")
    parser.add_argument("--docs-dir", default="./system_knowledge_base", help="Output docs directory")
    args = parser.parse_args()
    
    design_architecture(brd_path=args.brd, impact_path=args.impact, db_path=args.db_path, docs_dir=args.docs_dir)
