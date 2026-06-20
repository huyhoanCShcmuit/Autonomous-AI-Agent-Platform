import os
import sys
from pathlib import Path

# Add workspace root to sys.path if run directly
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from langchain_text_splitters import RecursiveCharacterTextSplitter
from agents.scanner import scan_project_code

def process_and_chunk_code(directory_path):
    print(f"1. Đang quét mã nguồn tại: {directory_path}...")
    
    raw_code = scan_project_code(directory_path)
    
    # Kiểm tra lỗi bắt đầu bằng từ khóa để tránh quét nhầm code của chính file này
    if raw_code.startswith("LỖI:") or raw_code.startswith("CẢNH BÁO:"):
        print(raw_code)
        return []

    print(f"-> Đã quét xong. Tổng số ký tự: {len(raw_code)}")
    print("2. Đang tiến hành băm nhỏ (Chunking) mã nguồn...")

    # Cấu hình bộ chia text tối ưu cho Code
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1500,
        chunk_overlap=300,
        length_function=len,
        separators=["\nclass ", "\ndef ", "\nfunction ", "\nconst ", "\n\n", "\n", " ", ""]
    )

    chunks = text_splitter.split_text(raw_code)
    print(f"-> Hoàn tất! Đã chia mã nguồn thành {len(chunks)} khối (chunks).")
        
    return chunks

if __name__ == "__main__":
    process_and_chunk_code(".")
