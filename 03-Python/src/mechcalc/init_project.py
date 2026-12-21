"""Create a shared engineering project workspace, without inventing design data."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from mechcalc.drawing_verification_config import DESIGN_PROFILES


REPO_ROOT = Path(__file__).resolve().parents[3]
PROJECT_DIRECTORIES = (
    "01-Inputs", "02-Calculations", "03-Verification", "04-Models", "05-Drawings",
    "06-BOM", "07-Inspection", "07-Inspection/evidence", "08-Delivery", "09-Lessons-Learned",
)
INITIAL_FILES = (
    "project.json", "checklist.json", "01-Inputs/project-brief.md",
    "09-Lessons-Learned/lessons-learned.md",
)
MAX_PATH_LENGTH = 200
_ILLEGAL = frozenset('<>:"/\\|?*')
_DEVICES = frozenset({"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"} |
                     {f"{prefix}{n}" for prefix in ("COM", "LPT") for n in "123456789¹²³"})


def _validate_component(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}不能为空")
    if any(c in _ILLEGAL or ord(c) < 32 for c in value):
        raise ValueError(f"{label}含Windows非法字符")
    if value.endswith((".", " ")):
        raise ValueError(f"{label}不得以点或空格结尾")
    if value.split(".", 1)[0].rstrip(" ").upper() in _DEVICES:
        raise ValueError(f"{label}为Windows保留名")
    # Reject invalid Unicode surrogate strings before filesystem access.
    value.encode("utf-16-le")
    return value


def _validate_length(path):
    # Windows works in UTF-16 code units. Include all initial descendants, not
    # just the top-level name, so creation cannot exceed the project policy.
    if len(str(path).encode("utf-16-le")) // 2 > MAX_PATH_LENGTH:
        raise ValueError(f"项目路径长度超过{MAX_PATH_LENGTH}字符: {path}")


def _template_data():
    template_dir = REPO_ROOT / "08-Projects" / "templates"
    metadata = json.loads((template_dir / "project.json").read_text(encoding="utf-8"))
    checklist = json.loads((REPO_ROOT / "10-Documentation" / "templates" /
                            "drawing-verification-checklist.json").read_text(encoding="utf-8"))
    brief = (REPO_ROOT / "08-Projects" / "PROJECT-TEMPLATE.md").read_text(encoding="utf-8")
    lessons = (template_dir / "lessons-learned.md").read_text(encoding="utf-8")
    return metadata, checklist, brief, lessons


def _write_json(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


def _write_text(path, content):
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def init_project(project_id, name, design_type="other", *, projects_root=None):
    """Create an empty project under an existing project root; never overwrite."""
    project_id = _validate_component(project_id, "项目编号")
    name = _validate_component(name, "项目名称")
    if not isinstance(design_type, str) or (design_type != "other" and design_type not in DESIGN_PROFILES):
        raise ValueError("design_type必须为P1 DESIGN_PROFILES中的类型或other")
    root = Path(projects_root if projects_root is not None else REPO_ROOT / "08-Projects").resolve(strict=True)
    if not root.is_dir():
        raise ValueError("项目根路径必须是已存在的目录")
    if projects_root is None and root != REPO_ROOT / "08-Projects":
        raise ValueError("08-Projects解析后不在预期仓库位置，拒绝创建")
    folder_name = f"{project_id}-{name}"
    target = root / folder_name
    if target.parent != root:
        raise ValueError("项目路径越出项目根目录")
    for path in (target, *(target / p for p in (*PROJECT_DIRECTORIES, *INITIAL_FILES))):
        _validate_length(path)
    # Equivalent Windows names are duplicates even on case-sensitive CI hosts.
    if any(child.name.casefold() == folder_name.casefold() for child in root.iterdir()):
        raise FileExistsError(f"项目已存在，不覆盖: {target}")
    # Read and parse all shared templates before any creation. No fake P0 report.
    metadata, checklist, brief, lessons = _template_data()
    metadata.update(project_id=project_id, project_name=name, design_type=design_type,
                    created_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    checklist.update(project_id=project_id, design_type=design_type)
    target.mkdir(exist_ok=False)
    try:
        for folder in PROJECT_DIRECTORIES:
            (target / folder).mkdir(exist_ok=False)
        _write_json(target / "project.json", metadata)
        _write_json(target / "checklist.json", checklist)
        _write_text(target / "01-Inputs/project-brief.md", brief)
        _write_text(target / "09-Lessons-Learned/lessons-learned.md", lessons)
    except OSError as exc:
        # Do not delete a partially created workspace or retry destructively.
        raise OSError(f"初始化中断，保留已创建内容供人工核查: {target}: {exc}") from exc
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", required=True, help="项目编号")
    parser.add_argument("--name", required=True, help="项目名称")
    parser.add_argument("--design-type", default="other", choices=("other", *DESIGN_PROFILES),
                        help="P1设计类型；other仅归档，当前无法通过P1")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        path = init_project(args.id, args.name, args.design_type)
        print(json.dumps({"status": "未完成", "project_path": str(path),
                          "checklist_path": str(path / "checklist.json")}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, UnicodeError) as exc:
        print(json.dumps({"status": "创建失败", "reason": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
