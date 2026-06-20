import os
import sys
import json
import time
import re
import chromadb
import argparse
from pathlib import Path

# Add workspace root to sys.path if run directly
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from core.llm import generate_content_with_retry, get_api_key
from google import genai
from config.env import load_env_file

def analyze_impact(user_request, output_filename="1_Impact_Report.md", db_path="./project_vectors", reports_dir="./impact_reports", docs_dir="./system_knowledge_base"):
    print(f"\n🧠 [BƯỚC 3 - IMPACT] Đang rà soát Digital Twin và đánh giá rủi ro...")
    os.makedirs(reports_dir, exist_ok=True)
    os.makedirs(docs_dir, exist_ok=True)
    
    # 1. Retrieval
    client = chromadb.PersistentClient(path=db_path)
    collection = client.get_collection(name="sdlc_code_base")
    results = collection.query(query_texts=[user_request, "risk assessment", "dependencies"], n_results=5)
    
    context = ""
    if results['documents'] and results['documents'][0]:
        context = "\n\n".join(results['documents'][0])
        
    # 2. Risk Classification Call (Medium Model Routing)
    genai_client = genai.Client(api_key=get_api_key())
    
    prompt = f"""
    Bạn là một Impact Analysis Agent.
    Nhiệm vụ của bạn là rà soát yêu cầu và mã nguồn để phân loại rủi ro (Risk Classification) của thay đổi này.
    
    YÊU CẦU: "{user_request}"
    NGỮ CẢNH HỆ THỐNG:
    {context}
    
    QUY TẮC PHÂN LOẠI RỦI RO:
    - LOW: Chỉ thay đổi UI, CSS, các tác vụ CRUD đơn giản không ảnh hưởng luồng chính.
    - MEDIUM: Thay đổi logic nghiệp vụ thông thường, thêm/sửa API nội bộ.
    - HIGH: Liên quan đến Authentication (Xác thực), Authorization (Phân quyền), Bảo mật dữ liệu.
    - CRITICAL: Ảnh hưởng trực tiếp đến Thanh toán (Payment), Tài chính, Billing.
    
    ĐẦU RA (Trả về định dạng JSON thuần túy không có thẻ markdown ```json hay giải thích):
    {{
        "risk_level": "LOW/MEDIUM/HIGH/CRITICAL",
        "risk_score": 15,
        "complexity": "Low/Medium/High",
        "affected_files": ["file1.py", "file2.py"],
        "analysis_markdown": "Nhận xét phân tích rủi ro chi tiết của bạn bằng tiếng Việt..."
    }}
    """
    
    impact_data = {
        "risk_level": "LOW",
        "risk_score": 20,
        "complexity": "Low",
        "affected_files": [],
        "analysis_markdown": "Chưa trích xuất được thông tin phân tích."
    }
    
    try:
        response = generate_content_with_retry(
            genai_client,
            model="gemini-2.5-flash",
            contents=prompt,
            task_type="medium",
            task_name="Analyze Impact and classify Risk"
        )
        
        clean_text = response.text.replace("```json", "").replace("```", "").strip()
        impact_data = json.loads(clean_text)
    except Exception as e:
        print(f"⚠️ Lỗi phân tích LLM: {e}. Sử dụng cấu hình rủi ro mặc định (LOW).")
        # Fallback parsing if LLM output markdown instead of JSON
        if "risk" in str(e).lower() or "json" in str(e).lower():
            pass
            
    # Normalize risk_level to uppercase
    risk_level = impact_data.get("risk_level", "LOW").upper()
    impact_data["risk_level"] = risk_level
    
    # Save structured impact.json to system_knowledge_base
    json_path = os.path.join(docs_dir, "impact.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(impact_data, f, indent=2, ensure_ascii=False)
        
    # Create final markdown report in impact_reports
    md_path = os.path.join(reports_dir, output_filename)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# BÁO CÁO ĐÁNH GIÁ TÁC ĐỘNG & RỦI RO (RISK & IMPACT REPORT)\n\n")
        f.write(f"- **Mức độ rủi ro:** `{risk_level}`\n")
        f.write(f"- **Điểm số rủi ro:** `{impact_data.get('risk_score', 20)}/100`\n")
        f.write(f"- **Độ phức tạp:** `{impact_data.get('complexity', 'Low')}`\n")
        f.write("\n### 📂 File bị ảnh hưởng dự kiến:\n")
        for file in impact_data.get("affected_files", []):
            f.write(f"- `{file}`\n")
            
        f.write("\n### 📝 Phân tích chi tiết từ AI:\n")
        f.write(impact_data.get("analysis_markdown", "Không có thông tin."))
        f.write("\n\n---\n")
        f.write(f"> **Thiết kế Kiến trúc (Design Phase)**: "
                f"{'Bắt buộc chạy 🏗️' if risk_level != 'LOW' else 'Tự động bỏ qua do Rủi ro Thấp (LOW) ✅'}\n")
        
    print(f"✅ Đã lưu báo cáo rủi ro tại: {md_path} và JSON tại: {json_path}")
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Step 3 - Impact Agent")
    parser.add_argument("request", help="Raw request")
    args = parser.parse_args()
    analyze_impact(user_request=args.request)
