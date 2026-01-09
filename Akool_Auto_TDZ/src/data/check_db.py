import sqlite3
import os

def view_database():
    db_path = "data/cards_db.sqlite"
    if not os.path.exists(db_path):
        print(f"❌ Không tìm thấy file database tại: {db_path}")
        return

    try:
        # Kết nối tới Database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Truy vấn toàn bộ dữ liệu
        cursor.execute("SELECT * FROM cards")
        rows = cursor.fetchall()

        # Lấy tên các cột
        column_names = [description[0] for description in cursor.description]
        
        print(f"{' | '.join(column_names)}")
        print("-" * 100)

        for row in rows:
            print(" | ".join(map(str, row)))

        print("-" * 100)
        cursor.execute("SELECT status, COUNT(*) FROM cards GROUP BY status")
        stats = cursor.fetchall()
        print("📊 Thống kê trạng thái:")
        for s in stats:
            print(f" - {s[0].upper()}: {s[1]} thẻ")

        conn.close()
    except Exception as e:
        print(f"❌ Lỗi khi đọc Database: {e}")

if __name__ == "__main__":
    view_database()