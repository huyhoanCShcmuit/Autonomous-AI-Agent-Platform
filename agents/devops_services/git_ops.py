import os
import shutil
import subprocess
import time


def safe_print(msg):
    try:
        print(msg)
    except UnicodeEncodeError:
        try:
            print(msg.encode('ascii', errors='replace').decode('ascii'))
        except Exception:
            pass


def find_file_in_paths(file_path, target_project_paths):
    if isinstance(target_project_paths, str):
        if ";" in target_project_paths:
            paths = [p.strip() for p in target_project_paths.split(";") if p.strip()]
        elif "," in target_project_paths:
            paths = [p.strip() for p in target_project_paths.split(",") if p.strip()]
        else:
            paths = [target_project_paths]
    elif isinstance(target_project_paths, list):
        paths = target_project_paths
    else:
        paths = [target_project_paths]

    # First, if the file exists in one of the paths, return that path
    for path in paths:
        full_path = os.path.join(path, file_path)
        if os.path.exists(full_path):
            return path, full_path

    # If it is a new file, let's identify BE and FE paths
    be_path = None
    fe_path = None
    for path in paths:
        # Check requirements.txt or app directory for python backend
        if "BE" in path or "backend" in path.lower() or os.path.exists(os.path.join(path, "requirements.txt")) or os.path.exists(os.path.join(path, "app")):
            be_path = path
        # Check package.json for javascript/typescript frontend
        if "FE" in path or "react" in path.lower() or "frontend" in path.lower() or os.path.exists(os.path.join(path, "package.json")):
            fe_path = path

    # If we have both, route the new file logically
    if be_path and fe_path:
        _, ext = os.path.splitext(file_path.lower())
        # Python files, python packages, DB migrations, python scripts, requirements.txt -> go to BE
        if ext == '.py' or ext == '.ini' or file_path.startswith(('app/', 'migrations/', 'db/', 'scripts/', 'tests/')):
            # Special check: next.config.ts, typescript config etc. are Frontend. Only python-like things go to BE.
            if ext == '.py' or 'requirements' in file_path or file_path.startswith(('app/', 'migrations/', 'db/', 'scripts/')):
                return be_path, os.path.join(be_path, file_path)
        
        # Frontend files: js, jsx, ts, tsx, css, html, json, eslint, prettier config, package.json
        if ext in ('.ts', '.tsx', '.json', '.js', '.jsx', '.css', '.html', '.mjs'):
            return fe_path, os.path.join(fe_path, file_path)

    return paths[0], os.path.join(paths[0], file_path)


def run_cmd(cmd, cwd="."):
    try:
        result = subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True)
        return result.returncode == 0, result.stdout.strip()
    except Exception as exc:
        return False, str(exc)


def merge_proposed_changes(proposed_dir="./.sdlc_flow/proposed", target_project_path="."):
    safe_print("Merging code changes to workspace...")
    if not os.path.exists(proposed_dir):
        safe_print(f"Error: Proposed directory not found at {proposed_dir}")
        return False

    # Normalize target_project_path to list of paths
    if isinstance(target_project_path, str):
        if ";" in target_project_path:
            paths = [p.strip() for p in target_project_path.split(";") if p.strip()]
        elif "," in target_project_path:
            paths = [p.strip() for p in target_project_path.split(",") if p.strip()]
        else:
            paths = [target_project_path]
    elif isinstance(target_project_path, list):
        paths = target_project_path
    else:
        paths = [target_project_path]

    # Map of target repo -> list of files to copy there
    repo_files = {p: [] for p in paths}
    
    for root, _, files in os.walk(proposed_dir):
        for file_name in files:
            if file_name == "changes.diff":
                continue
            proposed_file_path = os.path.join(root, file_name)
            rel_path = os.path.relpath(proposed_file_path, proposed_dir)
            target_repo, target_path = find_file_in_paths(rel_path, paths)
            repo_files[target_repo].append((proposed_file_path, target_path))

    # Process each repo separately
    feature_branch_suffix = int(time.time())
    for repo in paths:
        files_to_copy = repo_files[repo]
        if not files_to_copy:
            continue
            
        safe_print(f"Processing repo: {repo} ({len(files_to_copy)} files)...")
        is_git, _ = run_cmd("git rev-parse --is-inside-work-tree", cwd=repo)
        
        if not is_git:
            safe_print(f"Repo {repo} is not a Git Repository. Using traditional file copy.")
            for src, dst in files_to_copy:
                if os.path.exists(dst):
                    shutil.copy2(dst, dst + ".bak")
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
            continue
            
        # Get current branch
        _, current_branch = run_cmd("git branch --show-current", cwd=repo)
        current_branch = current_branch or "master"
        
        # Ensure develop branch exists
        _, branches_output = run_cmd("git branch", cwd=repo)
        if " develop" not in branches_output and "* develop" not in branches_output:
            run_cmd("git checkout -b develop", cwd=repo)
        else:
            run_cmd("git checkout develop", cwd=repo)
            
        # Create and checkout feature branch
        feature_branch = f"feature/ai-sdlc-{feature_branch_suffix}"
        run_cmd(f"git checkout -b {feature_branch}", cwd=repo)
        
        # Copy files
        for src, dst in files_to_copy:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            
        # Commit changes
        run_cmd("git add .", cwd=repo)
        run_cmd('git commit -m "AI SDLC: Tự động cập nhật code từ AI Agent"', cwd=repo)
        
        # Merge back to develop
        run_cmd("git checkout develop", cwd=repo)
        run_cmd(f'git merge {feature_branch} --no-ff -m "Merge PR: Tính năng mới từ AI ({feature_branch})"', cwd=repo)
        
        # Restore original branch if different
        if current_branch not in ("develop", feature_branch):
            run_cmd(f"git checkout {current_branch}", cwd=repo)
            
    safe_print("Done merging code to all repos.")
    return True
