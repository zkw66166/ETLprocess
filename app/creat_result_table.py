import sqlite3

# 连接到SQLite数据库，如果数据库不存在则会自动创建
conn = sqlite3.connect('check_results.db')
cursor = conn.cursor()

# 创建check_result表，如果表已经存在则不会重新创建
cursor.execute('''
CREATE TABLE IF NOT EXISTS check_result (
    id INTEGER PRIMARY KEY,
    user TEXT,
    card_number TEXT,
    pin INTEGER,
    country TEXT,
    result TEXT,
    balance REAL,
    query_time TEXT,
    completion_time TEXT
)
''')

# 插入数据
data = [
    (115013, 'andy647', '98082450104116630928092', 4925, 'USA', 'Invalid', 0.0000, '2024-05-08 21:48:11', '2024-05-08 21:50:00'),
    (110559, 'andy647', '98081403178194410960248', 4639, 'USA', 'Redeemed', 0.0000, '2024-05-07 13:33:21', '2024-05-07 13:35:10'),
    (108887, 'andy647', '9808245011823987984382', 9550, 'USA', 'Invalid', 0.0000, '2024-05-07 00:40:10', '2024-05-07 00:42:12'),
    (104575, 'andy647', '9806181004943839977415', 4466, 'USA', 'Normal', 1.6100, '2024-05-05 03:44:26', '2024-05-05 03:45:16'),
    (104574, 'andy647', '98082450109724777384831', 1809, 'USA', 'Invalid', 0.0000, '2024-05-05 03:34:26', '2024-05-05 03:35:37'),
    (104573, 'andy647', '98082493165421897042', 5388, 'USA', 'Invalid', 0.0000, '2024-05-05 03:24:36', '2024-05-05 03:26:31')
]

cursor.executemany('''
INSERT INTO check_result (id, user, card_number, pin, country, result, balance, query_time, completion_time)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
''', data)

# 提交事务
conn.commit()

# 关闭连接
conn.close()

print("数据已成功插入到check_result表中。")
