import json
import os
import time

from core.orchestration.constants import DEFAULT_STATE_FILE


def get_state_file_path(project_dir=None):
    if not project_dir:
        return DEFAULT_STATE_FILE
    return os.path.join(project_dir, ".sdlc_flow", "sdlc_state.json")


def load_state(project_dir=None):
    file_path = get_state_file_path(project_dir)
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    default_state = {
        "project_path": project_dir or "",
        "current_step": "PHASE_0_INDEXING",
        "current_gate": "NONE",
        "gate_status": {"GATE_INDEX": "NONE", "GATE_0": "NONE", "GATE_1": "NONE", "GATE_2": "NONE", "GATE_3": "NONE", "GATE_4": "NONE"},
        "raw_feature_request": "",
        "logs": [],
        "artifacts": {
            "digital_twin": [],
            "context_json": None,
            "requirement_brd": None,
            "impact_report": None,
            "architecture_design": None,
            "coder_diff": None,
            "quality_report": None,
            "staging_report": None,
            "release_report": None,
        },
        "code_retry_count": 0,
        "quality_feedback": "",
    }

    if os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                state = json.load(file)
                if project_dir and not state.get("project_path"):
                    state["project_path"] = project_dir
                for key, value in default_state.items():
                    if key not in state:
                        state[key] = value
                return state
        except Exception:
            pass
    return default_state


def save_state(state):
    proj_path = state.get("project_path", "")
    project_dir = proj_path.split(";")[0] if proj_path else None
    file_path = get_state_file_path(project_dir)
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(state, file, indent=2, ensure_ascii=False)


def time_str():
    return time.strftime("%H:%M:%S")


def log_event(state, message):
    log_entry = f"[{time_str()}] {message}"
    print(log_entry)
    state["logs"].append(log_entry)
    save_state(state)
