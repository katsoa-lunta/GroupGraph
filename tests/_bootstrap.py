"""测试护栏：默认无条件禁止一切真实网络调用（socket 级补丁）。

任何测试都不允许访问真实网络（规范红线）。置环境变量
GG_TEST_ALLOW_NET=1 可显式解除（仅调试时临时使用，CI 不设置）。
"""

from __future__ import annotations

import os
import socket


class NetworkForbiddenError(RuntimeError):
    """测试护栏触发：禁止真实网络调用。"""


def _forbidden(*_args, **_kwargs):
    raise NetworkForbiddenError("测试禁止真实网络调用（socket 已被护栏补丁拦截）")


def install() -> None:
    if os.environ.get("GG_TEST_ALLOW_NET") == "1":
        return
    socket.socket = _forbidden  # type: ignore[assignment]
    socket.create_connection = _forbidden  # type: ignore[assignment]


install()
