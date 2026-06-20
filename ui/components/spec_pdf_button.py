import streamlit as st


def render_spec_pdf_button(spec_content):
    st.download_button(
        label="📥 Tải xuống tài liệu đặc tả (.md)",
        data=spec_content,
        file_name="Dac_Ta_Ky_Thuat_Project.md",
        mime="text/markdown",
        use_container_width=True
    )
