import sqlite3
import os

def DatabaseSpawn(db_name: str) -> str:
    """
    在当前工作目录下生成一个 SQLite 数据库文件（.db）。

    Args:
        db_name (str): 数据库名称，可带或不带 .db 后缀。

    Returns:
        str: 生成的数据库文件的绝对路径。
    """
    # 确保文件名以 .db 结尾
    if not db_name.endswith('.db'):
        db_name += '.db'

    # 统一目录：当前工作目录
    base_dir = os.getcwd()
    db_path = os.path.join(base_dir, db_name)

    # 创建数据库文件（连接后关闭即生成空库）
    conn = sqlite3.connect(db_path)
    conn.close()

    return db_path