import sys
import os
from loguru import logger

# Tạo thư mục log nếu chưa có
LOG_DIR = "data/logs"
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

# Cấu hình loguru
def setup_logger():
    # Xóa các handler mặc định
    logger.remove()

    # 1. Log ra màn hình (Console) với màu sắc và định dạng dễ nhìn
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{message}</cyan>",
        colorize=True,
        level="INFO"
    )

    logger.add(
        f"{LOG_DIR}/automation_{{time:YYYY-MM-DD}}.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {message}",
        level="DEBUG",
        rotation="1 day",  # Mỗi ngày tạo 1 file
        retention="10 days", # Giữ log trong 10 ngày
        compression="zip"    # Nén log cũ cho nhẹ máy
    )

setup_logger()