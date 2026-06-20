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

def ask_gemini_about_code(query_text, db_path="./project_vectors", n_results=3):
    print(f"\n🧠 BƯỚC 1: Đang tìm kiếm ngữ cảnh cho câu hỏi: '{query_text}'...")
    
    # 1. RETRIEVAL: Móc code từ Vector DB lên
    client = chromadb.PersistentClient(path=db_path)
    collection = client.get_collection(name="sdlc_code_base")
    
    results = collection.query(
        query_texts=[query_text],
        n_results=n_results
    )
    
    if not results['documents'][0]:
        print("LỖI: Không tìm thấy đoạn code nào liên quan.")
        return

    # 2. AUGMENT: Ghép nối các đoạn code lại thành một khối ngữ cảnh (Context)
    retrieved_context = "\n\n".join(results['documents'][0])
    
    print("✅ Đã tìm thấy ngữ cảnh. Đang gửi cho Gemini suy luận...")

    # 3. GENERATION: Gửi câu hỏi và ngữ cảnh cho Gemini
    prompt = f"""
    Bạn là một Chuyên gia Kiến trúc Phần mềm (System Architect) xuất sắc.
    Nhiệm vụ của bạn là trả lời câu hỏi của người dùng dựa TRÊN các đoạn mã nguồn (Context) được cung cấp dưới đây.
    
    TÀI LIỆU MÃ NGUỒN (CONTEXT):
    {retrieved_context}
    
    CÂU HỎI CỦA NGƯỜI DÙNG:
    {query_text}
    
    YÊU CẦU TRẢ LỜI:
    - Trả lời bằng tiếng Việt, rõ ràng, súc tích.
    - Phải trích dẫn tên file hoặc tên hàm cụ thể để chứng minh luận điểm.
    - Nếu câu hỏi nằm ngoài phạm vi Context cung cấp, hãy nói "Tôi không tìm thấy thông tin này trong mã nguồn hiện tại".
    """

    try:
        genai_client = genai.Client(api_key=get_api_key())
        response = generate_content_with_retry(genai_client, 
            model='gemini-2.5-flash',
            contents=prompt,
        )
        
        print("\n" + "="*50)
        print("🤖 GEMINI ARCHITECT TRẢ LỜI:")
        print("="*50)
        print(response.text)
        print("="*50 + "\n")
        
    except Exception as e:
        print(f"\n❌ Lỗi khi gọi Gemini API: {str(e)}")
        print("Vui lòng kiểm tra lại bạn đã set biến môi trường GEMINI_API_KEY chưa.")

if __name__ == "__main__":
    cau_hoi = "Giải thích cho tôi luồng quét và xử lý file trong hệ thống. Nó bỏ qua những file nào và đọc những file nào?"
    ask_gemini_about_code(cau_hoi)
