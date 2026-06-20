import chromadb
import sys
from pathlib import Path

# Add workspace root to sys.path if run directly
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

def search_codebase(query_text, db_path="./project_vectors", n_results=2):
    print(f"\n🔍 Đang tìm kiếm mã nguồn cho câu hỏi: '{query_text}'...")
    
    # 1. Kết nối lại với Vector Database
    client = chromadb.PersistentClient(path=db_path)
    collection = client.get_collection(name="sdlc_code_base")
    
    # 2. Thực hiện tìm kiếm ngữ nghĩa (Semantic Search)
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results
    )
    
    # 3. Hiển thị kết quả
    print("\n" + "="*50)
    print("🎯 KẾT QUẢ TÌM KIẾM TỪ DIGITAL TWIN:")
    print("="*50)
    
    if not results['documents'][0]:
        print("Không tìm thấy đoạn code nào phù hợp.")
        return

    for i, doc in enumerate(results['documents'][0]):
        print(f"\n--- 📄 ĐOẠN CODE LIÊN QUAN #{i+1} ---")
        print(doc)
        print("-" * 50)

if __name__ == "__main__":
    cau_hoi = "Hệ thống đang cấu hình chặn quét những thư mục và file nhạy cảm nào?"
    search_codebase(cau_hoi)
