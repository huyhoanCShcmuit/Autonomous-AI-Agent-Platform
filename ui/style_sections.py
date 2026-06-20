BASE_TOKENS = ""

CORE_LAYOUT = ""

COMPONENT_STYLES = ""

WORKFLOW_STYLES = """
.workflow-wrapper { 
    background: #ffffff; 
    border: 1px solid var(--border); 
    border-radius: 20px; 
    padding: 24px; 
    margin: 16px 0 32px 0; 
    box-shadow: var(--shadow); 
}

.workflow-title { 
    font-family: 'Outfit', sans-serif;
    font-weight: 700; 
    color: #0f172a; 
    margin-bottom: 12px; 
    font-size: 1.1rem; 
}

.workflow-bar-bg { 
    width: 100%; 
    height: 8px; 
    background: #e2e8f0; 
    border-radius: 999px; 
    overflow: hidden; 
    margin-bottom: 20px; 
}

.workflow-bar-fill { 
    height: 100%; 
    background: linear-gradient(90deg, var(--primary), #818cf8); 
    border-radius: 999px; 
    transition: width 0.6s cubic-bezier(0.4, 0, 0.2, 1);
}

.workflow-grid { 
    display: grid; 
    grid-template-columns: repeat(5, minmax(0, 1fr)); 
    gap: 12px; 
}

.workflow-step, a.workflow-step, button.workflow-step { 
    border: 1px solid var(--border); 
    border-radius: 14px; 
    padding: 12px 14px; 
    background: #ffffff; 
    font-size: 13.5px !important; 
    line-height: 1.4 !important; 
    min-height: 76px; 
    display: flex !important; 
    flex-direction: column;
    justify-content: center;
    text-decoration: none !important; 
    color: var(--text) !important; 
    text-align: left !important; 
    font-family: inherit !important; 
    width: 100% !important; 
    cursor: pointer !important; 
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
    box-sizing: border-box;
}

.workflow-step:hover {
    transform: translateY(-3px);
    box-shadow: 0 12px 20px -8px rgba(0, 0, 0, 0.08);
    border-color: #cbd5e1;
}

.workflow-step.done, a.workflow-step.done { 
    background: var(--success-soft) !important; 
    border-color: rgba(16, 185, 129, 0.2) !important; 
    color: #065f46 !important;
}
.workflow-step.done:hover {
    border-color: var(--success) !important;
    box-shadow: 0 10px 15px -3px rgba(16, 185, 129, 0.1);
}

.workflow-step.current, a.workflow-step.current { 
    background: var(--primary-soft) !important; 
    border-color: rgba(79, 70, 229, 0.2) !important;
    color: var(--primary-dark) !important;
    font-weight: 600;
}
.workflow-step.current:hover {
    border-color: var(--primary) !important;
    box-shadow: var(--shadow-hover);
}

.workflow-step.waiting, a.workflow-step.waiting { 
    background: #ffffff !important; 
    border-color: var(--border) !important; 
    color: var(--muted) !important;
}

.workflow-step.viewing, a.workflow-step.viewing { 
    border-color: var(--primary) !important; 
    box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.2) !important; 
}
"""

RESPONSIVE_STYLES = """
@media (max-width: 1200px) { .workflow-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 768px) {
    .workflow-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    h1 { font-size: 1.6rem !important; }
    h2 { font-size: 1.35rem !important; }
    h3 { font-size: 1.15rem !important; }
    section[data-testid="stMain"] .block-container { padding-left: 0.75rem !important; padding-right: 0.75rem !important; }
}
@media (max-width: 480px) { .workflow-grid { grid-template-columns: 1fr; } }
"""
