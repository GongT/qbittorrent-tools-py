import argparse

from qbtools.func import database
from qbtools.tools import debug

parser = argparse.ArgumentParser(
    prog="qbtools.bin.show",
    description="显示数据库中的种子信息",
    usage="python -m qbtools.bin.show <database file> <id>",
)

parser.add_argument("-d", "--database", help="数据库文件路径", required=True)
parser.add_argument("id", help="种子ID", nargs=1)
parser.add_argument("-m", "--max", help="最大显示元素数", type=int)

args = parser.parse_args()
dbfile = args.database
tid = int(args.id[0])

with database.Database(dbfile) as db:
    cur = db.select(where={"id": tid})
    if args.max is not None:
        debug.MAX_LIST_ELEMENT = args.max

    for item in cur:
        print(debug.debug_object(item))
    else:
        print(f"未找到 ID 为 {tid} 的记录.")
