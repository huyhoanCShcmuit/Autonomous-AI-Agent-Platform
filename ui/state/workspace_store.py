import json
import os
from typing import Any, Dict


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GLOBAL_PROJECTS_FILE = os.path.join(ROOT_DIR, ".mcp_projects.json")
COST_STATS_FILE = os.path.join(ROOT_DIR, ".sdlc_flow", "cost_stats.json")


def load_global_projects() -> Dict[str, Any]:
    if os.path.exists(GLOBAL_PROJECTS_FILE):
        try:
            with open(GLOBAL_PROJECTS_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)
                if "projects" in data:
                    import uuid

                    new_data = {"workspaces": [], "active_workspace_id": None}
                    for project in data["projects"]:
                        workspace_id = str(uuid.uuid4())
                        new_data["workspaces"].append(
                            {
                                "id": workspace_id,
                                "name": os.path.basename(project) or project,
                                "paths": [project],
                            }
                        )
                        if project == data.get("active_project"):
                            new_data["active_workspace_id"] = workspace_id
                    return new_data
                return data
        except Exception:
            pass
    return {"workspaces": [], "active_workspace_id": None}


def save_global_projects(data: Dict[str, Any]) -> None:
    with open(GLOBAL_PROJECTS_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def read_cost_stats() -> Dict[str, Any]:
    if os.path.exists(COST_STATS_FILE):
        try:
            with open(COST_STATS_FILE, "r", encoding="utf-8") as file:
                return json.load(file)
        except Exception:
            pass
    return {"total_input_tokens": 0, "total_output_tokens": 0, "total_cost_usd": 0.0, "calls": []}
