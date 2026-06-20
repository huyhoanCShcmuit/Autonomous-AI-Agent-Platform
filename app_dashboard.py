import sys
import os
import streamlit as st

# Set page config as the very first Streamlit command
st.set_page_config(
    page_title="AI Factory SDLC Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Ensure workspace root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.dashboard import run_dashboard

if __name__ == "__main__":
    run_dashboard()
