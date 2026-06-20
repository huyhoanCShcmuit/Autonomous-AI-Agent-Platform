import argparse
import os
import sys
from pathlib import Path

# Add workspace root to sys.path if run directly
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

import chromadb
from core.code_chunker import process_and_chunk_code

DEFAULT_CHROMA_BATCH_SIZE = 1000

def _add_chunks_in_batches(collection, chunks, ids, batch_size=DEFAULT_CHROMA_BATCH_SIZE):
    total = len(chunks)
    for start in range(0, total, batch_size):
        end = min(start + batch_size, total)
        collection.add(
            documents=chunks[start:end],
            ids=ids[start:end],
        )
        print(f"   -> Đã lưu batch {start + 1}-{end}/{total}")

def build_knowledge_base(directory_path=".", db_path="./project_vectors"):
    print("\n--- BẮT ĐẦU XÂY DỰNG TRI THỨC HỆ THỐNG ---")
    
    # Hỗ trợ truyền nhiều thư mục phân tách bằng dấu chấm phẩy ; hoặc dấu phẩy ,
    if isinstance(directory_path, str):
        if ";" in directory_path:
            dirs = [d.strip() for d in directory_path.split(";") if d.strip()]
        elif "," in directory_path:
            dirs = [d.strip() for d in directory_path.split(",") if d.strip()]
        else:
            dirs = [directory_path]
    elif isinstance(directory_path, list):
        dirs = directory_path
    else:
        dirs = [directory_path]
        
    all_chunks = []
    for d in dirs:
        if not os.path.exists(d):
            print(f"⚠️ Cảnh báo: Thư mục '{d}' không tồn tại. Bỏ qua.")
            continue
        chunks = process_and_chunk_code(d)
        all_chunks.extend(chunks)
        
    if not all_chunks:
        print("LỖI: Không có dữ liệu để lưu.")
        return
        
    print("\n3. Đang kết nối Vector Database (ChromaDB)...")
    client = chromadb.PersistentClient(path=db_path)
    
    collection = client.get_or_create_collection(name="sdlc_code_base")
    try:
        # Xóa các vector cũ trong collection thay vì xóa toàn bộ collection
        existing_ids = collection.get()["ids"]
        if existing_ids:
            collection.delete(ids=existing_ids)
    except Exception as e:
        print(f"⚠️ Cảnh báo khi dọn dẹp vector database: {e}")
    print(f"4. Đang chuyển đổi (Embedding) {len(all_chunks)} khối code thành Vector và lưu vào DB...")
    
    ids = [f"chunk_{i}" for i in range(len(all_chunks))]

    _add_chunks_in_batches(collection=collection, chunks=all_chunks, ids=ids)
    
    print("\n✅ HOÀN TẤT! Tri thức dự án đã được vector hóa thành công.")
    print(f"📂 Dữ liệu đã được lưu an toàn tại thư mục: {db_path}")

def parse_args():
    parser = argparse.ArgumentParser(description="Build Digital Twin knowledge base")
    parser.add_argument("--target-dir", default=".", help="Thu muc du an can quet")
    parser.add_argument("--db-path", default="./project_vectors", help="Thu muc luu ChromaDB")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    build_knowledge_base(directory_path=args.target_dir, db_path=args.db_path)
