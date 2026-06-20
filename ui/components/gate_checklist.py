import os

import streamlit as st


def render_gate_0_checklist_ui(file_path):
    if not file_path or not os.path.exists(file_path):
        st.info("Checklist chưa được tạo.")
        return
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
            content = file.read()
    except Exception as exc:
        st.error(f"Lỗi khi đọc: {str(exc)}")
        return

    collection = "sdlc_code_base"
    profile = "generic"
    evidence = "N/A"

    for line in content.split("\n"):
        line = line.strip()
        if "ChromaDB Collection" in line and ":" in line:
            collection = line.split(":", 1)[1].replace("**", "").replace("*", "").strip()
        elif "Project Profile" in line and ":" in line:
            profile = line.split(":", 1)[1].replace("**", "").replace("*", "").strip()
        elif "Nhận diện hệ thống" in line and ":" in line:
            evidence = line.split(":", 1)[1].replace("**", "").replace("*", "").strip()

    st.success("🎉 **Tri thức dự án (Digital Twin) đã được thiết lập thành công!**")
    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.markdown("🎯 **Mục tiêu Giai đoạn 0**")
            st.write("Xác nhận tri thức dự án (Digital Twin) đã được index thành công vào Vector DB để làm nền tảng ngữ cảnh cho AI.")
    with col2:
        with st.container(border=True):
            st.markdown("💾 **Trạng thái Vector DB**")
            st.markdown(f"* **ChromaDB Collection:** `{collection}`")
            st.markdown(f"* **Cấu hình dự án:** `{profile}`")
            st.markdown(f"* **Tệp cấu hình chính:** `{evidence}`")

    items = []
    for line in content.split("\n"):
        line = line.strip()
        if any(prefix in line for prefix in ["- [x]", "- [ ]", "* [x]", "* [ ]"]):
            checked = "[x]" in line
            text = line.replace("- [x]", "").replace("- [ ]", "").replace("* [x]", "").replace("* [ ]", "").strip()
            items.append((checked, text))

    st.markdown("---")
    st.markdown("##### 📋 Tiêu chí thông qua Gate 0")
    for checked, text in items:
        icon = "✅" if checked else "⏳"
        st.markdown(f"**{icon}** &nbsp; {text}")
