import os

def DatabseFind():
    """
    扫描当前工作目录，返回所有 .db 文件的文件名列表。

    Returns:
        list: 包含所有 .db 文件名的列表（字符串），若无则返回空列表。
    """
    # 获取当前工作目录
    current_dir = os.getcwd()
    # 列出目录下所有条目
    all_entries = os.listdir(current_dir)
    # 过滤出以 .db 结尾的文件（且确保是文件，而非目录）
    db_files = [f for f in all_entries if f.endswith('.db') and os.path.isfile(os.path.join(current_dir, f))]
    return db_files

