from core.orchestration.state_store import log_event, save_state


def approve_gate(gate_name, state):
    log_event(state, f"👍 Người dùng đã Duyệt Gate: {gate_name}")

    transitions = {
        "GATE_INDEX": ("GATE_INDEX", "BƯỚC_1_CONTEXT", "➡️ Chuyển sang BƯỚC 1: XÂY DỰNG NGỮ CẢNH."),
        "GATE_0": ("GATE_0", "BƯỚC_2_REQUIREMENT", "➡️ Chuyển sang BƯỚC 2: PHÂN TÍCH YÊU CẦU BRD."),
        "GATE_1": ("GATE_1", "BƯỚC_3_IMPACT", "➡️ Chuyển sang BƯỚC 3: ĐÁNH GIÁ TÁC ĐỘNG & PHÂN LOẠI RỦI RO..."),
        "GATE_2": ("GATE_2", "BƯỚC_5_CODE", "➡️ Chuyển sang BƯỚC 5: AI LẬP TRÌNH TỰ ĐỘNG..."),
        "GATE_3": ("GATE_3", "BƯỚC_7_STAGING", "➡️ Chuyển sang BƯỚC 7: MERGE & DEPLOY LÊN STAGING..."),
        "GATE_4": ("GATE_4", "BƯỚC_8_RELEASE", "➡️ Chuyển sang BƯỚC 8: GO-LIVE PRODUCTION..."),
    }

    if gate_name in transitions:
        gate_key, next_step, message = transitions[gate_name]
        state["gate_status"][gate_key] = "APPROVED"
        state["current_step"] = next_step
        state["current_gate"] = "NONE"
        log_event(state, message)

    save_state(state)
    return True
