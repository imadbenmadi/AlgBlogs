import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def extract_from_text(text: str, file: str):
    out = []
    # apiClient.get("/foo") or adminApi.post('/bar')
    for m in re.finditer(
        r"\b(?:apiClient|adminApi)\.(get|post|put|patch|delete)\(\s*([`'\"])(/[^`'\"]+)\2",
        text,
    ):
        out.append((m.group(1).upper(), m.group(3), file))

    # template literals: apiClient.get(`/posts/${id}`)
    for m in re.finditer(
        r"\b(?:apiClient|adminApi)\.(get|post|put|patch|delete)\(\s*`(/[^`]+)`",
        text,
    ):
        out.append((m.group(1).upper(), m.group(2), file))

    return out


def extract_calls(base: Path):
    calls = []
    for ext in ("*.ts", "*.tsx"):
        for p in base.rglob(ext):
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            calls.extend(extract_from_text(txt, str(p)))
    return calls


def norm(path: str) -> str:
    # normalize template literals by stripping ${...}
    path = re.sub(r"\$\{[^}]+\}", "{param}", path)
    # normalize FastAPI /{post_id} style params
    path = re.sub(r"\{[^}]+\}", "{param}", path)
    return path


def extract_routes(main_py: Path):
    text = main_py.read_text(encoding="utf-8", errors="ignore")
    routes = set()
    for m in re.finditer(r"@app\.(get|post|put|patch|delete)\(\s*['\"](/[^'\"]+)['\"]", text):
        routes.add((m.group(1).upper(), norm(m.group(2))))
    return routes


def main():
    users = extract_calls(ROOT / "users_ui" / "src")
    admin = extract_calls(ROOT / "admin_dashboard" / "src")
    all_calls = {(m, norm(p)) for (m, p, _) in users + admin}

    routes = extract_routes(ROOT / "api" / "main.py")

    missing = sorted([c for c in all_calls if c not in routes])

    print(f"frontend calls: {len(all_calls)}")
    print(f"api routes: {len(routes)}")
    print(f"\nMissing in API (used by frontend): {len(missing)}")
    for method, path in missing:
        print(f"  {method} {path}")

    if missing:
        missing_set = set(missing)
        print("\nMissing per file:")
        for method, path, file in users + admin:
            key = (method, norm(path))
            if key in missing_set:
                rel = file.replace(str(ROOT) + os.sep, "")
                print(f"  {method} {norm(path)} <- {rel}")


if __name__ == "__main__":
    main()
