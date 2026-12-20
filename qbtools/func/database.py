import pprint
import sqlite3
from collections.abc import Iterator
from typing import Any

from . import type


class Database:
    con: sqlite3.Connection

    def __init__(self, dbfile: str):
        self.con = sqlite3.connect(dbfile)

    def close(self):
        self.con.close()

    def execute(self, query: str, params: tuple = ()):
        cur = self.con.cursor()
        cur.execute(query, params)
        return cur.fetchall()

    def cursor(self):
        return self.con.cursor()

    def select(
        self, fields: list[str] = ["*"], where: dict[str, Any] = {}
    ) -> Iterator[type.TorrentEntry]:
        query = f"SELECT {', '.join(fields)} FROM torrents"
        params = tuple(where.values())
        if where:
            query += " WHERE " + " AND ".join(f"{k}=?" for k in where.keys())
        cur = self.con.cursor()
        cur.execute(query, params)

        cur.row_factory = make_entry_instance
        return cur

    def select_raw(
        self, fields: list[str] = ["*"], where: dict[str, Any] = {}
    ) -> sqlite3.Cursor:
        query = f"SELECT {', '.join(fields)} FROM torrents"
        params = tuple(where.values())
        if where:
            query += " WHERE " + " AND ".join(f"{k}=?" for k in where.keys())
        cur = self.con.cursor()
        cur.execute(query, params)

        return cur

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def update(self, id: int, update: dict[str, Any]):
        if not update:
            return
        set_clause = ", ".join(f"{k}=?" for k in update.keys())
        params = tuple(update.values()) + (id,)
        query = f"UPDATE torrents SET {set_clause} WHERE id=?"
        # print("query:", query, "params:", params)
        self.con.execute(query, params)


def make_entry_instance(cursor: sqlite3.Cursor, row: tuple[Any]) -> type.TorrentEntry:
    di = build_dict([col[0] for col in cursor.description], row)
    try:
        return type.TorrentEntry(di)
    except Exception as e:
        if "libtorrent_resume_data" in di:
            del di["libtorrent_resume_data"]
        if "metadata" in di:
            del di["metadata"]

        raise ValueError(f"无法解析数据库内容 ({di})") from e


def build_dict(keys: list[str], values: tuple[Any]):
    return {k: v for k, v in zip(keys, values)}
