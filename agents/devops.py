import argparse
import sys
from pathlib import Path

# Add workspace root to sys.path if run directly
if __name__ == "__main__" or __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from agents.devops_services.deploy_simulator import run_production_release, run_staging_deploy
from agents.devops_services.git_ops import find_file_in_paths, merge_proposed_changes, run_cmd

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Step 6 & 7 - DevOps & Release Agent")
    parser.add_argument("--merge", action="store_true", help="Gộp code đề xuất vào workspace gốc")
    parser.add_argument("--stage", choices=["staging", "production", "production-fail"], help="Chạy bước deploy tương ứng")
    parser.add_argument("--proposed-dir", default="./.sdlc_flow/proposed", help="Staging folder for proposed changes")
    parser.add_argument("--docs-dir", default="./system_knowledge_base", help="Output docs directory")
    parser.add_argument("--project-path", default=".", help="Target project root path")
    args = parser.parse_args()
    
    if args.merge:
        merge_proposed_changes(proposed_dir=args.proposed_dir, target_project_path=args.project_path)
    elif args.stage == "staging":
        run_staging_deploy(docs_dir=args.docs_dir)
    elif args.stage == "production":
        run_production_release(docs_dir=args.docs_dir, simulate_failure=False)
    elif args.stage == "production-fail":
        run_production_release(docs_dir=args.docs_dir, simulate_failure=True)
    else:
        parser.print_help()
