# 🚀 Autonomous AI Agent Platform (AI Factory SDLC Dashboard)

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/framework-Streamlit-red.svg)](https://streamlit.io/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Nền tảng Multi-Agent điều phối toàn bộ vòng đời phát triển phần mềm (SDLC) một cách tự động, thông minh và tối ưu hóa lượng token tiêu thụ. Dự án tích hợp giao diện dashboard trực quan bằng Streamlit và hỗ trợ đa dạng mô hình ngôn ngữ lớn (LLM).

---

## 📖 Tổng quan dự án

Nền tảng này đóng vai trò như một **AI Factory**, tự động hóa toàn bộ các bước trong quy trình phát triển phần mềm chuẩn mực từ khâu tiếp nhận yêu cầu nghiệp vụ, phân tích tác động, thiết kế kiến trúc, lập trình code đề xuất, kiểm định chất lượng QA/QC cho đến phát hành staging/production và cập nhật tài liệu sống.

Bằng cách sử dụng cơ chế **Digital Twin** (bản sao số của dự án được lưu vào cơ sở dữ liệu Vector DB dưới dạng embeddings), hệ thống có khả năng tìm kiếm ngữ nghĩa theo thời gian thực (RAG). Điều này giúp chỉ nạp những phần code thực sự liên quan đến yêu cầu vào ngữ cảnh của LLM, giảm thiểu đáng kể chi phí token và tăng độ chính xác trong xử lý logic.

---

## ✨ Các tính năng nổi bật

- **Tự động xây dựng Digital Twin**: Phân tích toàn bộ mã nguồn của dự án mục tiêu và index vào **ChromaDB** cục bộ để phục vụ truy vấn ngữ nghĩa ngữ cảnh (semantic RAG).
- **Multi-Agent Orchestration**: Phối hợp chuỗi hành động khép kín giữa các Agent chuyên trách ở từng bước của quy trình SDLC.
- **Cơ chế Phê duyệt thông qua các Cổng Kiểm soát (Gate-based Human-in-the-loop)**: Người dùng có toàn quyền kiểm tra, phản hồi và duyệt các sản phẩm trung gian trước khi chuyển qua bước tiếp theo.
- **Tự động sửa lỗi (Self-Correction / Self-Healing)**: Khi chạy bước kiểm thử/chất lượng code thất bại, phản hồi chi tiết từ lỗi sẽ được gửi ngược lại cho Coder Agent tự động chỉnh sửa (hỗ trợ tối đa 3 lượt retry).
- **Tích hợp mô hình linh hoạt (Multi-LLM Support)**: Cho phép chuyển đổi linh hoạt trên giao diện:
  - **Gemini**: 1.5, 2.0, 2.5, 3.1, 3.5 Pro/Flash
  - **OpenAI**: GPT-4o, GPT-4o-mini, o1, o3-mini
  - **Anthropic Claude**: Claude 3.5 / 3.7 Sonnet & Haiku
  - **DeepSeek**: DeepSeek V3, DeepSeek R1
- **Quản lý Token và Ước tính chi phí**: Hiển thị tổng số lượng token Input/Output tiêu thụ kèm giá USD thực tế trực quan trên thanh Sidebar.

---

## 🛠️ Kiến trúc luồng xử lý (SDLC Workflow & Gates)

Dưới đây là sơ đồ chi tiết về luồng làm việc 10 bước cùng các Gate phê duyệt tương ứng:

```mermaid
graph TD
    P0["Giai đoạn 0: PHASE_0_INDEXING<br/>(Reverse Engineer & Digital Twin)"] --> G0{"GATE 0<br/>(Duyệt Indexing)"}
    G0 -->|Approved| P1["Bước 1: BƯỚC_1_CONTEXT<br/>(Context Builder)"]
    P1 --> G1{"GATE A<br/>(Duyệt Context)"}
    G1 -->|Approved| P2["Bước 2: BƯỚC_2_REQUIREMENT<br/>(Requirement Agent)"]
    P2 --> G2{"GATE B<br/>(Duyệt BRD)"}
    G2 -->|Approved| P3["Bước 3: BƯỚC_3_IMPACT<br/>(Impact Agent)"]
    P3 --> P4["Bước 4: BƯỚC_4_DESIGN<br/>(Architecture Agent)"]
    P4 --> G3{"GATE C<br/>(Duyệt Thiết kế)"}
    G3 -->|Approved| P5["Bước 5: BƯỚC_5_CODE<br/>(Coder Agent)"]
    P5 --> P6["Bước 6: BƯỚC_6_QUALITY<br/>(Quality Agent & Self-Correction)"]
    P6 --> G4{"GATE D<br/>(Duyệt Quality & Merge)"}
    G4 -->|Approved| P7["Bước 7: BƯỚC_7_STAGING<br/>(Deploy Staging & Smoke Test)"]
    P7 --> G5{"GATE E<br/>(Duyệt Release)"}
    G5 -->|Approved| P8["Bước 8: BƯỚC_8_RELEASE<br/>(Deploy Production)"]
    P8 --> P9["Bước 9: BƯỚC_9_DOCS<br/>(Living Documentation Update)"]
    P9 --> C["HOÀN THÀNH (COMPLETED)"]
    
    style G0 fill:#e6f4ea,stroke:#137333,stroke-width:2px
    style G1 fill:#e6f4ea,stroke:#137333,stroke-width:2px
    style G2 fill:#e6f4ea,stroke:#137333,stroke-width:2px
    style G3 fill:#e6f4ea,stroke:#137333,stroke-width:2px
    style G4 fill:#e6f4ea,stroke:#137333,stroke-width:2px
    style G5 fill:#e6f4ea,stroke:#137333,stroke-width:2px
```

---

## 📂 Danh sách các Agent trong hệ thống

Mỗi Agent trong thư mục [agents](file:///c:/Users/hoannh/Documents/Autonomous-AI-Agent-Platform/agents) đều đảm nhiệm một vai trò cụ thể:

1. **Reverse Engineer Agent ([reverse_engineer.py](file:///c:/Users/hoannh/Documents/Autonomous-AI-Agent-Platform/agents/reverse_engineer.py))**  
   Phân tích cấu trúc thư mục, phát hiện công nghệ, sinh tài liệu đặc tả hệ thống tổng quan (`0_Project_Spec.md`) theo mô hình Map-Reduce để xử lý các dự án có dung lượng code lớn.
2. **Context Builder Agent ([context_builder.py](file:///c:/Users/hoannh/Documents/Autonomous-AI-Agent-Platform/agents/context_builder.py))**  
   Thực hiện tìm kiếm vector trên database ChromaDB của Digital Twin để định vị đúng các file và hàm cần chỉnh sửa liên quan trực tiếp đến yêu cầu tính năng. Kết quả được lưu vào `context.json`.
3. **Requirement Agent ([requirement.py](file:///c:/Users/hoannh/Documents/Autonomous-AI-Agent-Platform/agents/requirement.py))**  
   Nhận yêu cầu thô và ngữ cảnh kỹ thuật, tự động xây dựng tài liệu Nghiệp vụ và Đặc tả yêu cầu BRD (`1_Requirement_BRD.md`) chuyên nghiệp.
4. **Impact Agent ([impact.py](file:///c:/Users/hoannh/Documents/Autonomous-AI-Agent-Platform/agents/impact.py))**  
   Phân tích các tác động có thể xảy ra khi triển khai tính năng lên cơ sở dữ liệu, các API cũ và rủi ro bảo mật hệ thống. Đầu ra là tài liệu `1_Impact_Report.md`.
5. **Architecture Agent ([architecture.py](file:///c:/Users/hoannh/Documents/Autonomous-AI-Agent-Platform/agents/architecture.py))**  
   Thiết kế giải pháp kiến trúc và hệ thống cho tính năng mới. Tự động vẽ các sơ đồ trình tự (Sequence Diagram), sơ đồ dữ liệu (Data Flow) dưới dạng Mermaid. Kết quả lưu tại `3_Architecture_Design.md`.
6. **Coder Agent ([coder.py](file:///c:/Users/hoannh/Documents/Autonomous-AI-Agent-Platform/agents/coder.py))**  
   Sử dụng pipeline phân tích và lập trình, tiến hành sinh ra các đoạn mã sửa đổi cụ thể trên mã nguồn của dự án đích và lưu thành file diff đề xuất `changes.diff`.
7. **Quality Agent ([quality.py](file:///c:/Users/hoannh/Documents/Autonomous-AI-Agent-Platform/agents/quality.py))**  
   Đóng vai trò là QA/QC kiểm duyệt mã nguồn, thực thi kiểm thử và quét lỗi bảo mật, xuất báo cáo `5_MR_Health_Report.md`. Hỗ trợ cơ chế tự động gửi lại feedback cho Coder Agent sửa lỗi khi kiểm thử fail.
8. **DevOps Agent ([devops.py](file:///c:/Users/hoannh/Documents/Autonomous-AI-Agent-Platform/agents/devops.py))**  
   Tích hợp code đề xuất vào dự án đích, thực hiện deploy giả lập lên môi trường Staging và chạy smoke test. Sau khi được duyệt, tiến hành deploy Production và lưu vết báo cáo.
9. **Documentation Agent ([documentation.py](file:///c:/Users/hoannh/Documents/Autonomous-AI-Agent-Platform/agents/documentation.py))**  
   Cập nhật thông tin thay đổi vào tài liệu hệ thống. Chỉ cập nhật phần khác biệt (diff-based living docs) để tránh việc phải viết lại toàn bộ tài liệu từ đầu.

---

## ⚙️ Hướng dẫn cài đặt và cấu hình

### 1. Chuẩn bị môi trường Python

Yêu cầu máy tính cài đặt **Python 3.10+**.

```bash
# Clone repository
git clone https://github.com/huyhoanCShcmuit/Autonomous-AI-Agent-Platform.git
cd Autonomous-AI-Agent-Platform

# Khởi tạo môi trường ảo python venv
python -m venv venv

# Kích hoạt môi trường ảo
# Trên Windows (Command Prompt/PowerShell):
venv\Scripts\activate
# Trên macOS/Linux:
source venv/bin/activate

# Cài đặt các thư viện cần thiết
pip install -r requirements.txt
```

### 2. Cấu hình biến môi trường

Copy file [.env.example](file:///c:/Users/hoannh/Documents/Autonomous-AI-Agent-Platform/.env.example) thành `.env` tại thư mục gốc của dự án:

```bash
cp .env.example .env
```

Mở file `.env` và điền các API Key tương ứng với mô hình bạn muốn sử dụng:

```ini
# Gemini API Key (Bắt buộc cho các tác vụ mặc định của Google Gemini)
GEMINI_API_KEY=your_gemini_api_key_here
GOOGLE_API_KEY=your_gemini_api_key_here

# OpenAI API Key (Cần thiết khi dùng GPT-4o, o1, o3-mini)
OPENAI_API_KEY=your_openai_api_key_here

# Anthropic API Key (Cần thiết khi dùng Claude 3.5/3.7)
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# DeepSeek API Key (Cần thiết khi dùng DeepSeek V3/R1)
DEEPSEEK_API_KEY=your_deepseek_api_key_here
```

---

## 🚀 Hướng dẫn khởi chạy và sử dụng

### 1. Khởi chạy Giao diện Dashboard (Streamlit Web App)

Để khởi chạy dashboard quản trị trực quan của AI Factory, thực hiện lệnh sau trong môi trường ảo:

```bash
streamlit run app_dashboard.py
```

Sau khi khởi chạy thành công, trình duyệt sẽ tự động mở trang quản trị tại địa chỉ mặc định: `http://localhost:8501`.

#### Quy trình thao tác trên Dashboard:
1. **Quản lý Workspace**: Nhập tên workspace mới và chọn đường dẫn thư mục dự án muốn phát triển/phân tích.
2. **Chọn Mô hình AI**: Chọn model xử lý ở sidebar (Gemini, Claude, GPT, DeepSeek).
3. **Phân tích dự án mục tiêu (Giai đoạn 0)**: Nhấn nút phân tích để hệ thống tự động quét mã nguồn và build cơ sở dữ liệu Vector DB.
4. **Nhập yêu cầu tính năng**: Nhập mô tả tính năng cần phát triển tại ô input và bấm gửi.
5. **Tiến trình 10 bước**: Theo dõi tiến trình xử lý từ bước 1 đến bước 9. Tại mỗi Gate, hệ thống sẽ dừng lại để bạn duyệt qua và nhập feedback chỉnh sửa nếu có.

### 2. Khởi chạy bằng Command Line (CLI) cho Giai đoạn 0

Nếu bạn chỉ muốn nhanh chóng phân tích một dự án và sinh tài liệu đặc tả spec hệ thống mà không cần mở dashboard, hãy sử dụng script [run_phase0.py](file:///c:/Users/hoannh/Documents/Autonomous-AI-Agent-Platform/run_phase0.py):

```bash
python run_phase0.py --target-dir "đường_dẫn_dự_án_mục_tiêu" --docs-dir "./system_knowledge_base" --model "gemini-2.5-flash"
```

Các đối số cấu hình khả dụng:
- `--target-dir`: Đường dẫn đến mã nguồn của dự án cần phân tích (mặc định `.`).
- `--db-path`: Nơi lưu trữ vector database (mặc định `./project_vectors`).
- `--docs-dir`: Thư mục đầu ra của tài liệu đặc tả (mặc định `./system_knowledge_base`).
- `--model`: Mô hình LLM sử dụng (mặc định `gemini-2.5-flash`).
- `--profile`: Nhận diện profile dự án (`auto`, `generic`, `python`, `node`, `java-spring`).
- `--no-rebuild-kb`: Bỏ qua việc build lại database tri thức nếu đã tồn tại từ trước.

---

## 📄 Bản quyền và Giấy phép

Dự án này được phát hành dưới Giấy phép MIT. Xem tệp [LICENSE](file:///c:/Users/hoannh/Documents/Autonomous-AI-Agent-Platform/LICENSE) để biết thêm thông tin chi tiết.

Copyright (c) 2026 Nguyễn Huy Hoàn.