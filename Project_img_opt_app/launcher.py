"""
一键P图 - Windows 桌面启动器
启动本地 Flask 服务 + 自动打开浏览器
"""

import sys
import os
import threading
import webbrowser
import time
import socket
import tempfile

# Windows 控制台 UTF-8 支持
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from app import app


def find_free_port(start=5000, end=5100):
    """自动寻找可用端口"""
    for port in range(start, end):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if s.connect_ex(('127.0.0.1', port)) != 0:
                return port
    return 5000


def main():
    port = find_free_port()
    url = f'http://127.0.0.1:{port}'

    print('=' * 50)
    print('   ✨ 一键P图 - AI智能图像美化 ✨')
    print('=' * 50)
    print()
    print(f'   🌐 本地服务: {url}')
    print(f'   📱 手机访问: http://{get_local_ip()}:{port}  (同WiFi下)')
    print()
    print('   浏览器将自动打开，如未打开请手动访问上述地址')
    print('   关闭本窗口即可退出程序')
    print()
    print('=' * 50)

    # 后台启动 Flask
    server_thread = threading.Thread(
        target=lambda: app.run(
            host='0.0.0.0',
            port=port,
            debug=False,
            use_reloader=False,
        ),
        daemon=True,
    )
    server_thread.start()

    # 等待服务就绪
    time.sleep(0.5)
    for _ in range(10):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                if s.connect_ex(('127.0.0.1', port)) == 0:
                    break
        except Exception:
            pass
        time.sleep(0.3)

    # 打开浏览器
    webbrowser.open(url)

    # 保持运行
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print()
        print('   正在退出...')
        sys.exit(0)


def get_local_ip():
    """获取本机局域网 IP"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(('8.8.8.8', 80))
            return s.getsockname()[0]
    except Exception:
        return '127.0.0.1'


if __name__ == '__main__':
    main()
