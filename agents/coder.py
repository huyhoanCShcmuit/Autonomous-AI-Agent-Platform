import sys
from pathlib import Path

# Add workspace root to sys.path if run directly
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

import argparse
from agents.coder_pipeline.file_locator import find_file_in_paths
from agents.coder_pipeline.generator import code_file_changes
from agents.coder_pipeline.pipeline import run_coding
from agents.coder_pipeline.planner import extract_files_to_modify

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Step 4 - Coder Agent")
    parser.add_argument("--design", default="./system_knowledge_base/3_Architecture_Design.md", help="Path to Architecture Design")
    parser.add_argument("--out-dir", default="./.sdlc_flow/proposed", help="Staging folder for proposed changes")
    parser.add_argument("--project-path", default=".", help="Target project root path")
    args = parser.parse_args()
    
    run_coding(design_path=args.design, output_dir=args.out_dir, target_project_path=args.project_path)
