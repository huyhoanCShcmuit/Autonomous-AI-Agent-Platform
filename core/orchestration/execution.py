import os
import traceback

from agents.architecture import design_architecture
from agents.coder import run_coding
from agents.context_builder import build_context
from agents.devops import merge_proposed_changes, run_production_release, run_staging_deploy
from agents.documentation import update_living_docs
from agents.impact import analyze_impact
from agents.quality import run_quality_check
from agents.requirement import analyze_requirement
from agents.reverse_engineer import run_phase0
from core.orchestration.state_store import log_event, save_state


def get_runs_dir(project_path_raw):
    if not project_path_raw:
        return ""
    if ";" in project_path_raw:
        proj_path = project_path_raw.split(";")[0].strip()
    elif "," in project_path_raw:
        proj_path = project_path_raw.split(",")[0].strip()
    else:
        proj_path = project_path_raw.strip()
    project_name = os.path.basename(proj_path.rstrip("/\\"))
    mcp_tool_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(mcp_tool_dir, ".sdlc_runs", project_name)


def run_step(step_name, state):
    proj_paths_raw = state.get("project_path", os.path.abspath("."))
    if ";" in proj_paths_raw:
        proj_paths = [p.strip() for p in proj_paths_raw.split(";") if p.strip()]
    elif "," in proj_paths_raw:
        proj_paths = [p.strip() for p in proj_paths_raw.split(",") if p.strip()]
    else:
        proj_paths = [proj_paths_raw]

    main_path = proj_paths[0]
    runs_dir = get_runs_dir(proj_paths_raw)
    db_path = os.path.join(runs_dir, "project_vectors")
    docs_dir = os.path.join(runs_dir, "system_knowledge_base")
    proposed_dir = os.path.join(runs_dir, "proposed")
    reports_dir = os.path.join(runs_dir, "impact_reports")

    log_event(state, f"🔄 Bắt đầu chạy step: {step_name} trên {proj_paths_raw}...")

    try:
        if step_name == "PHASE_0_INDEXING":
            run_phase0(target_dir=proj_paths_raw, db_path=db_path, docs_dir=docs_dir, collection_name="sdlc_code_base", model_name="gemini-2.5-flash", n_results=8, rebuild_kb=True, template_fallback=True)
            try:
                log_event(state, "🧠 Đang dùng AI để tự động tạo mô tả tổng quan dự án...")
                ignored_dirs = {".git", "node_modules", ".next", "venv", "__pycache__", ".sdlc_flow", "project_vectors", "dist", "build"}
                files_found = []
                for root, dirs, files_in_dir in os.walk(main_path):
                    dirs[:] = [d for d in dirs if d not in ignored_dirs]
                    for file_name in files_in_dir:
                        files_found.append(os.path.relpath(os.path.join(root, file_name), main_path))
                        if len(files_found) > 100:
                            break
                    if len(files_found) > 100:
                        break

                from core.llm import generate_content_with_retry, get_api_key
                from google import genai

                file_list_str = "\n".join(files_found)
                prompt = f"""
                Bạn là một trợ lý AI phân tích mã nguồn. Dưới đây là danh sách các tệp tin trong dự án '{os.path.basename(main_path)}':
                
                {file_list_str}
                
                Nhiệm vụ: Hãy viết một đoạn mô tả ngắn gọn khoảng 2-3 câu bằng tiếng Việt để giới thiệu tổng quan xem dự án này làm gì, sử dụng các công nghệ, framework chính nào.
                Trả lời súc tích, chuyên nghiệp. Không thêm các lời chào hỏi hay diễn giải dài dòng.
                """
                genai_client = genai.Client(api_key=get_api_key())
                response = generate_content_with_retry(genai_client, contents=prompt, task_name="Generate Project Summary Description", task_type="cheap")
                state["project_description"] = response.text.strip()
                log_event(state, f"🤖 Mô tả dự án tạo bởi AI: {state['project_description']}")
            except Exception as ex:
                state["project_description"] = f"Không thể tự động tạo mô tả: {str(ex)}"

            state["current_step"] = "PHASE_0_INDEXING"
            state["gate_status"]["GATE_INDEX"] = "PENDING"
            state["current_gate"] = "GATE_INDEX_APPROVAL"
            log_event(state, "✅ Đã index tri thức dự án xong. Đang chờ duyệt GATE 0 (Duyệt Indexing).")

        elif step_name == "BƯỚC_1_CONTEXT":
            req = state.get("raw_feature_request")
            if not req:
                log_event(state, "❌ Chưa có Mô tả yêu cầu tính năng.")
                return False
            success = build_context(user_request=req, db_path=db_path, docs_dir=docs_dir)
            if not success:
                log_event(state, "❌ Lỗi khi chạy Context Builder Agent.")
                return False
            state["gate_status"]["GATE_0"] = "PENDING"
            state["current_gate"] = "GATE_0_APPROVAL"
            state["artifacts"]["context_json"] = os.path.join(docs_dir, "context.json")
            log_event(state, "✅ Đã xây dựng xong ngữ cảnh tính năng (Token Optimized). Đang chờ duyệt GATE A (Duyệt Context).")

        elif step_name == "BƯỚC_2_REQUIREMENT":
            req = state.get("raw_feature_request")
            success = analyze_requirement(user_request=req, docs_dir=docs_dir)
            if not success:
                log_event(state, "❌ Lỗi khi chạy Requirement Agent.")
                return False
            state["gate_status"]["GATE_1"] = "PENDING"
            state["current_gate"] = "GATE_1_APPROVAL"
            state["artifacts"]["requirement_brd"] = os.path.join(docs_dir, "1_Requirement_BRD.md")
            log_event(state, "✅ Đã tạo đặc tả yêu cầu BRD thành công. Đang chờ duyệt GATE B (Duyệt BRD).")

        elif step_name == "BƯỚC_3_IMPACT":
            req = state.get("raw_feature_request")
            brd_path = os.path.join(docs_dir, "1_Requirement_BRD.md")
            if os.path.exists(brd_path):
                with open(brd_path, "r", encoding="utf-8") as file:
                    req = file.read()[:1000]
            analyze_impact(user_request=req, output_filename="1_Impact_Report.md", db_path=db_path, reports_dir=reports_dir, docs_dir=docs_dir)
            state["artifacts"]["impact_report"] = os.path.join(reports_dir, "1_Impact_Report.md")
            state["current_step"] = "BƯỚC_4_DESIGN"
            state["current_gate"] = "NONE"
            log_event(state, "✅ Đã hoàn tất đánh giá tác động & phân loại rủi ro. Tự động chuyển qua BƯỚC 4: THIẾT KẾ.")

        elif step_name == "BƯỚC_4_DESIGN":
            success = design_architecture(brd_path=os.path.join(docs_dir, "1_Requirement_BRD.md"), impact_path=os.path.join(reports_dir, "1_Impact_Report.md"), db_path=db_path, docs_dir=docs_dir)
            if not success:
                log_event(state, "❌ Lỗi khi chạy Architecture Agent.")
                return False
            state["gate_status"]["GATE_2"] = "PENDING"
            state["current_gate"] = "GATE_2_APPROVAL"
            state["artifacts"]["architecture_design"] = os.path.join(docs_dir, "3_Architecture_Design.md")
            log_event(state, "✅ Đã xử lý thiết kế kiến trúc (có thể skip nếu rủi ro thấp). Đang chờ duyệt GATE C (Duyệt Thiết kế).")

        elif step_name == "BƯỚC_5_CODE":
            feedback = state.get("quality_feedback", "")
            success = run_coding(design_path=os.path.join(docs_dir, "3_Architecture_Design.md"), output_dir=proposed_dir, target_project_path=proj_paths_raw, feedback=feedback)
            if not success:
                log_event(state, "❌ Lỗi khi chạy Coder Agent.")
                return False
            state["artifacts"]["coder_diff"] = os.path.join(proposed_dir, "changes.diff")
            state["current_step"] = "BƯỚC_6_QUALITY"
            state["current_gate"] = "NONE"
            log_event(state, "✅ Đã lập trình xong code đề xuất. Tự động chuyển qua BƯỚC 6: KIỂM ĐỊNH CHẤT LƯỢNG.")

        elif step_name == "BƯỚC_6_QUALITY":
            is_success, feedback_message = run_quality_check(proposed_dir=proposed_dir, docs_dir=docs_dir)
            state["artifacts"]["quality_report"] = os.path.join(docs_dir, "5_MR_Health_Report.md")
            if not is_success and state.get("code_retry_count", 0) < 3:
                state["code_retry_count"] = state.get("code_retry_count", 0) + 1
                state["quality_feedback"] = feedback_message
                state["gate_status"]["GATE_3"] = "FAILED"
                state["current_gate"] = "GATE_3_APPROVAL"
                log_event(state, f"⚠️ Phản hồi Quality thất bại. Đang chờ kích hoạt Self-Correction (Lần retry {state['code_retry_count']}/3)...")
            else:
                if not is_success:
                    log_event(state, "❌ Đã thử sửa code 3 lần nhưng vẫn thất bại. Yêu cầu con người can thiệp tại Gate D.")
                    state["gate_status"]["GATE_3"] = "FAILED"
                else:
                    state["code_retry_count"] = 0
                    state["quality_feedback"] = ""
                    state["gate_status"]["GATE_3"] = "PENDING"
                state["current_gate"] = "GATE_3_APPROVAL"
                log_event(state, "✅ Đã kiểm thử & quét bảo mật xong. Đang chờ duyệt GATE D (Duyệt Merge & Quality).")

        elif step_name == "BƯỚC_7_STAGING":
            merge_proposed_changes(proposed_dir=proposed_dir, target_project_path=proj_paths_raw)
            run_staging_deploy(docs_dir=docs_dir)
            state["gate_status"]["GATE_4"] = "PENDING"
            state["current_gate"] = "GATE_4_APPROVAL"
            state["artifacts"]["staging_report"] = os.path.join(docs_dir, "6_Staging_Deployment_Report.md")
            log_event(state, "✅ Đã merge code và deploy thành công lên Staging. Đang chờ duyệt GATE E (Duyệt Release).")

        elif step_name == "BƯỚC_8_RELEASE":
            simulate_fail = state.get("release_mode", "success") == "fail"
            success = run_production_release(docs_dir=docs_dir, simulate_failure=simulate_fail)
            state["artifacts"]["release_report"] = os.path.join(docs_dir, "7_Production_Deployment_Report.md")
            if success:
                state["current_step"] = "BƯỚC_9_DOCS"
                state["current_gate"] = "NONE"
                log_event(state, "✅ Phát hành Production thành công! Tự động chuyển qua BƯỚC 9: CẬP NHẬT TÀI LIỆU.")
            else:
                state["current_step"] = "BƯỚC_8_RELEASE"
                state["current_gate"] = "NONE"
                log_event(state, "❌ Phát hành Production lỗi! Đã rollback tự động về trạng thái cũ an toàn. Vui lòng xem báo cáo và bấm nút Quay lại Bước 5.")

        elif step_name == "BƯỚC_9_DOCS":
            update_living_docs(target_dir=proj_paths_raw, db_path=db_path, docs_dir=docs_dir, proposed_dir=proposed_dir)
            state["current_step"] = "COMPLETED"
            state["current_gate"] = "NONE"
            log_event(state, "🎉 Đã cập nhật xong Tài liệu sống (Diff-Based). Quy trình kết thúc thành công!")

        save_state(state)
        return True
    except Exception as exc:
        log_event(state, f"❌ Lỗi nghiêm trọng tại step {step_name}: {str(exc)}")
        log_event(state, traceback.format_exc())
        return False
