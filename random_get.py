import random

def RandomGet(s: str) -> str:
    """
    从字符串 s 中随机返回一个字符。

    Args:
        s (str): 输入字符串。

    Returns:
        str: 随机选取的一个字符。

    Raises:
        ValueError: 如果输入字符串为空，则抛出此异常。
    """
    if not s:  # 空字符串或 None
        raise ValueError("输入字符串不能为空")
    return random.choice(s)