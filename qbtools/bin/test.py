import pprint

import qbtools.func.database
import qbtools.func.debug
import qbtools.func.type

dbfile = "./backup.db"
with qbtools.func.database.Database(dbfile) as db:
    r: qbtools.func.type.TorrentEntry = db.select().fetchone()
    # print(r)
    
    print(r)
