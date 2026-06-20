import os

def _parse_env_line(line: str):
    line = line.strip()
    if not line or line.startswith("#"):
        return None, None

    if line.startswith("export "):
        line = line[len("export "):]

    if "=" not in line:
        return None, None

    key, value = line.split("=", 1)
    key = key.strip()
    value = value.strip()

    if not key:
        return None, None

    if (value.startswith('"') and value.endswith('"')) or (
        value.startswith("'") and value.endswith("'")
    ):
        value = value[1:-1]

    return key, value


def load_env_file(env_file: str = ".env") -> int:
    """Load environment variables from an .env file if present.

    Existing environment variables are not overwritten.
    Returns the number of variables loaded.
    """
    if not os.path.exists(env_file):
        # Fallback to search in root if called from nested directories
        root_env = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env_file)
        if os.path.exists(root_env):
            env_file = root_env
        else:
            return 0

    loaded = 0
    with open(env_file, "r", encoding="utf-8", errors="ignore") as f:
        for raw_line in f:
            key, value = _parse_env_line(raw_line)
            if not key:
                continue
            if key in os.environ:
                continue
            os.environ[key] = value
            loaded += 1

    return loaded
