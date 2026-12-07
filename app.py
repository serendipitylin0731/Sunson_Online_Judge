"""星火 OJ 的命令行启动入口。"""
import sys

from oj import app

if __name__ == '__main__':
    app.main()
else:
    sys.modules[__name__] = app
