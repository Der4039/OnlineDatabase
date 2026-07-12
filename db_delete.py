# db_delete.py
import os

def DatabaseDelete(db_name: str) -> str:
    """
    删除当前工作目录下指定的 SQLite 数据库文件（.db）。
    自动补全 .db 后缀，若文件不存在则抛出异常。

    Args:
        db_name (str): 数据库文件名（可带或不带 .db 后缀）。

    Returns:
        str: 被删除文件的绝对路径。

    Raises:
        FileNotFoundError: 当指定的数据库文件不存在时抛出。
        PermissionError: 当没有权限删除文件时抛出。
        OSError: 其他操作系统错误。
    """
    # 确保文件名以 .db 结尾
    if not db_name.endswith('.db'):
        db_name += '.db'

    # 构建完整路径（当前工作目录）
    db_path = os.path.join(os.getcwd(), db_name)

    # 检查文件是否存在
    if not os.path.isfile(db_path):
        raise FileNotFoundError(f"数据库文件 '{db_name}' 不存在于当前目录。")

    # 尝试删除文件
    try:
        os.remove(db_path)
    except PermissionError:
        raise PermissionError(f"没有权限删除文件 '{db_name}'。")
    except OSError as e:
        raise OSError(f"删除文件失败: {e}")

    return db_path
