import os
import re

import streamlit as st


def read_md_file(path):
    if path and os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as file:
                content = file.read()
                content = re.sub(r"-{10,}", "---", content)
                content = re.sub(r" {10,}", " ", content)
                return content
        except Exception as exc:
            return f"Lỗi khi đọc: {str(exc)}"
    return "Tài liệu chưa được tạo."


def render_md_with_mermaid(text, height=450):
    safe_content = text.replace("</script>", "<\\/script>")
    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
        <script src="https://cdn.jsdelivr.net/npm/mermaid@9/dist/mermaid.min.js"></script>
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                color: #31333F;
                background-color: transparent;
                line-height: 1.6;
                margin: 0;
                padding: 10px;
            }}
            .mermaid {{
                text-align: center;
                margin: 24px 0;
                width: 100%;
            }}
            .mermaid svg {{
                max-width: 100% !important;
                height: auto !important;
                display: block;
                margin: 0 auto;
            }}
        </style>
    </head>
    <body>
        <div id="content"></div>
        <script type="text/plain" id="md-content">{safe_content}</script>
        <script>
            mermaid.initialize({{ startOnLoad: false, theme: 'default' }});
            
            function renderDoc() {{
                try {{
                    const mdText = document.getElementById('md-content').textContent;
                    const htmlContent = marked.parse(mdText);
                    const contentDiv = document.getElementById('content');
                    contentDiv.innerHTML = htmlContent;
                    
                    const preElements = contentDiv.querySelectorAll('pre');
                    preElements.forEach((pre) => {{
                        const codeEl = pre.querySelector('code[class*="mermaid"]') || pre.querySelector('code.language-mermaid');
                        if (codeEl) {{
                            const div = document.createElement('div');
                            div.className = 'mermaid';
                            div.textContent = codeEl.textContent;
                            pre.replaceWith(div);
                        }}
                    }});

                    let mermaidRendered = false;
                    function tryRenderMermaid() {{
                        if (mermaidRendered) return;
                        
                        // Chỉ render khi iframe hiển thị thực tế (width > 0)
                        if (contentDiv.offsetWidth > 0) {{
                            mermaid.init(undefined, contentDiv.querySelectorAll('.mermaid'));
                            
                            const svgNodes = contentDiv.querySelectorAll('.mermaid svg');
                            svgNodes.forEach((svgNode) => {{
                                svgNode.removeAttribute('width');
                                svgNode.removeAttribute('height');
                                svgNode.style.width = '100%';
                                svgNode.style.maxWidth = '100%';
                                svgNode.style.height = 'auto';
                                svgNode.style.display = 'block';
                                svgNode.style.margin = '0 auto';
                            }});
                            mermaidRendered = true;
                            if (observer) observer.disconnect();
                        }}
                    }}

                    // Theo dõi thay đổi kích thước/hiển thị của contentDiv
                    const observer = new ResizeObserver(() => {{
                        tryRenderMermaid();
                    }});
                    observer.observe(contentDiv);

                    // Chạy thử luôn phòng khi nó đã hiển thị sẵn
                    tryRenderMermaid();

                }} catch(err) {{
                    document.getElementById('content').innerHTML = `<pre style="color:red">Lỗi hiển thị tài liệu: ${{err.message}}</pre>`;
                }}
            }}
            window.addEventListener('DOMContentLoaded', renderDoc);
            if (document.readyState === "complete" || document.readyState === "interactive") {{
                renderDoc();
            }}
        </script>
    </body>
    </html>
    """
    st.iframe(html_code, height=height)
