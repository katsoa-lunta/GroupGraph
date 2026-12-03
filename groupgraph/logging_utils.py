"""日志脱敏：昵称 / uid 不外泄到日志。

红线要求日志粘贴里不出现真实昵称。按"长者优先"替换，避免短
昵称是长昵称子串时先替换短的留下残片。
"""

from __future__ import annotations

import logging

PLACEHOLDER = "[已脱敏]"


def redact(text: str, secrets) -> str:
    for s in sorted({str(x) for x in secrets if x}, key=len, reverse=True):
        text = text.replace(s, PLACEHOLDER)
    return text


class RedactFilter(logging.Filter):
    """logging 过滤器：在日志写出前把敏感词替换为占位符。"""

    def __init__(self, secrets) -> None:
        super().__init__()
        self._secrets = list(secrets)

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact(str(record.msg), self._secrets)
        record.args = ()
        return True
