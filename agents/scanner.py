import os
import sys
from pathlib import Path

# Add workspace root to sys.path if run directly
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from mcp.server.fastmcp import FastMCP

# Khởi tạo MCP Server
mcp = FastMCP("ReverseEngineeringAgent")

# 🛑 ĐIỂM KIỂM SOÁT BẢO MẬT: Chặn AI đọc các file/thư mục nhạy cảm
IGNORED_DIRS = {
    '.git', 'node_modules', 'dist', 'build', 'coverage', '__pycache__', 'out',
    'venv', '.venv', 'env', 'public', 'vendor', 'assets', '.next', 'tests', '__tests__', 'cypress', 'mocks'
}
IGNORED_FILES = {
    '.env', '.env.local', '.env.production', '.env.development', 'secrets.json', 'package-lock.json', 'yarn.lock', 'pnpm-lock.yaml'
}
import re

# Chỉ định các loại file mang giá trị logic cho nhiều loại dự án theo danh sách trắng (Whitelist)
ALLOWED_EXTENSIONS = {
    '.js', '.ts', '.py', '.java', '.go', '.dart', '.cs',
    '.jsx', '.tsx', '.mjs', '.cjs'
}

ALLOWED_FILENAMES = {
    'Dockerfile', 'Makefile', 'docker-compose.yml'
}

def minify_code(content: str, ext: str) -> str:
    """Tích hợp thuật toán nén code thô bằng Regex để xóa comment và dòng trống"""
    if ext in ['.js', '.ts', '.jsx', '.tsx', '.mjs', '.cjs', '.java', '.go', '.dart', '.cs']:
        # Xóa block comments /* */
        content = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)
        # Xóa line comments //
        content = re.sub(r'//.*', '', content)
    elif ext in ['.py', 'Dockerfile', 'Makefile', 'docker-compose.yml']:
        # Xóa block strings/comments (Python)
        content = re.sub(r'\"\"\"(.*?)\"\"\"', '', content, flags=re.DOTALL)
        content = re.sub(r"\'\'\'(.*?)\'\'\'", '', content, flags=re.DOTALL)
        # Xóa line comments #
        content = re.sub(r'#.*', '', content)
        
    # Xóa các dòng trống thừa
    lines = [line for line in content.splitlines() if line.strip()]
    return "\n".join(lines)

MAX_FILE_SIZE_BYTES = 150_000  # Giảm xuống 150KB để tránh quét các bundle file/SVG

def _should_include_file(file_name: str) -> bool:
    if file_name.endswith('.min.js') or file_name.endswith('.min.css') or file_name.endswith('.d.ts') or file_name.endswith('.map'):
        return False
    ext = os.path.splitext(file_name)[1].lower()
    if ext in ALLOWED_EXTENSIONS:
        return True
    if file_name in ALLOWED_FILENAMES:
        return True
    return False

@mcp.tool()
def scan_project_code(directory_path: str) -> str:
    """
    Quét mã nguồn dự án, tự động bỏ qua file nhạy cảm.
    Input: Đường dẫn tuyệt đối đến thư mục dự án.
    Output: Chuỗi văn bản chứa nội dung mã nguồn để Agent phân tích.
    """
    # Hỗ trợ truyền nhiều thư mục phân tách bằng dấu chấm phẩy ; hoặc dấu phẩy ,
    if isinstance(directory_path, str):
        if ";" in directory_path:
            dirs_list = [d.strip() for d in directory_path.split(";") if d.strip()]
        elif "," in directory_path:
            dirs_list = [d.strip() for d in directory_path.split(",") if d.strip()]
        else:
            dirs_list = [directory_path]
    else:
        dirs_list = [directory_path]

    scanned_data = []
    
    for single_dir in dirs_list:
        if not os.path.exists(single_dir):
            scanned_data.append(f"⚠️ Cảnh báo: Thư mục {single_dir} không tồn tại.\n")
            continue
            
        # Duyệt qua toàn bộ thư mục con
        for root, dirs, files in os.walk(single_dir):
            # Can thiệp vào 'dirs' để chặn os.walk đi vào các thư mục bị cấm
            dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]

            for file in files:
                if file in IGNORED_FILES:
                    continue

                if not _should_include_file(file):
                    continue

                file_path = os.path.join(root, file)
                if os.path.getsize(file_path) > MAX_FILE_SIZE_BYTES:
                    continue
                
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        ext = os.path.splitext(file)[1].lower()
                        minified_content = minify_code(content, ext)
                        if minified_content.strip():
                            scanned_data.append(f"========== FILE: {file_path} ==========\n{minified_content}\n")
                except Exception as e:
                    scanned_data.append(f"========== FILE: {file_path} (LỖI ĐỌC: {str(e)}) ==========\n")

    final_output = "\n".join(scanned_data)
    
    if not final_output.strip():
        return "CẢNH BÁO: Không tìm thấy file mã nguồn hợp lệ nào."
        
    return final_output

if __name__ == "__main__":
    print("Khởi động Reverse Engineering Agent MCP Server...")
    mcp.run()
