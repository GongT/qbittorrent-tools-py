import os
import pathlib
import sys

from qbtools.func import *

for key in ["PYTHONSTARTUP1", "PYTHONSTARTUP2"]:
    startup = os.environ.pop(key, None)
    if startup:
        startup_path = pathlib.Path(startup).expanduser()

        if startup_path.is_file():
            code_obj = compile(
                startup_path.read_text(encoding="utf-8"), str(startup_path), "exec"
            )
            exec(code_obj)


dbfile =  os.environ.pop("DBFILE", None)
if dbfile:
    import qbtools.func.database

    globals()["db"] = qbtools.func.database.Database(dbfile)
