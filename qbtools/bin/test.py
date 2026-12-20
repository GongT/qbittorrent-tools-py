import argparse

from qbtools.func import database, debug, hex


dbfile = "./backup.db"
tid = 5509

with database.Database(dbfile) as db:
    cur = db.select(where={"id": tid})
    original = db.select_raw(fields=["id", "libtorrent_resume_data"], where={"id": tid}).fetchone()

    debug.MAX_LIST_ELEMENT=100
    for item in cur:
        print("target_save_path:", item.target_save_path)
        print("download_path:", item.download_path)
        print("save_path:", item.resume.save_path)
        
        item.resume.save_path = item.resume.save_path.replace("/data", "/ATAD")
        
        if item.resume.encode() != original[1]:
            print(hex.hexcompare(item.resume.encode(), original[1]))
            print("resume data mismatch!")
        else:
            print("resume data match.")
