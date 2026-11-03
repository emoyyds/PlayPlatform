"""兼容旧引用：配置本体已迁移至 app/config.py。

新代码请使用 ``from app.config import Config``。
"""

from app.config import Config

__all__ = ['Config']
