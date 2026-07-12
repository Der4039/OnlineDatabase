import sqlite3
import os

def ElementDelete(db_name: str, key: str) -> int:
    """
    从当前工作目录下的指定 SQLite 数据库文件中删除一个键值对（按主键 key 删除）。
    自动补全 .db 后缀，若文件不存在则抛出异常。

    Args:
        db_name (str): 数据库文件名（可带或不带 .db 后缀）。
        key (str): 要删除的键（即主键值）。

    Returns:
        int: 被删除的行数（0 表示未找到该键，1 表示删除成功）。

    Raises:
        FileNotFoundError: 当指定的数据库文件不存在时抛出。
    """
    # 确保文件名以 .db 结尾
    if not db_name.endswith('.db'):
        db_name += '.db'

    # 构建完整路径（当前工作目录）
    db_path = os.path.join(os.getcwd(), db_name)

    # 检查文件是否存在
    if not os.path.isfile(db_path):
        raise FileNotFoundError(f"数据库文件 '{db_name}' 不存在于当前目录。")

    # 连接数据库
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 执行删除操作（基于主键 key）
    cursor.execute('DELETE FROM key_value WHERE key = ?', (key,))
    deleted_rows = cursor.rowcount

    conn.commit()
    conn.close()

    return deleted_rows

# 简单的测试示例（运行本文件时执行）
if __name__ == '__main__':
    try:
        # 假设当前目录已有 test_db.db，且存在键为 'username' 的记录
        rows = ElementDelete("test_db", "username")
        if rows > 0:
            print(f"成功删除 {rows} 条记录（键：'username'）。")
        else:
            print("未找到该键，没有记录被删除。")
    except FileNotFoundError as e:
        print(e)
        print("请先使用 DatabaseSpawn 创建数据库文件，并使用 ElementAdd 添加数据。")