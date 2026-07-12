import os
import sqlite3

def ElementAdd(db_name: str, data: dict) -> int:
    """
    向数据库中添加或更新多个键值对。
    如果键存在则覆盖，不存在则插入。
    支持传入值或带 vis 的字典。

    参数:
        db_name: 数据库文件名（可带或不带 .db）
        data: 字典，键为 key，值为字符串或包含 value/vis 的字典
              例如: {'user': 'Alice'} 或 {'user': {'value': 'Alice', 'vis': 0}}
    """
    if not db_name:
        raise ValueError("数据库名不能为空")
    if not db_name.endswith('.db'):
        db_name += '.db'
    db_path = os.path.join(os.getcwd(), db_name)
    if not os.path.isfile(db_path):
        raise FileNotFoundError(f"数据库文件 '{db_name}' 不存在于当前目录。")

    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS key_value (key TEXT PRIMARY KEY, value TEXT, vis INTEGER DEFAULT 0)')

    total = 0
    for key, item in data.items():
        if isinstance(item, dict):
            value = str(item.get('value', ''))
            vis = int(item.get('vis', 0))
        else:
            value = str(item)
            vis = 0
        c.execute('INSERT OR REPLACE INTO key_value (key, value, vis) VALUES (?, ?, ?)', (key, value, vis))
        total += c.rowcount

    conn.commit()
    conn.close()
    return total