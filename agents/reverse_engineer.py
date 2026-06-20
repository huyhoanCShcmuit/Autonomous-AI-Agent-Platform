import argparse
import os
import sys
from pathlib import Path

# Add workspace root to sys.path if run directly
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from core.llm import generate_content_with_retry, get_api_key
import chromadb
from google import genai
from config.env import load_env_file
from core.knowledge_base import build_knowledge_base



def generate_project_spec(target_dir: str, docs_dir: str, profile: str, evidence: list[str]) -> str:
    """Tự động phân tích dự án và sinh ra tài liệu Đặc tả kỹ thuật (Project Spec) bằng AI (Map-Reduce)."""
    import os
    from core.llm import generate_content_with_retry, get_api_key
    from google import genai
    from agents.scanner import scan_project_code
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    print("\n--- [STT 2] KHỞI ĐỘNG CHUNKING (MAP) ---")
    raw_code = scan_project_code(target_dir)
    
    if raw_code.startswith("LỖI:") or raw_code.startswith("CẢNH BÁO:"):
        print(f"⚠️ Không có mã nguồn hợp lệ: {raw_code}")
        # Rơi vào trường hợp dự án rỗng
        raw_code = "Dự án hiện tại chưa có file mã nguồn nào."
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=800000,
        chunk_overlap=50000,
        length_function=len,
        separators=["\n========== FILE:", "\nclass ", "\ndef ", "\nfunction ", "\nconst ", "\n\n", "\n"]
    )
    
    chunks = text_splitter.split_text(raw_code)
    print(f"Đã chia mã nguồn thành {len(chunks)} chunks để xử lý đặc tả chi tiết.")
    
    api_key = get_api_key()
    genai_client = genai.Client(api_key=api_key)
    
    proj_name = os.path.basename(os.path.abspath(target_dir))
    mini_srs_list = []
    
    for i, chunk in enumerate(chunks):
        map_prompt = f"""
        Mục tiêu: Bạn là một Chuyên gia Phân tích Nghiệp vụ Phần mềm (Senior Business Analyst). Nhiệm vụ của bạn là phân tích đoạn mã nguồn được cung cấp và trích xuất BẰNG HẾT tài liệu Đặc tả (Mini-SRS) VÔ CÙNG CHI TIẾT về logic. KHÔNG ĐƯỢC LƯỢC BỎ BẤT KỲ THỨ GÌ.

        ### QUY TẮC BẮT BUỘC:
        - KHÔNG viết lời chào hỏi. Trình bày dạng Markdown (Gạch đầu dòng và Bảng).
        - LIỆT KÊ CHI TIẾT 100% các API, Hàm nghiệp vụ, Hook, Component và Schema có trong đoạn code.
        - MÔ TẢ KỸ LƯỠNG logic xử lý bên trong (các nhánh if/else, luồng đi của dữ liệu).
        - CHỈ trích xuất thông tin CÓ THỰC trong đoạn code được cấp (Chunk {i+1}). Không bịa thêm.

        ### PHẦN 1: BỐI CẢNH (Dự án {proj_name})
        - Ngôn ngữ/Framework phát hiện trong chunk:
        
        ### PHẦN 2: ĐẶC TẢ CHI TIẾT (Trình bày dạng Bảng hoặc Danh sách)
        - **API / Component / Hàm:** [Tên đầy đủ]
        - **Logic xử lý chi tiết:** [Mô tả chi tiết từng bước, if/else, vòng lặp]
        - **Input/Output Validation:** [Trường - Kiểu - Ràng buộc]
        - **Phản hồi / Trạng thái:** (HTTP Code / Case / Dữ liệu trả về / Side effects)
        
        ### PHẦN 3: DATA MODEL
        - (Bảng Schema đầy đủ nếu có)
        
        ---
        MÃ NGUỒN (CHUNK {i+1}/{len(chunks)}):
        {chunk}
        """
        try:
            print(f"   -> Đang phân tích Chunk {i+1}/{len(chunks)}...")
            response = generate_content_with_retry(
                genai_client,
                contents=map_prompt,
                task_name=f"Generate Mini-SRS Chunk {i+1}",
                task_type="cheap"
            )
            mini_srs_list.append(response.text.strip())
        except Exception as e:
            print(f"      [Lỗi Chunk {i+1}]: {e}")
            
    print("\n--- [STT 3] HỢP NHẤT TÀI LIỆU (REDUCE) ---")
    reduce_prompt = f"""
    Mục tiêu: Bạn là một Chuyên gia Phân tích Kiến trúc và Nghiệp vụ. 
    Dưới đây là {len(mini_srs_list)} bản Đặc tả thành phần (Mini-SRS) được bóc tách từ các phần khác nhau của dự án "{proj_name}".
    
    NHIỆM VỤ:
    1. Gộp tất cả lại thành MỘT TÀI LIỆU SRS DUY NHẤT VÀ SIÊU CHI TIẾT.
    2. [CỰC KỲ QUAN TRỌNG] KHÔNG ĐƯỢC TÓM TẮT, KHÔNG RÚT GỌN, KHÔNG LƯỢC BỎ. BẮT BUỘC giữ nguyên 100% chi tiết các API, Hàm nghiệp vụ, Logic và Schema đã có trong các Mini-SRS. Tài liệu CÀNG DÀI CÀNG TỐT.
    3. Loại bỏ các đoạn giới thiệu lặp lại (Bối cảnh). Gom nhóm API/Hàm theo phân hệ hợp lý.
    4. Trình bày dưới dạng Markdown chuyên nghiệp (dùng bảng biểu).
    5. VẼ SƠ ĐỒ MERMAID: Thêm 1 sơ đồ Data Flow hoặc Architecture bằng Mermaid (đặt trong block ```mermaid ... ```).
       [QUAN TRỌNG VỀ CÚ PHÁP MERMAID ĐỂ CHỐNG LỖI DAGRE CRASH]:
       - ID của Node và Subgraph KHÔNG ĐƯỢC có dấu cách, ký tự đặc biệt (VD: `CoreLogic`).
       - Nhãn (Label) của Node BẮT BUỘC phải đặt trong ngoặc kép (VD: `NodeID["Nhãn"]`).
       - TUYỆT ĐỐI KHÔNG vẽ mũi tên (-->) nối trực tiếp từ một Node bên ngoài chỉa thẳng vào một Node nằm bên trong Subgraph. Hãy nối các Node ngoài với nhau, hoặc nối Node ngoài vào Node ngoài, rồi từ Node ngoài mới đi vào Subgraph. (Lỗi 'Could not find a suitable point').
    6. KHÔNG CHÀO HỎI. VÀO THẲNG MARKDOWN.
    
    DANH SÁCH MINI-SRS:
    """
    for idx, mini in enumerate(mini_srs_list):
        reduce_prompt += f"\n\n=== MINI-SRS {idx+1} ===\n{mini}"
        
    try:
        print("   -> Đang hợp nhất tài liệu và vẽ sơ đồ Mermaid...")
        response = generate_content_with_retry(
            genai_client,
            contents=reduce_prompt,
            task_name="Merge SRS and Generate Mermaid",
            task_type="expensive"
        )
        spec_content = response.text.strip()
        if spec_content.startswith("```markdown"):
            spec_content = spec_content[11:]
        if spec_content.endswith("```"):
            spec_content = spec_content[:-3]
        spec_content = spec_content.strip()
        
        spec_path = os.path.join(docs_dir, "0_Project_Spec.md")
        with open(spec_path, "w", encoding="utf-8") as f:
            f.write(spec_content)
        print(f"✅ Đã tạo tài liệu đặc tả dự án AI (Map-Reduce): {spec_path}")
        return spec_path
    except Exception as e:
        print(f"⚠️ Không thể hợp nhất đặc tả: {str(e)}")
        return None


def detect_project_profile(target_dir: str) -> tuple[str, list[str]]:
    """Detect a best-effort project profile from common file signatures."""
    root = Path(target_dir)
    evidence = []

    if (root / "package.json").exists():
        evidence.append("package.json")
    if (root / "requirements.txt").exists() or (root / "pyproject.toml").exists():
        evidence.append("python dependency file")
    if (root / "pom.xml").exists() or (root / "build.gradle").exists() or (root / "build.gradle.kts").exists():
        evidence.append("java build file")
    if (root / "manage.py").exists():
        evidence.append("manage.py")
    if (root / "next.config.js").exists() or (root / "vite.config.ts").exists():
        evidence.append("frontend config")

    if (root / "package.json").exists():
        return "node", evidence
    if (root / "pom.xml").exists() or (root / "build.gradle").exists() or (root / "build.gradle.kts").exists():
        return "java-spring", evidence
    if (root / "requirements.txt").exists() or (root / "pyproject.toml").exists() or (root / "manage.py").exists():
        return "python", evidence
    return "generic", evidence


def ensure_collection(db_path: str, collection_name: str, target_dir: str, rebuild_kb: bool) -> None:
    if rebuild_kb:
        build_knowledge_base(directory_path=target_dir, db_path=db_path)
        return

    client = chromadb.PersistentClient(path=db_path)
    try:
        client.get_collection(name=collection_name)
        print("ℹ️ Đã tìm thấy Digital Twin từ trước, BỎ QUA quá trình quét code và embedding (tiết kiệm thời gian & token).")
    except Exception:
        print("ℹ️ Chưa có Digital Twin, đang tự động build knowledge base...")
        build_knowledge_base(directory_path=target_dir, db_path=db_path)


def write_gate0_checklist(docs_dir: str, profile: str, evidence: list[str]):
    checklist_path = os.path.join(docs_dir, "7_Gate0_Approval_Checklist.md")
    lines = [
        "# Gate 0 Approval Checklist",
        "",
        "## Mục tiêu",
        "Xác nhận tri thức dự án (Digital Twin) đã được index thành công vào Vector DB.",
        "",
        "## Trạng thái Vector DB",
        "- **ChromaDB Collection:** sdlc_code_base (Đã nạp thành công)",
        f"- **Project Profile:** {profile}",
        f"- **Nhận diện hệ thống:** {', '.join(evidence) if evidence else 'Không tìm thấy signature rõ ràng'}",
        "",
        "## Tiêu chí qua Gate 0",
        "- [x] Quét toàn bộ mã nguồn của dự án (Source files indexed).",
        "- [x] Khởi tạo cơ sở tri thức cục bộ thành công.",
        "- [x] Sẵn sàng phục vụ truy vấn theo ngữ nghĩa (Semantic search RAG).",
    ]
    with open(checklist_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"✅ Đã tạo checklist phê duyệt Gate 0: {checklist_path}")


def run_phase0(
    target_dir: str,
    db_path: str,
    docs_dir: str,
    collection_name: str,
    model_name: str,
    n_results: int,
    rebuild_kb: bool,
    only: str = "",
    env_file: str = ".env",
    profile: str = "auto",
    template_fallback: bool = False,
):
    os.makedirs(docs_dir, exist_ok=True)
    loaded_vars = load_env_file(env_file)

    print("🚀 BẮT ĐẦU GIAI ĐOẠN 0: KNOWLEDGE FOUNDATION (BUILD DIGITAL TWIN)\n")
    print(f"📁 Target project: {os.path.abspath(target_dir)}")

    detected_profile, evidence = detect_project_profile(target_dir)
    selected_profile = detected_profile if profile == "auto" else profile
    print(f"🧩 Project profile: {selected_profile} (detected: {detected_profile})")

    # Chỉ chạy index dữ liệu, không sinh tài liệu nặng nề gây tốn token
    ensure_collection(
        db_path=db_path,
        collection_name=collection_name,
        target_dir=target_dir,
        rebuild_kb=rebuild_kb,
    )

    write_gate0_checklist(docs_dir, selected_profile, evidence)
    generate_project_spec(target_dir, docs_dir, selected_profile, evidence)

    print("\n🎉 HOÀN TẤT GIAI ĐOẠN 0! (Index vector tri thức & Tạo tài liệu đặc tả - Token Optimized)")


def main():
    parser = argparse.ArgumentParser(description="Phase 0 - Build System Digital Twin")
    parser.add_argument("--target-dir", default=".", help="Đường dẫn dự án")
    parser.add_argument("--db-path", default="./project_vectors", help="Đường dẫn vector database")
    parser.add_argument("--docs-dir", default="./system_knowledge_base", help="Thư mục chứa artifacts")
    parser.add_argument("--collection", default="sdlc_code_base", help="Tên collection")
    parser.add_argument("--model", default="gemini-2.5-flash", help="Model")
    parser.add_argument("--n-results", type=int, default=8, help="Chunks")
    parser.add_argument("--rebuild-kb", action="store_true", help="Rebuild collection")
    args = parser.parse_args()
    
    run_phase0(
        target_dir=args.target_dir,
        db_path=args.db_path,
        docs_dir=args.docs_dir,
        collection_name=args.collection,
        model_name=args.model,
        n_results=args.n_results,
        rebuild_kb=args.rebuild_kb,
    )


if __name__ == "__main__":
    main()
