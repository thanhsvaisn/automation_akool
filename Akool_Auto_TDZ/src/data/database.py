import sqlite3
import os
from src.utils.logger import logger

class DatabaseManager:
    def __init__(self, db_name="cards.db"):
        # Tự động tạo đường dẫn tới folder data
        self.db_path = os.path.join(os.path.dirname(__file__), "..", "..", "data", db_name)
        self.conn = None
        self.create_table()

    def connect(self):
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row  # Để trả về dạng Dictionary dễ dùng
        except Exception as e:
            logger.error(f"❌ Lỗi kết nối Database: {e}")

    def create_table(self):
        """Tạo bảng nếu chưa có"""
        self.connect()
        query = """
        CREATE TABLE IF NOT EXISTS cards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cc TEXT UNIQUE,
            exp TEXT,
            cvc TEXT,
            name TEXT,
            status TEXT, -- 'live', 'die', 'unknown', 'used'
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
        self.conn.execute(query)
        self.conn.commit()
        self.conn.close()

    def save_card(self, cc, exp, cvc, name, status="live"):
        """Lưu thẻ mới vào DB"""
        self.connect()
        try:
            query = "INSERT OR IGNORE INTO cards (cc, exp, cvc, name, status) VALUES (?, ?, ?, ?, ?)"
            self.conn.execute(query, (cc, exp, cvc, name, status))
            self.conn.commit()
            # logger.success(f"💾 Đã lưu thẻ {cc[:4]}... vào Database.")
        except Exception as e:
            logger.error(f"❌ Lỗi lưu thẻ: {e}")
        finally:
            self.conn.close()

    def get_live_cards(self, limit=10):
        """Lấy danh sách thẻ Live để mang đi chạy"""
        self.connect()
        cards = []
        try:
            # Chỉ lấy thẻ có status = 'live'
            query = "SELECT * FROM cards WHERE status = 'live' LIMIT ?"
            cursor = self.conn.execute(query, (limit,))
            rows = cursor.fetchall()
            
            # Chuyển đổi sang dạng dictionary chuẩn cho UpgradePackage
            for row in rows:
                cards.append({
                    "cc": row["cc"],
                    "exp": row["exp"],
                    "cvc": row["cvc"],
                    "name": row["name"],
                    "status": row["status"]
                })
        except Exception as e:
            logger.error(f"❌ Lỗi lấy dữ liệu: {e}")
        finally:
            self.conn.close()
        return cards

    def mark_card_as_used(self, cc):
        """Cập nhật trạng thái thẻ thành 'used' để không dùng lại"""
        self.connect()
        try:
            query = "UPDATE cards SET status = 'used' WHERE cc = ?"
            self.conn.execute(query, (cc,))
            self.conn.commit()
            logger.info(f"zz Đã đánh dấu thẻ {cc[:4]}... là ĐÃ DÙNG.")
        except Exception as e:
            logger.error(f"❌ Lỗi update trạng thái: {e}")
        finally:
            self.conn.close()