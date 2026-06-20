import streamlit as st


WORKFLOW_STEPS = [
    ("Giai đoạn 0", "PHASE_0_INDEXING"),
    ("Bước 1: Context", "BƯỚC_1_CONTEXT"),
    ("Bước 2: BRD", "BƯỚC_2_REQUIREMENT"),
    ("Bước 3: Impact", "BƯỚC_3_IMPACT"),
    ("Bước 4: Design", "BƯỚC_4_DESIGN"),
    ("Bước 5: Code", "BƯỚC_5_CODE"),
    ("Bước 6: Quality", "BƯỚC_6_QUALITY"),
    ("Bước 7: Staging", "BƯỚC_7_STAGING"),
    ("Bước 8: Release", "BƯỚC_8_RELEASE"),
    ("Bước 9: Docs", "BƯỚC_9_DOCS"),
]


def render_workflow_overview(steps, active_index):
    total = max(len(steps), 1)
    completed = min(max(active_index, 0), total)
    percent = int((completed / total) * 100)

    cards = []
    for idx, (label, step_id) in enumerate(steps):
        if idx < active_index:
            css_class = "done"
            status = "Hoàn thành"
        elif idx == active_index:
            css_class = "current"
            status = "Đang chạy"
        else:
            css_class = "waiting"
            status = "Chờ"

        if step_id == st.session_state.get("view_step"):
            css_class += " viewing"
            status = "🎯 Đang xem"

        if idx > active_index:
            cards.append(
                f'<div class="workflow-step {css_class}">'
                f"<strong>{label}</strong><span>{status}</span>"
                "</div>"
            )
        else:
            cards.append(
                f'<a href="./?view_step={step_id}" target="_top" class="workflow-step {css_class}">'
                f"<strong>{label}</strong><span>{status}</span>"
                "</a>"
            )

    cards_html = "".join(cards)
    st.markdown(
        f"""
        <div class="workflow-wrapper">
            <div class="workflow-title">Tiến trình xử lý: {percent}%</div>
            <div class="workflow-bar-bg">
                <div class="workflow-bar-fill" style="width: {percent}%;"></div>
            </div>
            <div class="workflow-grid">{cards_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
