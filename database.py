import json, sqlite3, os, time, threading
from contextlib import contextmanager
import config as c

class Store:
    def __init__(self):
        self.pg = bool(c.DATABASE_URL)
        self.lock = threading.RLock()
        if not self.pg:
            os.makedirs(os.path.dirname(c.SQLITE_PATH) or '.', exist_ok=True)
        if not self.pg:
            with self.conn() as db: db.execute('PRAGMA journal_mode=WAL')
        with self.conn() as db:
            for sql in (
                'CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT NOT NULL)',
                'CREATE TABLE IF NOT EXISTS updates (id BIGINT PRIMARY KEY, chat BIGINT NOT NULL, payload TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0, created BIGINT NOT NULL)',
                'CREATE INDEX IF NOT EXISTS pending_updates ON updates(done,id)',
                'CREATE TABLE IF NOT EXISTS users (id BIGINT PRIMARY KEY, name TEXT NOT NULL, seen BIGINT NOT NULL)',
            ): db.execute(sql)
    @contextmanager
    def conn(self):
        if self.pg:
            import psycopg
            db = psycopg.connect(c.DATABASE_URL, connect_timeout=5)
        else:
            db = sqlite3.connect(c.SQLITE_PATH, timeout=5)
            db.execute('PRAGMA busy_timeout=5000')
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback(); raise
        finally: db.close()
    def q(self, sql): return sql.replace('?', '%s') if self.pg else sql
    def get(self, k, default=None):
        with self.conn() as db:
            row = db.execute(self.q('SELECT v FROM kv WHERE k=?'), (str(k),)).fetchone()
        return json.loads(row[0]) if row else default
    def put(self, k, value):
        with self.conn() as db:
            db.execute(self.q('INSERT INTO kv(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v'), (str(k), json.dumps(value, ensure_ascii=False)))
    def enqueue(self, update):
        msg = update.get('message') or update.get('callback_query', {}).get('message') or {}
        chat = msg.get('chat', {}).get('id')
        if chat is None: return
        with self.conn() as db:
            db.execute(self.q('INSERT INTO updates(id,chat,payload,created) VALUES(?,?,?,?) ON CONFLICT(id) DO NOTHING'), (update['update_id'], chat, json.dumps(update, ensure_ascii=False), int(time.time())))
    def pending(self, active, limit):
        with self.conn() as db:
            args = list(active)
            where = ' AND chat NOT IN (' + ','.join('?' for _ in args) + ')' if args else ''
            # Select the oldest update for each chat; different chats can run concurrently.
            sql = 'SELECT id,chat,payload FROM updates WHERE done=0'+where+' AND id IN (SELECT MIN(id) FROM updates WHERE done=0 GROUP BY chat) ORDER BY id LIMIT ?'
            return db.execute(self.q(sql), (*args, limit)).fetchall()
    def finish(self, uid):
        with self.conn() as db:
            db.execute(self.q('UPDATE updates SET done=1,payload=? WHERE id=?'), ('{}',uid))
            db.execute(self.q('DELETE FROM updates WHERE done=1 AND created<?'), (int(time.time())-7*86400,))
    def touch(self, uid, name):
        with self.conn() as db:
            db.execute(self.q('INSERT INTO users(id,name,seen) VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,seen=excluded.seen'), (uid,name[:100],int(time.time())))
    def users(self):
        with self.conn() as db: return db.execute('SELECT id,name,seen FROM users ORDER BY seen DESC').fetchall()
    def all_state(self):
        with self.conn() as db: return {k:json.loads(v) for k,v in db.execute('SELECT k,v FROM kv').fetchall()}
