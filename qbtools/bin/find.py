import argparse
import sys
import traceback
from pprint import pprint

import qbtools.func.database
from qbtools.func.debug import debug_object

parser = argparse.ArgumentParser(
    prog="qbtools.bin.find",
    description="从种子标题和文件名中查找指定字符串",
    usage="python -m qbtools.bin.find <string to find>",
)

parser.add_argument("database", help="数据库文件路径")
parser.add_argument("filename", help="要查找的文件名", nargs="+")

args = parser.parse_args()
dbfile = args.database
search = " ".join(args.filename).lower()


is_tty = sys.stdout.isatty()


def try_match(id: int, val: str, where: str):
    if type(val) is not str:
        return False
    # print(f"Checking {search} in {val} ?")
    if search in val.lower():
        if is_tty:
            pos = val.lower().find(search)
            colored = (
                val[:pos]
                + f"\x1b[38;5;9;1m{val[pos:pos+len(search)]}\033[0m"
                + val[pos + len(search) :]
            )
            print(f"找到id为 {str(id).rjust(10)} 的记录: {where} = '{colored}'")
        else:
            print(f"{str(id)}: {where} = '{val}'")
        return True
    return False


def try_match_list(id: int, vals: list[str], where: str):
    for i in vals:
        if try_match(id, i, where):
            return True
    return False


with qbtools.func.database.Database(dbfile) as db:
    cur = db.select(
        ["id", "name", "target_save_path", "libtorrent_resume_data", "metadata"]
    )

    for item in cur:
        try:
            if try_match(item.id, item.name, "标题"):
                continue
            if item.target_save_path and try_match(
                item.id, item.target_save_path, "保存路径"
            ):
                continue

            if try_match(item.id, item.resume.name, "种子标题"):
                continue

            if try_match_list(
                item.id, item.resume.mapped_files.raw_typed(str), "文件名"
            ):
                continue

            files = item.metadata.info.getFileNames()
            if try_match_list(item.id, files, "文件名"):
                continue
        except Exception as e:
            print(f"读取时出现异常 {item}", file=sys.stderr)
            traceback.print_exception(e)
            raise e

print(f"No result.")
