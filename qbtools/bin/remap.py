import argparse
import pathlib
import sys
from typing import Any

from qbtools.func import database, debug, rename
from qbtools.func.type import TorrentEntry

parser = argparse.ArgumentParser(
    prog="qbtools.bin.remap",
    description="重新映射全部种子文件路径，不会实际移动文件",
    usage="python -m qbtools.bin.remap <当前根目录> <新的根目录>",
)

parser.add_argument("-d", "--database", help="数据库文件路径", required=True)
parser.add_argument("current_root", help="当前根目录", nargs=1)
parser.add_argument("new_root", help="新的根目录", nargs=1)

args = parser.parse_args()
dbfile = args.database
current_root = rename.make_path(args.current_root[0], True)
new_root = rename.make_path(args.new_root[0], True)


def check_path_key(obj: Any, key: str) -> bool:
    if hasattr(obj, key):
        return check_path(getattr(obj, key))
    return False


def check_path(path: str) -> bool:
    # 检查path是否在current_root，如果是则替换为new_root
    pathObj = pathlib.Path(path)
    return pathObj.is_relative_to(current_root)


def modify_path(obj: Any, key: str) -> str:
    old = getattr(obj, key)
    new_path = str(pathlib.Path(old).relative_to(current_root))
    new_path = str(pathlib.Path(new_root) / new_path)
    setattr(obj, key, new_path)
    # print(f"修改路径: {old} -> {new_path}")
    return new_path


def execute_one(item: TorrentEntry):
    change = 0
    update: dict[str, Any] = {}
    if check_path_key(item, "target_save_path"):
        change += 1
        new_path = modify_path(item, "target_save_path")
        update["target_save_path"] = new_path
    if check_path_key(item, "download_path"):
        change += 1
        new_path = modify_path(item, "download_path")
        update["download_path"] = new_path
    if check_path_key(item.resume, "save_path"):
        change += 1
        new_path = modify_path(item.resume, "save_path")
        update["libtorrent_resume_data"] = item.resume.encode()

    # if change != 0:
    #     print(f"项目 {item.id} 可以处理 {update}", file=sys.stderr)
    # else:
    #     print(f"项目 {item.id} 跳过", file=sys.stderr)

    return update


with database.Database(dbfile) as db:
    item = db.select(
        [
            "id",
            "target_save_path",
            "download_path",
            "libtorrent_resume_data",
        ],
    )

    i = 0
    for item in item:
        try:
            update = execute_one(item)
        except Exception as e:
            raise Exception(f"项目 {item.id} 处理失败: {e}") from e

        try:
            if update:
                db.update(item.id, update)
                i += 1

                if i % 100 == 0:
                    print(f"已处理 {i} 个项目.", file=sys.stderr)

        except Exception as e:
            raise Exception(f"项目 {item.id} 更新失败: {e}") from e

    print(f"共处理 {i} 个项目.")
    db.con.commit()
