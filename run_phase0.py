import argparse
import os
import sys

# Ensure workspace root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.reverse_engineer import run_phase0

def parse_args():
    parser = argparse.ArgumentParser(description="One-command runner for Phase 0")
    parser.add_argument("--target-dir", default=".", help="Path to target project")
    parser.add_argument("--db-path", default="./project_vectors", help="Path to vector database")
    parser.add_argument("--docs-dir", default="./system_knowledge_base", help="Output docs directory")
    parser.add_argument("--collection", default="sdlc_code_base", help="Chroma collection name")
    parser.add_argument("--model", default="gemini-2.5-flash", help="LLM model name")
    parser.add_argument("--n-results", type=int, default=8, help="Retrieved chunks per artifact")
    parser.add_argument("--only", default="", help="Run only selected task numbers, e.g. 2,4,6")
    parser.add_argument("--env-file", default=".env", help="Path to .env file")
    parser.add_argument(
        "--profile",
        default="auto",
        choices=["auto", "generic", "python", "node", "java-spring"],
        help="Project profile used to tune reverse engineering queries",
    )
    parser.add_argument(
        "--template-fallback",
        action="store_true",
        help="Generate template artifacts when API key is missing",
    )
    parser.add_argument(
        "--no-rebuild-kb",
        action="store_true",
        help="Skip rebuilding KB if collection already exists",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    rebuild_kb = not args.no_rebuild_kb

    print("[Phase0 Runner] Starting...")
    print(f"[Phase0 Runner] Target: {os.path.abspath(args.target_dir)}")

    run_phase0(
        target_dir=args.target_dir,
        db_path=args.db_path,
        docs_dir=args.docs_dir,
        collection_name=args.collection,
        model_name=args.model,
        n_results=args.n_results,
        rebuild_kb=rebuild_kb,
        only=args.only,
        env_file=args.env_file,
        profile=args.profile,
        template_fallback=args.template_fallback,
    )


if __name__ == "__main__":
    main()
