"""星火 OJ 的数据库维护入口。"""
import sys

from oj import db

if __name__ == '__main__':
    db.main()
else:
    sys.modules[__name__] = db
