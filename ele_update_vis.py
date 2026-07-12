import os
import sqlite3

def UpdateVis(db_name: str, key: str, vis: int) -> int:
    """
    更新指定键的 vis 值（0 或 1）。
    返回受影响的行数（0 表示键不存在）。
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
    c.execute('UPDATE key_value SET vis = ? WHERE key = ?', (vis, key))
    conn.commit()
    affected = c.rowcount
    conn.close()
    return affected