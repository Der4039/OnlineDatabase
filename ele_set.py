import os
import sqlite3

def SetKeyValue(db_name: str, key: str, value: str) -> int:
    """
    设置指定键的值为字符串。
    如果键存在则更新 value（不改变 vis），不存在则插入（vis 默认为 0）。
    """
    if not db_name or not key:
        raise ValueError("数据库名和键不能为空")
    if not db_name.endswith('.db'):
        db_name += '.db'
    db_path = os.path.join(os.getcwd(), db_name)
    if not os.path.isfile(db_path):
        raise FileNotFoundError(f"数据库文件 '{db_name}' 不存在于当前目录。")

    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS key_value (key TEXT PRIMARY KEY, value TEXT, vis INTEGER DEFAULT 0)')

    # 尝试更新
    c.execute('UPDATE key_value SET value = ? WHERE key = ?', (value, key))
    if c.rowcount == 0:
        # 不存在则插入，vis 默认为 0
        c.execute('INSERT INTO key_value (key, value, vis) VALUES (?, ?, 0)', (key, value))
        affected = 1
    else:
        affected = c.rowcount

    conn.commit()
    conn.close()
    return affected