import os
import shutil

from core.orchestrator import save_state


def reset_from_step(step_id, state):
    gate_mapping = {
        "PHASE_0_INDEXING": ["GATE_INDEX", "GATE_0", "GATE_1", "GATE_2", "GATE_3", "GATE_4"],
        "BƯỚC_1_CONTEXT": ["GATE_INDEX", "GATE_0", "GATE_1", "GATE_2", "GATE_3", "GATE_4"],
        "BƯỚC_2_REQUIREMENT": ["GATE_1", "GATE_2", "GATE_3", "GATE_4"],
        "BƯỚC_3_IMPACT": ["GATE_2", "GATE_3", "GATE_4"],
        "BƯỚC_4_DESIGN": ["GATE_2", "GATE_3", "GATE_4"],
        "BƯỚC_5_CODE": ["GATE_3", "GATE_4"],
        "BƯỚC_6_QUALITY": ["GATE_3", "GATE_4"],
        "BƯỚC_7_STAGING": ["GATE_4"],
        "BƯỚC_8_RELEASE": [],
        "BƯỚC_9_DOCS": [],
        "COMPLETED": [],
    }

    artifact_mapping = {
        "PHASE_0_INDEXING": ["context_json", "requirement_brd", "impact_report", "architecture_design", "coder_diff", "quality_report", "staging_report", "release_report"],
        "BƯỚC_1_CONTEXT": ["context_json", "requirement_brd", "impact_report", "architecture_design", "coder_diff", "quality_report", "staging_report", "release_report"],
        "BƯỚC_2_REQUIREMENT": ["requirement_brd", "impact_report", "architecture_design", "coder_diff", "quality_report", "staging_report", "release_report"],
        "BƯỚC_3_IMPACT": ["impact_report", "architecture_design", "coder_diff", "quality_report", "staging_report", "release_report"],
        "BƯỚC_4_DESIGN": ["architecture_design", "coder_diff", "quality_report", "staging_report", "release_report"],
        "BƯỚC_5_CODE": ["coder_diff", "quality_report", "staging_report", "release_report"],
        "BƯỚC_6_QUALITY": ["quality_report", "staging_report", "release_report"],
        "BƯỚC_7_STAGING": ["staging_report", "release_report"],
        "BƯỚC_8_RELEASE": ["release_report"],
        "BƯỚC_9_DOCS": [],
        "COMPLETED": [],
    }

    state["current_step"] = step_id
    step_to_gate = {
        "PHASE_0_INDEXING": "GATE_INDEX_APPROVAL",
        "BƯỚC_1_CONTEXT": "GATE_0_APPROVAL",
        "BƯỚC_2_REQUIREMENT": "GATE_1_APPROVAL",
        "BƯỚC_3_IMPACT": "NONE",
        "BƯỚC_4_DESIGN": "GATE_2_APPROVAL",
        "BƯỚC_5_CODE": "NONE",
        "BƯỚC_6_QUALITY": "GATE_3_APPROVAL",
        "BƯỚC_7_STAGING": "GATE_4_APPROVAL",
        "BƯỚC_8_RELEASE": "NONE",
        "BƯỚC_9_DOCS": "NONE",
    }
    state["current_gate"] = step_to_gate.get(step_id, "NONE")

    for gate in gate_mapping.get(step_id, []):
        state["gate_status"][gate] = "NONE"

    proj_root = state.get("project_path", "").split(";")[0] if state.get("project_path") else "."

    for art_key in artifact_mapping.get(step_id, []):
        file_path = state["artifacts"].get(art_key)
        if file_path and os.path.exists(file_path):
            try:
                if os.path.isdir(file_path):
                    shutil.rmtree(file_path)
                else:
                    os.remove(file_path)
            except Exception:
                pass
        state["artifacts"][art_key] = None

    if step_id in ["PHASE_0_INDEXING", "BƯỚC_1_CONTEXT"]:
        kb_dir = os.path.join(proj_root, "system_knowledge_base")
        if os.path.exists(kb_dir):
            for file_name in [
                "context.json",
                "context.md",
                "1_Requirement_BRD.md",
                "3_Architecture_Design.md",
                "5_MR_Health_Report.md",
                "6_Staging_Deployment_Report.md",
                "7_Production_Deployment_Report.md",
                "0_Project_Spec.md",
                "7_Gate0_Approval_Checklist.md",
                "8_Living_Docs_Update.md",
            ]:
                path = os.path.join(kb_dir, file_name)
                if os.path.exists(path):
                    try:
                        os.remove(path)
                    except Exception:
                        pass

    if step_id in ["PHASE_0_INDEXING", "BƯỚC_1_CONTEXT", "BƯỚC_2_REQUIREMENT", "BƯỚC_3_IMPACT"]:
        ir_dir = os.path.join(proj_root, "impact_reports")
        if os.path.exists(ir_dir):
            try:
                shutil.rmtree(ir_dir)
            except Exception:
                pass

    if step_id in ["PHASE_0_INDEXING", "BƯỚC_1_CONTEXT", "BƯỚC_2_REQUIREMENT", "BƯỚC_3_IMPACT", "BƯỚC_4_DESIGN", "BƯỚC_5_CODE"]:
        prop_dir = os.path.join(proj_root, ".sdlc_flow", "proposed")
        if os.path.exists(prop_dir):
            try:
                shutil.rmtree(prop_dir)
            except Exception:
                pass

    state["code_retry_count"] = 0
    state["quality_feedback"] = ""
    save_state(state)
