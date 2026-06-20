import os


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
