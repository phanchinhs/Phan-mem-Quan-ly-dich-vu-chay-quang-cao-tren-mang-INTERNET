import sqlite3

# Kết nối đến database
conn = sqlite3.connect('data/ads_service.db')
cursor = conn.cursor()

# Liệt kê các bảng
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()

print("Các bảng trong database:")
for table in tables:
    print(f"- {table[0]}")

# Ví dụ: Xem 5 dòng đầu tiên của một bảng (thay 'ten_bang' bằng tên thật)
# cursor.execute("SELECT * FROM ten_bang LIMIT 5")
# print(cursor.fetchall())

conn.close()