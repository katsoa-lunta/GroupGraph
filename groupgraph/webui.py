"""极简本地 Web 界面：http.server，仅绑定 127.0.0.1。

隐私表述与实现一致：只监听回环地址，数据不出本机。
"""

from __future__ import annotations

import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


def serve(directory: str = ".", port: int = 8000) -> None:
    handler = functools.partial(SimpleHTTPRequestHandler, directory=directory)
    # 只绑回环地址：不监听外部接口，这是隐私红线的一部分
    server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    print(f"本地界面：http://127.0.0.1:{port}/ （仅本机回环，数据不出本机；Ctrl+C 停止）")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
