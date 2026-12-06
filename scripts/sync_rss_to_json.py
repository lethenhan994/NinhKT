#!/usr/bin/env python3
"""Script đồng bộ tự động văn bản/chính sách mới từ RSS vào data/regulations.json.
Dùng cho cả chạy tay cục bộ lẫn GitHub Actions định kỳ hàng ngày.
"""
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from services.auto_sync import sync_all_feeds_into_regulations

DATA_FILE = ROOT_DIR / "data" / "regulations.json"


def main() -> int:
    if not DATA_FILE.exists():
        print(f"Không tìm thấy {DATA_FILE}", file=sys.stderr)
        return 1

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        existing = json.load(f)

    updated, added, errors = sync_all_feeds_into_regulations(existing, limit_per_feed=15)
    for err in errors:
        print(f"[WARN] {err}", file=sys.stderr)

    if added > 0:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(updated, f, ensure_ascii=False, indent=2)
        print(f"Đã tự động cập nhật thêm {added} hồ sơ mới (tổng cộng: {len(updated)} hồ sơ).")
    else:
        print(f"Không có hồ sơ mới nào cần bổ sung (giữ nguyên {len(existing)} hồ sơ).")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
