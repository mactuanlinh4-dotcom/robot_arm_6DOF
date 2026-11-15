"""Gatekeeper — Cổng kiểm duyệt tự động cho ai-studio-base.

Chạy từ thư mục gốc:  python _scripts/gatekeeper.py
Mã thoát: 0 = sạch, 1 = có lỗi contract/metadata (cảnh báo feedback không làm fail).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_KEYS = ["task_id", "owner", "next_dept", "status", "version"]
VALID_STATUS = {"DRAFT", "REVIEW_NEEDED", "REVISION_REQUESTED", "APPROVED"}
REQUIRED_SYSTEM_FILES = [
    "GEMINI.md",
    "_bus/BOARD.md",
    "_bus/FEEDBACK_LOG.md",
    "_bus/DECISION_LOG.md",
    "_contracts/c01_brief.md",
    "_contracts/c02_tech_spec.md",
    "_contracts/c03_demo_package.md",
    "_contracts/c04_feedback_ticket.md",
    "_contracts/c05_media_package.md",
    ".agents/skills/studio-orchestrator/SKILL.md",
    ".agents/skills/dept-01-strategy/SKILL.md",
    ".agents/skills/dept-02-rnd/SKILL.md",
    ".agents/skills/dept-03-tech-demo/SKILL.md",
    ".agents/skills/dept-04-media-prod/SKILL.md",
]
SKIP_FILES = {"README.md", "GEMINI.md", "AGENTS.md"}
DEPT_PATTERN = re.compile(r"^\d{2}_[a-z_]+$")
TICKET_HEAD = re.compile(r"^### \[(TICKET-\d+)\](.*)$", re.M)
TICKET_STATUS = re.compile(r"\*\*Trạng thái:\*\*\s*([A-Z_]+)")
TICKET_ROUTE = re.compile(r"\*\*Gửi trả:\*\*\s*([0-9a-z_]+)")


def _setup_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass


def parse_frontmatter(text: str) -> dict[str, str] | None:
    text = text.lstrip("\ufeff")
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end == -1:
        return None
    meta: dict[str, str] = {}
    for line in text[3:end].splitlines():
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip().strip('"').strip("'")
    return meta


def active_departments() -> list[Path]:
    return sorted(p for p in ROOT.iterdir() if p.is_dir() and DEPT_PATTERN.match(p.name))


def check_system_files() -> int:
    errors = 0
    for rel in REQUIRED_SYSTEM_FILES:
        if not (ROOT / rel).exists():
            print(f"[LỖI HỆ THỐNG] Thiếu file bắt buộc: {rel}")
            errors += 1
    if errors == 0:
        print("[OK] Đủ file hệ thống (GEMINI.md, _bus/, _contracts/, .agents/skills/).")
    return errors


def check_feedback() -> list[tuple[str, str, str]]:
    """Trả về danh sách phiếu chưa đóng: (ticket_id, trạng thái, phòng nhận)."""
    log = ROOT / "_bus" / "FEEDBACK_LOG.md"
    if not log.exists():
        return []
    content = log.read_text(encoding="utf-8")
    heads = list(TICKET_HEAD.finditer(content))
    pending: list[tuple[str, str, str]] = []
    for i, head in enumerate(heads):
        block_end = heads[i + 1].start() if i + 1 < len(heads) else len(content)
        block = content[head.start():block_end]
        status_m = TICKET_STATUS.search(block)
        route_m = TICKET_ROUTE.search(block)
        status = status_m.group(1) if status_m else "UNKNOWN"
        target = route_m.group(1) if route_m else "?"
        if status in {"OPEN", "IN_PROGRESS", "UNKNOWN"}:
            pending.append((head.group(1), status, target))
    if pending:
        print(f"[CẢNH BÁO FEEDBACK] {len(pending)} phiếu chưa xử lý:")
        for tid, status, target in pending:
            print(f"    - {tid} ({status}) -> {target}")
    else:
        print(f"[OK] Không có phiếu feedback bị treo ({len(heads)} phiếu trong lịch sử).")
    return pending


def check_contracts(dept_names: set[str]) -> int:
    errors = 0
    checked = 0
    for dept in active_departments():
        for md_file in sorted(dept.rglob("*.md")):
            if md_file.name in SKIP_FILES:
                continue
            checked += 1
            rel = md_file.relative_to(ROOT).as_posix()
            meta = parse_frontmatter(md_file.read_text(encoding="utf-8"))
            if meta is None:
                print(f"[LỖI CONTRACT] {rel} không có YAML frontmatter.")
                errors += 1
                continue
            missing = [k for k in REQUIRED_KEYS if not meta.get(k)]
            if missing:
                print(f"[LỖI CONTRACT] {rel} thiếu metadata: {', '.join(missing)}")
                errors += 1
                continue
            problems = []
            if meta["status"] not in VALID_STATUS:
                problems.append(f"status '{meta['status']}' không hợp lệ")
            if meta["owner"] != dept.name:
                problems.append(f"owner '{meta['owner']}' khác thư mục '{dept.name}'")
            if meta["next_dept"] not in dept_names | {"none", "director"}:
                problems.append(f"next_dept '{meta['next_dept']}' không tồn tại")
            if not re.fullmatch(r"v\d+\.\d+", meta["version"]):
                problems.append(f"version '{meta['version']}' sai định dạng vX.Y")
            if problems:
                print(f"[LỖI CONTRACT] {rel}: " + "; ".join(problems))
                errors += 1
            else:
                print(f"[HỢP LỆ] {rel} | {meta['task_id']} | {meta['status']} | {meta['version']}")
    if checked == 0:
        print("[OK] Chưa có file bàn giao nào trong các phòng ban.")
    return errors


def main() -> int:
    _setup_console()
    print("=== KIỂM TRA TRẠNG THÁI HỆ THỐNG STUDIO ===")
    depts = active_departments()
    dept_names = {d.name for d in depts}
    print(f"[INFO] Phòng ban đang hoạt động: {', '.join(sorted(dept_names)) or '(không có)'}")
    errors = check_system_files()
    check_feedback()
    errors += check_contracts(dept_names)
    print("=" * 44)
    print("KẾT QUẢ: PASS" if errors == 0 else f"KẾT QUẢ: FAIL ({errors} lỗi)")
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
