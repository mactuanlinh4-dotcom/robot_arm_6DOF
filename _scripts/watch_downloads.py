"""Script theo dõi thư mục Downloads và tự động gom video từ Google Flow vào _bridge/flow_assets/.

Sử dụng:
    python _scripts/watch_downloads.py --task EP01
    python _scripts/watch_downloads.py --task EP01 --once  (quét 1 lần các file mới nhất)
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOWNLOADS_DIR = Path.home() / "Downloads"
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv"}


def scan_and_move(task_id: str, dest_dir: Path, moved_files: set[str], min_mtime: float) -> int:
    dest_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    if not DOWNLOADS_DIR.exists():
        print(f"[CẢNH BÁO] Không tìm thấy thư mục Downloads: {DOWNLOADS_DIR}")
        return 0

    # Lấy danh sách file video trong Downloads
    candidates = []
    for f in DOWNLOADS_DIR.iterdir():
        if f.is_file() and f.suffix.lower() in VIDEO_EXTS:
            try:
                mtime = f.stat().st_mtime
                if mtime >= min_mtime and f.name not in moved_files:
                    # Kiểm tra file đã tải xong chưa (kích thước không đổi và không bị lock)
                    candidates.append((mtime, f))
            except (OSError, PermissionError):
                continue

    candidates.sort(key=lambda x: x[0])

    for _, src_file in candidates:
        # Đợi file tải xong nếu trình duyệt còn đang ghi
        try:
            size1 = src_file.stat().st_size
            time.sleep(0.5)
            size2 = src_file.stat().st_size
            if size1 != size2 or size1 == 0:
                continue
        except (OSError, PermissionError):
            continue

        # Tìm tên mới theo số thứ tự broll
        idx = 1
        while True:
            target_name = f"{task_id}_broll_{idx:02d}{src_file.suffix.lower()}"
            target_path = dest_dir / target_name
            if not target_path.exists():
                break
            idx += 1

        try:
            shutil.move(str(src_file), str(target_path))
            moved_files.add(src_file.name)
            count += 1
            print(f"[ĐÃ GOM] {src_file.name} -> {target_path.relative_to(ROOT)}")
        except Exception as e:
            print(f"[LỖI DI CHUYỂN] {src_file.name}: {e}")

    return count


def main() -> int:
    parser = argparse.ArgumentParser(description="Tự động gom video từ Downloads vào _bridge/flow_assets/<task>")
    parser.add_argument("--task", required=True, help="Mã tập (vd: EP01, EP00_TEST)")
    parser.add_argument("--once", action="store_true", help="Chỉ quét 1 lần rồi thoát (mặc định quét liên tục)")
    parser.add_argument("--minutes", type=float, default=30.0, help="Chỉ xét các file tải về trong N phút gần nhất (mặc định 30)")
    args = parser.parse_args()

    task_id = args.task.upper()
    dest_dir = ROOT / "_bridge" / "flow_assets" / task_id
    min_mtime = time.time() - (args.minutes * 60)
    moved_files: set[str] = set()

    print(f"=== THEO DÕI DOWNLOADS CHO {task_id} ===")
    print(f"Thư mục nguồn: {DOWNLOADS_DIR}")
    print(f"Thư mục đích : {dest_dir.relative_to(ROOT)}")
    print(f"Đang chờ video mới... (Ctrl+C để dừng)")

    if args.once:
        n = scan_and_move(task_id, dest_dir, moved_files, min_mtime)
        print(f"Đã xử lý {n} file.")
        return 0

    try:
        while True:
            scan_and_move(task_id, dest_dir, moved_files, min_mtime)
            time.sleep(2)
    except KeyboardInterrupt:
        print("\nĐã dừng theo dõi.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
