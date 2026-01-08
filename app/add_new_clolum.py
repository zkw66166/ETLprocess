import sqlite3

# 连接到SQLite数据库
conn = sqlite3.connect('sql_data')
cursor = conn.cursor()

# 添加balance和status字段，默认值分别为50和"是"
cursor.execute("""
    ALTER TABLE user ADD COLUMN balance REAL DEFAULT 50
""")
cursor.execute("""
    ALTER TABLE user ADD COLUMN status INTEGER DEFAULT 1
""")

# 更新已有数据记录
cursor.execute("""
    UPDATE user SET balance = 50 WHERE balance IS NULL
""")
cursor.execute("""
    UPDATE user SET status = 1 WHERE status IS NULL
""")

# 保存更改并关闭连接
conn.commit()
conn.close()
