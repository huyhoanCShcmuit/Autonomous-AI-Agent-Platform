import difflib
import os

from agents.coder_pipeline.file_locator import find_file_in_paths


def persist_proposed_file(output_dir, file_path, new_code, target_project_path):
    proposed_path = os.path.join(output_dir, file_path)
    os.makedirs(os.path.dirname(proposed_path), exist_ok=True)
    with open(proposed_path, "w", encoding="utf-8") as file:
        file.write(new_code)

    orig_lines = []
    _proj_root, full_orig_path = find_file_in_paths(file_path, target_project_path)
    if os.path.exists(full_orig_path):
        with open(full_orig_path, "r", encoding="utf-8", errors="ignore") as file:
            orig_lines = file.readlines()
    new_lines = [line + "\n" for line in new_code.split("\n")]
    return list(difflib.unified_diff(orig_lines, new_lines, fromfile=f"a/{file_path}", tofile=f"b/{file_path}"))
