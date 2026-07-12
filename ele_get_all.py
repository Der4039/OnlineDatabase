import os
import sqlite3

def GetAllKeys(db_name: str) -> list:
    """
    获取指定数据库文件（位于当前工作目录）中表 key_value 的所有键值对。
    返回列表，每个元素为 {'key': key, 'value': value, 'vis': vis}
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
    c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='key_value'")
    if not c.fetchone():
        conn.close()
        return []

    c.execute('SELECT key, value, vis FROM key_value')
    rows = c.fetchall()
    conn.close()
    return [{'key': row[0], 'value': row[1], 'vis': row[2]} for row in rows]