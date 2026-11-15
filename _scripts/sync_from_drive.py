"""Đồng bộ hai chiều giữa D:\\MTL_DF\\EF01_robot_arm và ổ G:\\My Drive\\AI_Studio_Bridge\\EF01_robot_arm.

Chạy sau khi hoàn tất huấn luyện trên Google Colab để kéo model 200k steps & biểu đồ về dự án:
    python _scripts/sync_from_drive.py
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GDRIVE_ROOT = Path(r"G:\My Drive\AI_Studio_Bridge\EF01_robot_arm")
COLAB_OUT = GDRIVE_ROOT / "colab_jobs" / "out"
RESULTS_DIR = ROOT / "03_tech_demo" / "EP01" / "results"


def main() -> int:
    if not GDRIVE_ROOT.exists():
        print(f"[LỖI] Không tìm thấy ổ Google Drive tại: {GDRIVE_ROOT}")
        return 1

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    copied = 0
    if COLAB_OUT.exists():
        for item in COLAB_OUT.iterdir():
            if item.is_file():
                dest = RESULTS_DIR / item.name
                shutil.copy2(item, dest)
                print(f"[ĐÃ ĐỒNG BỘ TỪ DRIVE] {item.name} -> {dest.relative_to(ROOT)}")
                copied += 1

    if copied == 0:
        print(f"[CHỜ DỮ LIỆU] Chưa có file kết quả mới trong {COLAB_OUT}. Hãy chạy train_ur5e_sac_colab.ipynb trên Google Colab trước.")
    else:
        print(f"[HOÀN TẤT] Đã đồng bộ {copied} file kết quả từ Google Drive về dự án.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
