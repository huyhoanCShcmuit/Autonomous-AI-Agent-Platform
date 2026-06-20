import os
import streamlit as st
import json

# Add workspace root to sys.path if run directly
import sys
from pathlib import Path
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from core.orchestrator import load_state, save_state, run_step, approve_gate, get_state_file_path
from ui.project_analysis import (
    generate_directory_tree,
    generate_ai_project_description_local,
    get_project_package_json,
    get_project_readme,
    get_project_stats,
)
from ui.state.workflow_reset import reset_from_step
from ui.state.workspace_store import (
    COST_STATS_FILE,
    GLOBAL_PROJECTS_FILE,
    load_global_projects,
    read_cost_stats,
    save_global_projects,
)
from ui.components.gate_checklist import render_gate_0_checklist_ui
from ui.components.markdown_viewer import read_md_file, render_md_with_mermaid
from ui.components.spec_pdf_button import render_spec_pdf_button
from ui.components.workflow_overview import WORKFLOW_STEPS, render_workflow_overview
from ui.styles import CSS_STYLES
from ui.i18n import t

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
    mcp_tool_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(mcp_tool_dir, ".sdlc_runs", project_name)


def run_dashboard():
    # ----------------- CUSTOM UI THEME -----------------
    st.markdown(CSS_STYLES, unsafe_allow_html=True)

    # Khởi tạo state global
    global_data = load_global_projects()
    active_ws_id = global_data.get("active_workspace_id")

    all_workspaces = global_data.get("workspaces", [])
    active_ws = next((ws for ws in all_workspaces if ws["id"] == active_ws_id), None)

    if active_ws and active_ws["paths"]:
        active_project_dir = active_ws["paths"][0]
        state = load_state(active_project_dir)
        state["project_path"] = ";".join(active_ws["paths"])
        
        # Tự động refresh khi file sdlc_state.json thay đổi
        file_path = get_state_file_path(active_project_dir)
        if os.path.exists(file_path):
            initial_mtime = os.path.getmtime(file_path)
            if "last_state_mtime" not in st.session_state or st.session_state["last_state_mtime"] == 0.0:
                st.session_state["last_state_mtime"] = initial_mtime

        @st.fragment(run_every=2)
        def state_updater():
            file_path = get_state_file_path(active_project_dir)
            if os.path.exists(file_path):
                current_mtime = os.path.getmtime(file_path)
                if current_mtime > st.session_state.get("last_state_mtime", 0.0):
                    import time
                    time.sleep(0.1)  # Chờ hoàn tất ghi file
                    st.session_state["last_state_mtime"] = os.path.getmtime(file_path)
                    st.rerun()
        
        state_updater()
    else:
        state = {
            "project_path": "",
            "current_step": "PHASE_0_INDEXING",
            "current_gate": "NONE",
            "gate_status": {
                "GATE_INDEX": "NONE",
                "GATE_0": "NONE", "GATE_1": "NONE", "GATE_2": "NONE", "GATE_3": "NONE", "GATE_4": "NONE"
            },
            "raw_feature_request": "",
            "logs": [],
            "artifacts": {
                "digital_twin": [], "context_json": None, "requirement_brd": None, "impact_report": None,
                "architecture_design": None, "coder_diff": None, "quality_report": None, "staging_report": None, "release_report": None
            },
            "lang": "vi"
        }

    # Vá lỗi cache Streamlit: Đảm bảo state luôn đủ key
    default_state = {
        "project_path": "",
        "current_step": "PHASE_0_INDEXING",
        "current_gate": "NONE",
        "gate_status": {
            "GATE_INDEX": "NONE",
            "GATE_0": "NONE", "GATE_1": "NONE", "GATE_2": "NONE", "GATE_3": "NONE", "GATE_4": "NONE"
        },
        "raw_feature_request": "",
        "logs": [],
        "artifacts": {
            "digital_twin": [], "context_json": None, "requirement_brd": None, "impact_report": None,
            "architecture_design": None, "coder_diff": None, "quality_report": None, "staging_report": None, "release_report": None
        },
        "lang": "vi"
    }
    for k, v in default_state.items():
        if k not in state:
            state[k] = v

    # ----------------- SIDEBAR -----------------
    st.sidebar.title("AI Factory v3.0")
    
    # Ngôn ngữ
    lang_options = {"Tiếng Việt": "vi", "日本語": "ja"}
    saved_lang = state.get("lang", "vi")
    default_lang_idx = 0 if saved_lang == "vi" else 1
    selected_lang_label = st.sidebar.selectbox(
        "🌐 Ngôn ngữ / 言語:",
        options=list(lang_options.keys()),
        index=default_lang_idx,
        key="lang_selector_ui"
    )
    lang = lang_options[selected_lang_label]
    if lang != saved_lang:
        state["lang"] = lang
        save_state(state)
        st.rerun()

    st.sidebar.caption("Token-Optimized SDLC Platform")

    # Hiển thị thống kê Token Cost ở Sidebar
    st.sidebar.subheader(t("token_mgmt", lang))
    stats = read_cost_stats()
    col_in, col_out = st.sidebar.columns(2)
    with col_in:
        st.metric("Input Tokens", f"{stats.get('total_input_tokens', 0):,}")
    with col_out:
        st.metric("Output Tokens", f"{stats.get('total_output_tokens', 0):,}")
    st.sidebar.metric(t("cost_usd_est", lang), f"${stats.get('total_cost_usd', 0.0):.5f}")
    
    st.sidebar.subheader(t("ai_config", lang))
    model_options = {
        "Gemini 3.5 Flash (Thế hệ mới nhất)": "gemini-3.5-flash",
        "Gemini 3.1 Pro (Reasoning & Code nâng cao)": "gemini-3.1-pro-preview",
        "Gemini 3.1 Flash Lite (Siêu nhanh & Tiết kiệm)": "gemini-3.1-flash-lite",
        "Gemini 2.5 Flash (Nhanh & Tối ưu)": "gemini-2.5-flash",
        "Gemini 2.5 Pro (Thông minh & Chi tiết)": "gemini-2.5-pro",
        "Gemini 2.0 Flash (Thế hệ mới)": "gemini-2.0-flash",
        "Gemini 2.0 Pro (Bản thử nghiệm)": "gemini-2.0-pro-exp-02-05",
        "Gemini 1.5 Flash (Legacy)": "gemini-1.5-flash",
        "Gemini 1.5 Pro (Legacy)": "gemini-1.5-pro",
        "OpenAI GPT-4o (Đa năng & Mạnh mẽ)": "gpt-4o",
        "OpenAI GPT-4o-mini (Siêu nhanh & Tiết kiệm)": "gpt-4o-mini",
        "OpenAI o1 (Suy luận chuyên sâu)": "o1",
        "OpenAI o3-mini (Suy luận nhanh)": "o3-mini",
        "Anthropic Claude 3.7 Sonnet (Mới nhất)": "claude-3-7-sonnet-latest",
        "Anthropic Claude 3.7 Haiku (Mới nhất)": "claude-3-7-haiku-latest",
        "Anthropic Claude 3.5 Sonnet (Legacy)": "claude-3-5-sonnet-latest",
        "Anthropic Claude 3.5 Haiku (Legacy)": "claude-3-5-haiku-latest",
        "DeepSeek V3 (Thông minh & Giá tốt)": "deepseek-chat",
        "DeepSeek R1 (Suy luận logic đỉnh cao)": "deepseek-reasoner"
    }
    # Lấy model đã lưu hoặc mặc định
    default_model_idx = 0
    saved_model = state.get("selected_model", "gemini-2.5-flash")
    for i, m_name in enumerate(model_options.values()):
        if m_name == saved_model:
            default_model_idx = i
            break

    selected_model_label = st.sidebar.selectbox(
        t("ai_model_label", lang),
        options=list(model_options.keys()),
        index=default_model_idx,
        key="model_selector"
    )
    selected_model = model_options[selected_model_label]
    if selected_model != saved_model:
        state["selected_model"] = selected_model
        save_state(state)
        st.rerun()

    os.environ["GEMINI_MODEL_NAME"] = selected_model

    st.sidebar.subheader(t("ws_mgmt", lang))

    # Form thêm Workspace mới
    with st.sidebar.expander(t("create_ws", lang), expanded=False):
        new_ws_name = st.text_input(t("ws_name", lang), key="new_ws_name")
        if st.button(t("create_btn", lang), key="create_ws_btn", use_container_width=True, type="primary"):
            if new_ws_name.strip():
                import uuid
                new_id = str(uuid.uuid4())
                new_ws = {"id": new_id, "name": new_ws_name.strip(), "paths": []}
                all_workspaces.append(new_ws)
                global_data["workspaces"] = all_workspaces
                global_data["active_workspace_id"] = new_id
                save_state({"project_path": "", "lang": lang})
                
                with open(GLOBAL_PROJECTS_FILE, "w", encoding="utf-8") as f:
                    json.dump(global_data, f, indent=2, ensure_ascii=False)
                st.rerun()

    if all_workspaces:
        try:
            idx = next((i for i, ws in enumerate(all_workspaces) if ws["id"] == active_ws_id), 0)
        except Exception:
            idx = 0
            
        ws_ids = [ws["id"] for ws in all_workspaces]
        ws_map = {ws["id"]: ws for ws in all_workspaces}
        
        selected_ws_id = st.sidebar.selectbox(
            t("active_ws_label", lang),
            options=ws_ids,
            index=idx,
            format_func=lambda x: ws_map[x]["name"] if x in ws_map else x,
            key="ws_selector"
        )
        selected_ws = ws_map.get(selected_ws_id)
        
        if selected_ws and selected_ws["id"] != active_ws_id:
            global_data["active_workspace_id"] = selected_ws["id"]
            with open(GLOBAL_PROJECTS_FILE, "w", encoding="utf-8") as f:
                json.dump(global_data, f, indent=2, ensure_ascii=False)
            st.rerun()
            
        st.sidebar.markdown(f"**{t('folder_belong', lang)} {selected_ws['name']}**")
        
        current_paths = selected_ws["paths"]
        for p_idx, path in enumerate(current_paths):
            col_lbl, col_del = st.sidebar.columns([5, 1], vertical_alignment="center")
            with col_lbl:
                folder_name = os.path.basename(path) or path
                st.markdown(f"`{folder_name}`")
            with col_del:
                if st.button("X", key=f"del_path_{selected_ws['id']}_{p_idx}", help=t("del_path_help", lang)):
                    current_paths.remove(path)
                    for ws in global_data.get("workspaces", []):
                        if ws["id"] == selected_ws["id"]:
                            ws["paths"] = current_paths
                            break
                    with open(GLOBAL_PROJECTS_FILE, "w", encoding="utf-8") as f:
                        json.dump(global_data, f, indent=2, ensure_ascii=False)
                    
                    if selected_ws["id"] == active_ws_id:
                        state["project_path"] = ";".join(current_paths)
                        save_state(state)
                    st.rerun()
                    
        def _persist_workspace_paths(paths):
            for ws in global_data.get("workspaces", []):
                if ws["id"] == selected_ws["id"]:
                    ws["paths"] = paths
                    break
            save_global_projects(global_data)

            if selected_ws["id"] == active_ws_id:
                state["project_path"] = ";".join(paths)
                save_state(state)

        def _normalize_folder_path(raw_path: str) -> str:
            cleaned = raw_path.strip().strip('"').strip("'")
            cleaned = os.path.expanduser(cleaned)
            cleaned = os.path.abspath(cleaned)
            return cleaned

        def _add_folder_to_workspace(raw_path: str):
            if not raw_path or not raw_path.strip():
                st.sidebar.warning("Bạn chưa chọn hoặc nhập đường dẫn thư mục.")
                return
            folder_path = _normalize_folder_path(raw_path)
            if not os.path.isdir(folder_path):
                st.sidebar.error("X Đường dẫn không phải thư mục.")
                return
            normalized_current_paths = [_normalize_folder_path(p) for p in current_paths]
            if folder_path in normalized_current_paths:
                st.sidebar.info("Thư mục này đã có trong Khu làm việc.")
                return
            current_paths.append(folder_path)
            try:
                _persist_workspace_paths(current_paths)
            except Exception as e:
                st.sidebar.error(f"X Lỗi khi lưu cấu hình: {e}")
                return
            st.sidebar.success("Đã thêm thư mục.")
            st.rerun()

        if st.sidebar.button(t("select_proj_folder", lang), key="add_folder_btn", use_container_width=True):
            import subprocess
            import sys
            script = r"""import os
import sys
try:
    import tkinter as tk
    from tkinter import filedialog
    root = tk.Tk()
    root.withdraw()
    root.update()
    root.attributes("-topmost", True)
    path = filedialog.askdirectory(parent=root, title="Chọn thư mục")
    root.destroy()
    if path:
        print(os.path.abspath(path))
except Exception as exc:
    print(f"TK_ERROR::{exc}", file=sys.stderr)
"""
            try:
                result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=120)
                selected_folder = result.stdout.strip()
                if result.returncode != 0 or result.stderr.strip().startswith("TK_ERROR::"):
                    st.sidebar.warning("Không mở được hộp thoại chọn thư mục.")
                elif selected_folder:
                    _add_folder_to_workspace(selected_folder)
            except Exception as e:
                st.sidebar.error(f"X Lỗi: {e}")

        if st.sidebar.button(t("delete_ws_btn", lang), key="delete_ws_btn", use_container_width=True):
            all_workspaces = [ws for ws in all_workspaces if ws["id"] != selected_ws["id"]]
            global_data["workspaces"] = all_workspaces
            global_data["active_workspace_id"] = all_workspaces[0]["id"] if all_workspaces else None
            with open(GLOBAL_PROJECTS_FILE, "w", encoding="utf-8") as f:
                json.dump(global_data, f, indent=2, ensure_ascii=False)
            st.rerun()
    else:
        st.sidebar.info(t("no_ws", lang))

    # ----------------- WORKFLOW STEPS LIST v3.0 -----------------
    steps_list = WORKFLOW_STEPS

    real_current_step = state["current_step"]
    current_index = -1
    for i, (_, step_id) in enumerate(steps_list):
        if step_id == real_current_step:
            current_index = i
            break
    if real_current_step == "COMPLETED":
        current_index = len(steps_list)

    if "view_step" in st.query_params:
        st.session_state["view_step"] = st.query_params["view_step"]

    if "view_step" not in st.session_state:
        st.session_state["view_step"] = real_current_step

    if "prev_real_current_step" not in st.session_state:
        st.session_state["prev_real_current_step"] = real_current_step

    if st.session_state.get("prev_real_current_step") != real_current_step:
        st.session_state["view_step"] = real_current_step
        st.session_state["prev_real_current_step"] = real_current_step

    # Clamp view_step to not be in the future (status "Chờ")
    view_step_idx = -1
    for i, (_, step_id) in enumerate(steps_list):
        if step_id == st.session_state.get("view_step"):
            view_step_idx = i
            break
    if view_step_idx > current_index and current_index != -1:
        st.session_state["view_step"] = real_current_step

    view_step = st.session_state["view_step"]
    st.query_params["view_step"] = view_step

    view_step_label = next((lbl for lbl, sid in steps_list if sid == view_step), "Hoàn thành")
    if view_step == "COMPLETED":
        view_step_label = "Hoàn thành (COMPLETED)"
    else:
        view_step_label = f"{view_step_label} ({view_step})"

    # ----------------- MAIN CONTENT -----------------
    st.title(t("title", lang))
    st.caption(t("caption", lang))
    render_workflow_overview(steps_list, current_index)

    if not state.get("project_path", "").strip():
        st.warning(t("project_folder_warning", lang))
        st.info(t("project_folder_info", lang))
        st.stop()

    if "pending_run_step" in st.session_state:
        step_to_run, spinner_text = st.session_state.pop("pending_run_step")
        with st.spinner(spinner_text):
            run_step(step_to_run, state)
        st.session_state["view_step"] = state["current_step"]
        st.rerun()

    logs = state.get("logs", [])

    if hasattr(st, "dialog"):
        @st.dialog(t("activity_logs_title", lang), width="large")
        def show_activity_logs():
            st.caption(t("activity_logs_caption", lang))
            if logs:
                log_text = "\n".join(f"> {log}" for log in reversed(logs))
                st.download_button(
                    label=t("download_logs", lang),
                    data=log_text,
                    file_name="sdlc_activity_logs.txt",
                    mime="text/plain",
                    use_container_width=True
                )
                with st.container(height=450):
                    st.code(log_text, language="bash")
            else:
                st.info(t("no_logs", lang))
    else:
        def show_activity_logs():
            st.session_state["show_activity_logs_inline"] = True

    with st.container(border=True):
        action_left, action_mid, action_right = st.columns([1.4, 1.4, 5.2], vertical_alignment="center")
        with action_left:
            if st.button(t("reset_workflow", lang), key="reset_sdlc_workflow_btn", use_container_width=True):
                # Clean cost stats too
                if os.path.exists(COST_STATS_FILE):
                    try:
                        os.remove(COST_STATS_FILE)
                    except:
                        pass
                
                # Xóa các file rác sinh ra từ lần chạy trước
                import shutil
                if active_ws and active_ws["paths"]:
                    proj_root = active_ws["paths"][0]
                    runs_dir = get_runs_dir(proj_root)
                    if os.path.exists(runs_dir):
                        try:
                            shutil.rmtree(runs_dir)
                        except:
                            pass
                                
                state = {
                    "project_path": ";".join(active_ws["paths"]) if active_ws else "",
                    "current_step": "PHASE_0_INDEXING",
                    "current_gate": "NONE",
                    "gate_status": {
                        "GATE_INDEX": "NONE",
                        "GATE_0": "NONE", "GATE_1": "NONE", "GATE_2": "NONE", "GATE_3": "NONE", "GATE_4": "NONE"
                    },
                    "raw_feature_request": "",
                    "logs": [],
                    "artifacts": {
                        "digital_twin": [], "context_json": None, "requirement_brd": None, "impact_report": None,
                        "architecture_design": None, "coder_diff": None, "quality_report": None, "staging_report": None, "release_report": None
                    },
                    "code_retry_count": 0,
                    "quality_feedback": "",
                    "lang": lang
                }
                save_state(state)
                
                # Clear bộ nh�        with action_mid:
            if st.button(t("view_logs", lang), key="open_activity_logs_btn", use_container_width=True):
                show_activity_logs()
        with action_right:
            proj_path_check = state.get("project_path", "").split(";")[0] if state.get("project_path") else "."
            runs_dir = get_runs_dir(state.get("project_path", ""))
            t_docs_dir = os.path.join(runs_dir, "system_knowledge_base") if runs_dir else os.path.join(proj_path_check, "system_knowledge_base")
            chk_exists = os.path.exists(os.path.join(t_docs_dir, "7_Gate0_Approval_Checklist.md"))
            ctx_exists = os.path.exists(os.path.join(t_docs_dir, "context.md"))
            
            c_gate = state.get("current_gate", "NONE")
            g_status = state.get("gate_status", {})
            
            if c_gate == "GATE_INDEX_APPROVAL" and g_status.get("GATE_INDEX") == "PENDING" and chk_exists:
                if st.button(t("approve_gate_0", lang), key="approve_gate_index_btn_top", use_container_width=True, type="primary"):
                    approve_gate("GATE_INDEX", state)
                    st.session_state["view_step"] = state["current_step"]
                    st.rerun()
            elif c_gate == "GATE_0_APPROVAL" and g_status.get("GATE_0") == "PENDING" and ctx_exists:
                if st.button(t("approve_gate_a", lang), key="approve_gate_0_btn_top", use_container_width=True, type="primary"):
                    approve_gate("GATE_0", state)
                    st.session_state["view_step"] = state["current_step"]
                    st.rerun()
            elif c_gate == "GATE_1_APPROVAL" and g_status.get("GATE_1") == "PENDING":
                if st.button(t("approve_gate_b", lang), key="approve_gate_1_btn_top", use_container_width=True, type="primary"):
                    approve_gate("GATE_1", state)
                    st.session_state["view_step"] = state["current_step"]
                    st.rerun()
            elif c_gate == "GATE_2_APPROVAL" and g_status.get("GATE_2") == "PENDING":
                if st.button(t("approve_gate_c", lang), key="approve_gate_2_btn_top", use_container_width=True, type="primary"):
                    approve_gate("GATE_2", state)
                    st.session_state["view_step"] = state["current_step"]
                    st.rerun()
            elif c_gate == "GATE_3_APPROVAL" and g_status.get("GATE_3") == "PENDING":
                if st.button(t("approve_gate_d", lang), key="approve_gate_3_btn_top", use_container_width=True, type="primary"):
                    approve_gate("GATE_3", state)
                    st.session_state["view_step"] = state["current_step"]
                    st.rerun()
            elif c_gate == "GATE_4_APPROVAL" and g_status.get("GATE_4") == "PENDING":
                if st.button(t("approve_gate_e", lang), key="approve_gate_4_btn_top", use_container_width=True, type="primary"):
                    approve_gate("GATE_4", state)
                    st.session_state["view_step"] = state["current_step"]
                    st.rerun()
            else:
                st.button(t("no_pending_gate", lang), key="no_pending_gate_btn_top", disabled=True, use_container_width=True)
 
    if st.session_state.get("show_activity_logs_inline"):
        with st.expander(t("activity_logs_title", lang), expanded=True):
            if logs:
                log_text = "\n".join(f"> {log}" for log in reversed(logs))
                st.download_button(
                    label=t("download_logs", lang),
                    data=log_text,
                    file_name="sdlc_activity_logs.txt",
                    mime="text/plain",
                    use_container_width=True
                )
                with st.container(height=450):
                    st.code(log_text, language="bash")

    col_main = st.container()

    with col_main:


        current_step = view_step

        if current_step == "PHASE_0_INDEXING":
            st.header("Giai đoạn 0: Knowledge Indexing (Quét & Vector hóa tri thức)")
            proj_root = state.get("project_path", "").split(";")[0] if state.get("project_path") else "."
            runs_dir = get_runs_dir(state.get("project_path", ""))
            target_docs_dir = os.path.join(runs_dir, "system_knowledge_base") if runs_dir else os.path.join(proj_root, "system_knowledge_base")
            checklist_exists = os.path.exists(os.path.join(target_docs_dir, "7_Gate0_Approval_Checklist.md"))
            tab_spec, tab_overview = st.tabs(["📋 Đặc tả Kỹ thuật (Project Spec)", "📁 Tổng quan & Cây thư mục"])
            
            with tab_spec:
                spec_path = os.path.join(target_docs_dir, "0_Project_Spec.md")
                
                # Nút hành động AI
                with st.container(border=True):
                    st.subheader("Hành động của AI")
                    btn_label = "Khởi chạy lại Indexing Agent" if real_current_step != "PHASE_0_INDEXING" else "Khởi chạy Indexing Agent"
                    if st.button(btn_label, key="run_rev_eng_btn", use_container_width=True, type="primary"):
                        if real_current_step != "PHASE_0_INDEXING":
                            reset_from_step("PHASE_0_INDEXING", state)
                        st.session_state["pending_run_step"] = ("PHASE_0_INDEXING", "Đang kết nối Vector DB & index mã nguồn dự án...")
                        st.session_state["view_step"] = "PHASE_0_INDEXING"
                        st.rerun()

                if os.path.exists(spec_path):
                    try:
                        with open(spec_path, "r", encoding="utf-8", errors="ignore") as f:
                            spec_content = f.read()
                    except Exception as e:
                        st.error(f"Lỗi khi đọc file đặc tả: {str(e)}")
                        spec_content = ""
                    
                    st.markdown("---")
                    col_spec_left, col_spec_right = st.columns([8, 2], vertical_alignment="center")
                    with col_spec_left:
                        edit_mode = st.toggle("✏️ Chỉnh sửa đặc tả", key="edit_project_spec_toggle")
                    with col_spec_right:
                        render_spec_pdf_button(spec_content)
 
                    if edit_mode:
                        new_spec_content = st.text_area(
                            "Nội dung Đặc tả Kỹ thuật (Markdown):",
                            value=spec_content,
                            height=550,
                            key="project_spec_textarea"
                        )
                        if st.button("Lưu thay đổi 💾", key="save_project_spec_btn", type="primary", use_container_width=True):
                            try:
                                with open(spec_path, "w", encoding="utf-8") as f:
                                    f.write(new_spec_content)
                                st.success("Đã lưu đặc tả kỹ thuật thành công! 🎉")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Lỗi khi lưu file đặc tả: {str(e)}")
                    else:
                        with st.container(height=600, border=True):
                            render_md_with_mermaid(spec_content, height=550)
                else:
                    st.info("💡 Chưa có tài liệu đặc tả dự án. Vui lòng bấm nút 'Khởi chạy Indexing Agent' phía trên để AI tự động phân tích và sinh đặc tả kỹ thuật dự án.")
                
                
                if checklist_exists:
                    st.markdown("---")
                    st.subheader("Bản tin Tri thức Số (Gate 0 Checklist)")
                    render_gate_0_checklist_ui(os.path.join(target_docs_dir, "7_Gate0_Approval_Checklist.md"))

            with tab_overview:
                project_paths = [p.strip() for p in state.get("project_path", "").split(";") if p.strip()]
                if not project_paths:
                    project_paths = ["."]

                for idx, proj_path in enumerate(project_paths):
                    if os.path.exists(proj_path):
                        folder_name = os.path.basename(proj_path) or proj_path
                        st.subheader(f"📂 Thư mục: {folder_name}")
                        
                        total_files, total_size, file_types = get_project_stats(proj_path)
                        
                        # Thông số cơ bản của dự án
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Đường dẫn", proj_path)
                        with col2:
                            st.metric("Tổng Số Tệp", f"{total_files:,}")
                        with col3:
                            size_mb = total_size / (1024 * 1024)
                            if size_mb >= 1.0:
                                st.metric("Dung lượng", f"{size_mb:.2f} MB")
                            else:
                                st.metric("Dung lượng", f"{total_size / 1024:.1f} KB")

                        # Cấu hình Package (NodeJS) nếu có
                        pkg_data = get_project_package_json(proj_path)
                        if pkg_data:
                            st.markdown("**Cấu hình Package (NodeJS):**")
                            pkg_desc = pkg_data.get('description', '').strip()
                            if pkg_desc and pkg_desc.upper() != 'N/A':
                                col_p1, col_p2, col_p3 = st.columns(3)
                                with col_p1:
                                    st.markdown(f"📦 **Tên:** `{pkg_data.get('name', 'N/A')}`")
                                with col_p2:
                                    st.markdown(f"🏷️ **Phiên bản:** `{pkg_data.get('version', 'N/A')}`")
                                with col_p3:
                                    st.markdown(f"📝 **Mô tả:** {pkg_desc}")
                            else:
                                col_p1, col_p2 = st.columns(2)
                                with col_p1:
                                    st.markdown(f"📦 **Tên:** `{pkg_data.get('name', 'N/A')}`")
                                with col_p2:
                                    st.markdown(f"🏷️ **Phiên bản:** `{pkg_data.get('version', 'N/A')}`")

                        # Cây thư mục
                        with st.expander(f"🌳 Xem Cây Thư mục của {folder_name}", expanded=False):
                            tree_str = generate_directory_tree(proj_path, max_depth=3)
                            st.code(tree_str, language="text")
                        
                        if idx < len(project_paths) - 1:
                            st.markdown("---")

        elif current_step == "BƯỚC_1_CONTEXT":
            st.header("Bước 1: Context Builder Agent (Xây dựng Ngữ cảnh tối ưu)")
            st.write("Mục tiêu: AI tự phân tích yêu cầu thô, tìm kiếm ngữ nghĩa và dependency để gói gọn 10-30 file liên quan nhất.")
            
            proj_root = state.get("project_path", "").split(";")[0] if state.get("project_path") else "."
            runs_dir = get_runs_dir(state.get("project_path", ""))
            target_docs_dir = os.path.join(runs_dir, "system_knowledge_base") if runs_dir else os.path.join(proj_root, "system_knowledge_base")
            context_md_path = os.path.join(target_docs_dir, "context.md")
            context_exists = os.path.exists(context_md_path)
            
            with st.container(border=True):
                st.subheader("Hành động của AI")
                if state["gate_status"]["GATE_0"] != "NONE":
                    st.success("Đã phân tích ngữ cảnh xong")
                
                # --- ĐÍNH KÈM TÀI LIỆU (CSV, Excel, Markdown, PDF, Hình ảnh) ---
                uploaded_files = st.file_uploader(
                    "📎 Đính kèm tài liệu tham khảo (CSV, Excel, Markdown, PDF, Hình ảnh):",
                    type=["csv", "xlsx", "xls", "md", "markdown", "pdf", "png", "jpg", "jpeg", "webp"],
                    accept_multiple_files=True,
                    key="context_files_uploader"
                )
                
                # Cache xử lý file trong session state
                if "processed_files_cache" not in st.session_state:
                    st.session_state["processed_files_cache"] = {}
                if "extracted_context_text" not in st.session_state:
                    st.session_state["extracted_context_text"] = ""
                
                current_keys = set()
                has_new_files = False
                new_extractions = []
                
                if uploaded_files:
                    from PIL import Image
                    import io
                    import pandas as pd
                    from pypdf import PdfReader
                    from core.llm import get_api_key
                    from google import genai
                    
                    genai_client = None
                    for f in uploaded_files:
                        cache_key = f"{f.name}_{f.size}"
                        current_keys.add(cache_key)
                        
                        if cache_key in st.session_state["processed_files_cache"]:
                            new_extractions.append(st.session_state["processed_files_cache"][cache_key])
                        else:
                            file_ext = f.name.split(".")[-1].lower()
                            text_extracted = ""
                            images_extracted_info = []
                            
                            with st.spinner(f"Đang phân tích tệp: {f.name}..."):
                                try:
                                    if file_ext in ["csv"]:
                                        df = pd.read_csv(f)
                                        text_extracted = f"### [Bảng dữ liệu CSV: {f.name}]\n" + df.to_markdown(index=False)
                                    elif file_ext in ["xlsx", "xls"]:
                                        df = pd.read_excel(f)
                                        text_extracted = f"### [Bảng dữ liệu Excel: {f.name}]\n" + df.to_markdown(index=False)
                                    elif file_ext in ["md", "markdown"]:
                                        text_extracted = f"### [Tài liệu Markdown: {f.name}]\n" + f.read().decode("utf-8", errors="ignore")
                                    elif file_ext in ["pdf"]:
                                        reader = PdfReader(f)
                                        pdf_text = []
                                        for i, page in enumerate(reader.pages):
                                            pt = page.extract_text()
                                            if pt:
                                                pdf_text.append(pt)
                                        text_extracted = f"### [Tài liệu PDF: {f.name}]\n" + "\n".join(pdf_text)
                                        
                                        # Trích xuất ảnh trong PDF
                                        extracted_images = []
                                        for page_idx, page in enumerate(reader.pages):
                                            for count, img_obj in enumerate(page.images):
                                                img_name = f"{f.name}_trang{page_idx+1}_anh{count+1}_{img_obj.name}"
                                                extracted_images.append((img_name, img_obj.data))
                                        
                                        if extracted_images:
                                            st.info(f"Đã phát hiện {len(extracted_images)} hình ảnh trong PDF {f.name}. Đang trích xuất nội dung ảnh bằng AI...")
                                            for img_name, img_bytes in extracted_images:
                                                try:
                                                    pil_img = Image.open(io.BytesIO(img_bytes))
                                                    if genai_client is None:
                                                        api_key = get_api_key()
                                                        genai_client = genai.Client(api_key=api_key)
                                                    
                                                    desc_prompt = "Mô tả chi tiết nội dung sơ đồ, kiến trúc, bản vẽ hoặc bảng biểu trong ảnh này bằng tiếng Việt."
                                                    res = genai_client.models.generate_content(
                                                        model="gemini-2.5-flash",
                                                        contents=[pil_img, desc_prompt]
                                                    )
                                                    img_desc = res.text.strip()
                                                    images_extracted_info.append(f"- **Hình ảnh trích xuất ({img_name}):** {img_desc}")
                                                except Exception as img_ex:
                                                    images_extracted_info.append(f"- **Hình ảnh trích xuất ({img_name}):** [Không thể phân tích: {str(img_ex)}]")
                                    elif file_ext in ["png", "jpg", "jpeg", "webp"]:
                                        img_bytes = f.read()
                                        pil_img = Image.open(io.BytesIO(img_bytes))
                                        if genai_client is None:
                                            api_key = get_api_key()
                                            genai_client = genai.Client(api_key=api_key)
                                        
                                        desc_prompt = "Mô tả chi tiết nội dung sơ đồ, kiến trúc, bản vẽ hoặc bảng biểu trong ảnh này bằng tiếng Việt."
                                        res = genai_client.models.generate_content(
                                            model="gemini-2.5-flash",
                                            contents=[pil_img, desc_prompt]
                                        )
                                        img_desc = res.text.strip()
                                        text_extracted = f"### [Hình ảnh đính kèm: {f.name}]\n- **Mô tả nội dung:** {img_desc}"
                                except Exception as ex:
                                    text_extracted = f"### [Lỗi xử lý tệp: {f.name}]\nChi tiết lỗi: {str(ex)}"
                            
                            full_content = text_extracted
                            if images_extracted_info:
                                full_content += "\n\n#### [Hình ảnh trích xuất từ tài liệu]\n" + "\n".join(images_extracted_info)
                            st.session_state["processed_files_cache"][cache_key] = full_content
                            new_extractions.append(full_content)
                            has_new_files = True
                
                # Xóa phần tử cache cũ nếu tệp không còn được chọn
                keys_to_delete = [k for k in st.session_state["processed_files_cache"] if k not in current_keys]
                if keys_to_delete:
                    for k in keys_to_delete:
                        del st.session_state["processed_files_cache"][k]
                    has_new_files = True
                
                if has_new_files or not uploaded_files:
                    st.session_state["extracted_context_text"] = "\n\n---\n".join(new_extractions) if new_extractions else ""
                
                # Hiển thị bản xem trước ngữ cảnh trích xuất
                if st.session_state.get("extracted_context_text", "").strip():
                    with st.expander("🔍 Xem nội dung & hình ảnh đã trích xuất từ tài liệu", expanded=False):
                        st.caption("Các nội dung này sẽ được tự động đính kèm làm ngữ cảnh khi bạn nhấn nút kích hoạt Agent bên dưới.")
                        st.markdown(st.session_state["extracted_context_text"])
                
                # --- NHẬP YÊU CẦU THỦ CÔNG ---
                with st.form(key="context_builder_form"):
                    raw_req = st.text_area(
                        "Mô tả tính năng mới cần làm:",
                        value=state.get("raw_feature_request", "").split("\n\n## TÀI LIỆU VÀ HÌNH ẢNH ĐÍNH KÈM\n")[0],
                        placeholder="Ví dụ: Thêm cơ chế đăng nhập bằng tài khoản Google...",
                        height=200
                    )
                    btn_label = "Khởi chạy lại Context Builder Agent" if state["gate_status"]["GATE_0"] != "NONE" else "Khởi chạy Context Builder Agent"
                    submit_context = st.form_submit_button(btn_label, use_container_width=True, type="primary")
                    if submit_context:
                        if raw_req.strip():
                            final_req = raw_req
                            if st.session_state.get("extracted_context_text", "").strip():
                                final_req += "\n\n## TÀI LIỆU VÀ HÌNH ẢNH ĐÍNH KÈM\n" + st.session_state["extracted_context_text"]
                            
                            if state["gate_status"]["GATE_0"] != "NONE":
                                reset_from_step("BƯỚC_1_CONTEXT", state)
                            state["raw_feature_request"] = final_req
                            save_state(state)
                            st.session_state["pending_run_step"] = ("BƯỚC_1_CONTEXT", "Context Builder đang đóng gói file và phân tích dependency...")
                            st.session_state["view_step"] = "BƯỚC_1_CONTEXT"
                            st.rerun()
                        else:
                            st.warning("Vui lòng nhập mô tả.")
            
            st.markdown("---")
            if context_exists:
                st.subheader("Báo cáo Ngữ cảnh Tính năng")
                md_content = read_md_file(context_md_path)
                with st.container(height=500, border=True):
                    render_md_with_mermaid(md_content)

        elif current_step == "BƯỚC_2_REQUIREMENT":
            st.header("Bước 2: Requirement Agent (Đặc tả Yêu cầu Tối ưu)")
            st.write("Mục tiêu: Sinh tài liệu BRD súc tích chỉ tập trung vào Acceptance Criteria và ràng buộc, tiết kiệm token.")
            
            with st.container(border=True):
                st.subheader("Hành động của AI")
                if state["gate_status"]["GATE_1"] != "NONE":
                    st.success("Đã đặc tả xong yêu cầu")
                
                btn_label = "Khởi chạy lại Requirement Agent" if state["gate_status"]["GATE_1"] != "NONE" else "Kích hoạt Requirement Agent"
                if st.button(btn_label, key="run_req_btn", use_container_width=True, type="primary"):
                    if state["gate_status"]["GATE_1"] != "NONE":
                        reset_from_step("BƯỚC_2_REQUIREMENT", state)
                    st.session_state["pending_run_step"] = ("BƯỚC_2_REQUIREMENT", "Requirement Agent đang tạo BRD tối ưu...")
                    st.session_state["view_step"] = "BƯỚC_2_REQUIREMENT"
                    st.rerun()

            st.markdown("---")
            if state["gate_status"]["GATE_1"] != "NONE":
                with st.container(border=True):
                    st.subheader("Business Requirement Document (BRD)")
                    brd_content = read_md_file(state["artifacts"]["requirement_brd"])
                    with st.container(height=500, border=True):
                        render_md_with_mermaid(brd_content)

        elif current_step == "BƯỚC_3_IMPACT":
            st.header("Bước 3: Impact Analysis Agent (Phân loại rủi ro nghiệp vụ)")
            st.write("Mục tiêu: Tự động phân loại rủi ro (Low/Medium/High/Critical). Nếu rủi ro Low (như UI/CSS), hệ thống sẽ bỏ qua bước thiết kế.")
            
            with st.container(border=True):
                st.subheader("Hành động của AI")
                if state["artifacts"]["impact_report"]:
                    st.success("Đã hoàn tất đánh giá tác động")
                
                btn_label = "Khởi chạy lại Impact & Risk Agent" if state["artifacts"]["impact_report"] else "Khởi chạy Impact & Risk Agent"
                if st.button(btn_label, key="run_impact_btn", use_container_width=True, type="primary"):
                    if state["artifacts"]["impact_report"]:
                        reset_from_step("BƯỚC_3_IMPACT", state)
                    st.session_state["pending_run_step"] = ("BƯỚC_3_IMPACT", "Agent đang đánh giá rủi ro...")
                    st.session_state["view_step"] = "BƯỚC_3_IMPACT"
                    st.rerun()
            
            st.markdown("---")
            if state["artifacts"]["impact_report"]:
                with st.container(border=True):
                    st.subheader("Báo cáo đánh giá rủi ro tác động")
                    impact_content = read_md_file(state["artifacts"]["impact_report"])
                    with st.container(height=500, border=True):
                        render_md_with_mermaid(impact_content)

        elif current_step == "BƯỚC_4_DESIGN":
            st.header("Bước 4: Architecture Agent (Thiết kế Kiến trúc có điều kiện)")
            st.write("Mục tiêu: Kiến trúc sư AI thiết kế Data model, API Contract và sơ đồ Sequence. Chỉ chạy khi rủi ro cao.")
            
            with st.container(border=True):
                st.subheader("Hành động của AI")
                if state["gate_status"]["GATE_2"] != "NONE":
                    st.success("Đã xử lý thiết kế")
                
                btn_label = "Khởi chạy lại Architecture Design" if state["gate_status"]["GATE_2"] != "NONE" else "Kích hoạt Architecture Design"
                if st.button(btn_label, key="run_arch_btn", use_container_width=True, type="primary"):
                    if state["gate_status"]["GATE_2"] != "NONE":
                        reset_from_step("BƯỚC_4_DESIGN", state)
                    st.session_state["pending_run_step"] = ("BƯỚC_4_DESIGN", "Architecture Agent đang xử lý...")
                    st.session_state["view_step"] = "BƯỚC_4_DESIGN"
                    st.rerun()

            st.markdown("---")
            if state["gate_status"]["GATE_2"] != "NONE":
                with st.container(border=True):
                    st.subheader("Tài liệu Thiết kế chi tiết")
                    design_content = read_md_file(state["artifacts"]["architecture_design"])
                    with st.container(height=500, border=True):
                        render_md_with_mermaid(design_content)

        elif current_step == "BƯỚC_5_CODE":
            st.header("Bước 5: Coder Agent (Sinh patch thay đổi)")
            st.write("Mục tiêu: Nhận BRD và Thiết kế để tạo bản cập nhật tối ưu dưới dạng git diff, không sửa đổi lây lan.")
            
            # Hiển thị cảnh báo nếu đang trong vòng lặp Self-Correction từ Bước 6
            feedback = state.get("quality_feedback", "")
            retry_count = state.get("code_retry_count", 0)
            if feedback and retry_count > 0:
                st.error(f"⚠️ **KIỂM ĐỊNH THẤT BẠI TỪ BƯỚC 6 (Lần {retry_count}/3)**\n\nHệ thống sẽ tự động cung cấp phản hồi lỗi dưới đây cho Coder Agent để tiến hành sửa code:\n```text\n{feedback}\n```")
            
            with st.container(border=True):
                st.subheader("Hành động của AI")
                if state["artifacts"]["coder_diff"]:
                    st.success("Đã lập trình xong code đề xuất")
                
                if feedback and retry_count > 0:
                    btn_label = "Tự động Sửa Code (Self-Correction)"
                elif state["artifacts"]["coder_diff"]:
                    btn_label = "Khởi chạy lại Coder Agent"
                else:
                    btn_label = "Khởi chạy Coder Agent"
                
                if st.button(btn_label, key="run_coder_btn", use_container_width=True, type="primary"):
                    if state["artifacts"]["coder_diff"] and not (feedback and retry_count > 0):
                        reset_from_step("BƯỚC_5_CODE", state)
                    st.session_state["pending_run_step"] = ("BƯỚC_5_CODE", "Coder Agent đang lập trình tối ưu...")
                    st.session_state["view_step"] = "BƯỚC_5_CODE"
                    st.rerun()
            
            st.markdown("---")
            if state["artifacts"]["coder_diff"]:
                with st.container(border=True):
                    st.subheader("Mã nguồn đề xuất (Proposed Changes)")
                    diff_content = read_md_file(state["artifacts"]["coder_diff"])
                    st.code(diff_content, language="diff")

        elif current_step == "BƯỚC_6_QUALITY":
            st.header("Bước 6: Quality & Security Reviewer (Kiểm định tích hợp)")
            st.write("Mục tiêu: QA chạy Unit test, Reviewer quét lỗi bảo mật OWASP, phát hiện ảo giác AI (thư viện bịa).")
            
            with st.container(border=True):
                st.subheader("Hành động của AI")
                if state["gate_status"]["GATE_3"] != "NONE" and state["gate_status"]["GATE_3"] != "FAILED":
                    st.success("Đã kiểm định xong")
                
                if state["gate_status"]["GATE_3"] == "NONE":
                    if st.button("Khởi chạy Reviewer Agent", key="run_qa_btn", use_container_width=True, type="primary"):
                        st.session_state["pending_run_step"] = ("BƯỚC_6_QUALITY", "Đang chạy linter, kiểm tra OWASP & check ảo giác...")
                        st.rerun()
                elif state["gate_status"]["GATE_3"] == "FAILED":
                    if state.get("code_retry_count", 0) < 3:
                        st.error("⚠️ KIỂM ĐỊNH KHÔNG ĐẠT. Đã phát hiện lỗi trong mã nguồn!")
                        if st.button("🛠️ Apply Report & Tự động sửa code (Self-Correction)", key="run_self_correction_btn", use_container_width=True, type="primary"):
                            # Trở về Bước 5 và chạy Coder
                            state["current_step"] = "BƯỚC_5_CODE"
                            state["current_gate"] = "NONE"
                            state["gate_status"]["GATE_3"] = "NONE"
                            save_state(state)
                            with st.spinner("Đang áp dụng báo cáo lỗi để tự động sửa code tại Bước 5..."):
                                run_step("BƯỚC_5_CODE", state)
                            st.rerun()
                    else:
                        st.error("❌ KIỂM ĐỊNH THẤT BẠI sau 3 lần sửa lỗi tự động. Yêu cầu can thiệp thủ công.")
                        if st.button("🛠️ Quay lại Bước 5 để sửa code thủ công", key="go_back_to_step_5_manual_btn", use_container_width=True, type="primary"):
                            state["current_step"] = "BƯỚC_5_CODE"
                            state["current_gate"] = "NONE"
                            state["gate_status"]["GATE_3"] = "NONE"
                            state["code_retry_count"] = 0
                            state["quality_feedback"] = ""
                            save_state(state)
                            st.rerun()
                else:
                    btn_label = "Khởi chạy lại Reviewer Agent"
                    if st.button(btn_label, key="run_qa_btn", use_container_width=True, type="primary"):
                        reset_from_step("BƯỚC_6_QUALITY", state)
                        st.session_state["pending_run_step"] = ("BƯỚC_6_QUALITY", "Đang chạy linter, kiểm tra OWASP & check ảo giác...")
                        st.session_state["view_step"] = "BƯỚC_6_QUALITY"
                        st.rerun()

            st.markdown("---")
            if state["gate_status"]["GATE_3"] != "NONE":
                with st.container(border=True):
                    st.subheader("Báo cáo MR Health Report (Test - Security - Linter)")
                    quality_content = read_md_file(state["artifacts"]["quality_report"])
                    with st.container(height=500, border=True):
                        render_md_with_mermaid(quality_content)

        elif current_step == "BƯỚC_7_STAGING":
            st.header("Bước 7: DevOps Agent (Triển khai Staging & Verify)")
            st.write("Mục tiêu: Tự động gộp mã nguồn và triển khai lên môi trường kiểm thử để kiểm tra khép kín.")
            
            with st.container(border=True):
                st.subheader("Hành động của AI")
                if state["gate_status"]["GATE_4"] != "NONE":
                    st.success("Đã triển khai Staging")
                
                mode = st.radio("Cơ chế Release Production:", [
                    ("Release thành công", "success"),
                    ("Giả lập lỗi để Tự động Rollback", "fail")
                ], format_func=lambda x: x[0], index=0 if state.get("release_mode", "success") == "success" else 1)
                state["release_mode"] = mode[1]
                save_state(state)
                
                btn_label = "Khởi chạy lại Merge & Deploy Staging" if state["gate_status"]["GATE_4"] != "NONE" else "Thực hiện Merge & Deploy Staging"
                if st.button(btn_label, key="run_staging_btn", use_container_width=True, type="primary"):
                    if state["gate_status"]["GATE_4"] != "NONE":
                        reset_from_step("BƯỚC_7_STAGING", state)
                    st.session_state["pending_run_step"] = ("BƯỚC_7_STAGING", "DevOps Agent đang chạy deploy & smoke test...")
                    st.session_state["view_step"] = "BƯỚC_7_STAGING"
                    st.rerun()

            st.markdown("---")
            if state["gate_status"]["GATE_4"] != "NONE":
                with st.container(border=True):
                    st.subheader("Báo cáo Triển khai Staging")
                    staging_content = read_md_file(state["artifacts"]["staging_report"])
                    with st.container(height=500, border=True):
                        render_md_with_mermaid(staging_content)

        elif current_step == "BƯỚC_8_RELEASE":
            st.header("Bước 8: Production Release (Phát hành với Tự động đảo ngược lỗi)")
            st.write("Mục tiêu: Đưa code lên môi trường Product. Incident Agent giám sát, tự động Rollback về code cũ nếu gặp lỗi.")
            
            report_exists = state["artifacts"]["release_report"] is not None
            col_action, col_gate = st.columns([1, 1])
            with col_action:
                with st.container(border=True):
                    st.subheader("Hành động của AI")
                    if report_exists:
                        st.success("Đã phát hành Production")
                    
                    btn_label = "Khởi chạy lại Production Deploy" if report_exists else "Khởi chạy Production Deploy"
                    if st.button(btn_label, key="run_prod_deploy_btn", use_container_width=True, type="primary"):
                        if report_exists:
                            reset_from_step("BƯỚC_8_RELEASE", state)
                        st.session_state["pending_run_step"] = ("BƯỚC_8_RELEASE", "Đang deploy & giám sát tải...")
                        st.session_state["view_step"] = "BƯỚC_8_RELEASE"
                        st.rerun()
            with col_gate:
                with st.container(border=True):
                    st.subheader("Bước tiếp theo")
                    if not report_exists:
                        st.info("Chờ deploy Production")
                    else:
                        release_content = read_md_file(state["artifacts"]["release_report"])
                        if "Rollback" not in release_content:
                            if st.button("Chuyển sang Bước 9: Cập nhật tài liệu sống", key="goto_step_9_btn", use_container_width=True, type="primary"):
                                state["current_step"] = "BƯỚC_9_DOCS"
                                save_state(state)
                                st.rerun()
                        else:
                            st.warning("Đã xảy ra lỗi hệ thống. Rollback tự động thành công.")
                            if st.button("Quay lại Bước 5 để sửa code", key="rollback_to_step_5_btn", use_container_width=True, type="primary"):
                                state["current_step"] = "BƯỚC_5_CODE"
                                state["gate_status"]["GATE_3"] = "NONE"
                                save_state(state)
                                st.rerun()

            st.markdown("---")
            if report_exists:
                with st.container(border=True):
                    st.subheader("Báo cáo Phát hành Production")
                    with st.container(height=500, border=True):
                        render_md_with_mermaid(release_content)

        elif current_step == "BƯỚC_9_DOCS":
            st.header("Bước 9: Living Documentation (Cập nhật tài liệu sống dạng Diff-Based)")
            st.write("Mục tiêu: Đồng bộ hóa sơ đồ kiến trúc và release notes dựa trên duy nhất file git diff, tiết kiệm 95% token.")
            
            proj_root = state.get("project_path", "").split(";")[0] if state.get("project_path") else "."
            runs_dir = get_runs_dir(state.get("project_path", ""))
            target_docs_dir = os.path.join(runs_dir, "system_knowledge_base") if runs_dir else os.path.join(proj_root, "system_knowledge_base")
            docs_updated = os.path.exists(os.path.join(target_docs_dir, "8_Living_Docs_Update.md"))

            with st.container(border=True):
                st.subheader("Hành động của AI")
                if docs_updated:
                    st.success("Đã cập nhật xong Tài liệu sống")
                
                btn_label = "Khởi chạy lại Documentation Agent" if docs_updated else "Kích hoạt Documentation Agent"
                if st.button(btn_label, key="run_docs_agent_btn", use_container_width=True, type="primary"):
                    if docs_updated:
                        reset_from_step("BƯỚC_9_DOCS", state)
                    st.session_state["pending_run_step"] = ("BƯỚC_9_DOCS", "Đang phân tích git diff & cập nhật tài liệu...")
                    st.session_state["view_step"] = "BƯỚC_9_DOCS"
                    st.rerun()
            
            st.markdown("---")
            if docs_updated:
                with st.container(border=True):
                    st.subheader("Tài liệu kiến trúc đã cập nhật")
                    docs_content = read_md_file(os.path.join(target_docs_dir, "8_Living_Docs_Update.md"))
                    with st.container(height=500, border=True):
                        render_md_with_mermaid(docs_content)

        elif current_step == "COMPLETED":
            st.success("QUY TRÌNH SDLC v3.0 HOÀN TẤT THÀNH CÔNG")
            st.balloons()
            st.markdown("""
            Hệ thống **AI Factory v3.0** đã hoàn thành quy trình phát triển khép kín:
            - **Tiết kiệm token tối đa**: Chỉ tập trung vào context cần sửa đổi, thiết kế có điều kiện, tài liệu sinh theo diff.
            - **Lead Architect & PM kiểm soát**: Thông qua 5 Gates phê duyệt chặt chẽ.
            - **An toàn vận hành**: Giám sát lỗi và tự động Rollback về trạng thái cũ thành công.
            """)
            if st.button("Bắt đầu luồng phát triển mới", key="start_new_feature_btn", use_container_width=True, type="primary"):
                # Reset
                if os.path.exists(COST_STATS_FILE):
                    try:
                        os.remove(COST_STATS_FILE)
                    except:
                        pass
                state = {
                    "project_path": ";".join(active_ws["paths"]) if active_ws else "",
                    "current_step": "PHASE_0_INDEXING",
                    "current_gate": "NONE",
                    "gate_status": {
                        "GATE_0": "NONE", "GATE_1": "NONE", "GATE_2": "NONE", "GATE_3": "NONE", "GATE_4": "NONE"
                    },
                    "raw_feature_request": "",
                    "logs": [],
                    "artifacts": {
                        "digital_twin": [], "context_json": None, "requirement_brd": None, "impact_report": None,
                        "architecture_design": None, "coder_diff": None, "quality_report": None, "staging_report": None, "release_report": None
                    }
                }
                save_state(state)
                st.rerun()

if __name__ == "__main__":
    run_dashboard()
