import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).resolve().parent / "findit.db"

def connect():
    db = sqlite3.connect(DB_PATH, check_same_thread=False)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS lost_reports (
          id INTEGER PRIMARY KEY AUTOINCREMENT, owner_name TEXT NOT NULL,
          user_type TEXT NOT NULL, university_id TEXT NOT NULL, department TEXT NOT NULL,
          role_class TEXT NOT NULL, item_name TEXT NOT NULL, category TEXT NOT NULL,
          description TEXT, last_seen_location TEXT NOT NULL, lost_date TEXT NOT NULL,
          lost_time TEXT, old_photo TEXT, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS found_reports (
          id INTEGER PRIMARY KEY AUTOINCREMENT, finder_name TEXT NOT NULL,
          finder_type TEXT NOT NULL, finder_id TEXT, finder_department TEXT,
          item_name TEXT, category TEXT NOT NULL, description TEXT,
          found_location TEXT NOT NULL, found_date TEXT NOT NULL, found_time TEXT,
          found_photo TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS contact_requests (
          id INTEGER PRIMARY KEY AUTOINCREMENT, lost_id INTEGER NOT NULL,
          found_id INTEGER NOT NULL, owner_message TEXT, status TEXT DEFAULT 'Pending',
          admin_notes TEXT, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS item_status (
          report_type TEXT NOT NULL, report_id INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'Open',
          updated_at TEXT NOT NULL, PRIMARY KEY(report_type, report_id));
        """)
        db.commit()

def _insert(table, data, fields):
    vals = [data.get(k, "") for k in fields]
    with connect() as db:
        cur = db.execute(
            f"INSERT INTO {table} ({','.join(fields)},created_at) VALUES ({','.join(['?']*len(fields))},?)",
            vals + [datetime.now().isoformat(timespec="seconds")])
        rid = cur.lastrowid
        typ = "Lost" if table == "lost_reports" else "Found"
        db.execute("INSERT OR REPLACE INTO item_status VALUES(?,?,?,?)",
                   (typ, rid, "Open", datetime.now().isoformat(timespec="seconds")))
        db.commit()
        return rid

def insert_lost(d):
    return _insert("lost_reports", d, ["owner_name","user_type","university_id","department","role_class","item_name","category","description","last_seen_location","lost_date","lost_time","old_photo"])

def insert_found(d):
    return _insert("found_reports", d, ["finder_name","finder_type","finder_id","finder_department","item_name","category","description","found_location","found_date","found_time","found_photo"])

def get_lost():
    with connect() as db:
        return [dict(x) for x in db.execute("""SELECT l.*,COALESCE(s.status,'Open') status FROM lost_reports l LEFT JOIN item_status s ON s.report_type='Lost' AND s.report_id=l.id ORDER BY l.id DESC""")]
def get_found():
    with connect() as db:
        return [dict(x) for x in db.execute("""SELECT f.*,COALESCE(s.status,'Open') status FROM found_reports f LEFT JOIN item_status s ON s.report_type='Found' AND s.report_id=f.id ORDER BY f.id DESC""")]
def get_requests():
    with connect() as db:
        return [dict(x) for x in db.execute("""SELECT c.*,l.owner_name,l.university_id,l.item_name lost_item,l.last_seen_location,
        f.finder_name,f.finder_type,f.finder_id,f.finder_department,f.item_name found_item,f.found_location,f.found_photo
        FROM contact_requests c JOIN lost_reports l ON l.id=c.lost_id JOIN found_reports f ON f.id=c.found_id ORDER BY c.id DESC""")]
def request_contact(lost_id, found_id, message):
    with connect() as db:
        old = db.execute("SELECT id FROM contact_requests WHERE lost_id=? AND found_id=? AND status IN ('Pending','Under Review')",(lost_id,found_id)).fetchone()
        if old: return None
        cur = db.execute("INSERT INTO contact_requests(lost_id,found_id,owner_message,status,created_at) VALUES(?,?,?,'Pending',?)",
                         (lost_id,found_id,message,datetime.now().isoformat(timespec="seconds")))
        db.commit()
        return cur.lastrowid
def update_request(rid, status, notes):
    with connect() as db:
        db.execute("UPDATE contact_requests SET status=?,admin_notes=? WHERE id=?",(status,notes,rid))
        db.commit()
def update_status(kind, rid, status):
    with connect() as db:
        db.execute("""INSERT INTO item_status VALUES(?,?,?,?) ON CONFLICT(report_type,report_id)
        DO UPDATE SET status=excluded.status,updated_at=excluded.updated_at""",
        (kind,rid,status,datetime.now().isoformat(timespec="seconds")))
        db.commit()
def get_counts():
    lost, found, req = get_lost(), get_found(), get_requests()
    return {"lost":len(lost),"found":len(found),
            "returned":sum(x["status"]=="Returned" for x in lost),
            "pending":sum(x["status"] in ("Pending","Under Review") for x in req)}
