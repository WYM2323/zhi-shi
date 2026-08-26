import os
import sqlite3
import threading

SCHEMA = """
CREATE TABLE IF NOT EXISTS food_db (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    calories REAL, protein REAL, fat REAL, carb REAL, mass REAL,
    per TEXT DEFAULT '份'
);
CREATE TABLE IF NOT EXISTS meal_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    date TEXT NOT NULL,
    meal_type TEXT NOT NULL,
    source TEXT NOT NULL,
    food_name TEXT NOT NULL,
    calories REAL, protein REAL, fat REAL, carb REAL, mass REAL,
    note TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS daily_goals (
    date TEXT PRIMARY KEY,
    target_calories REAL, target_protein REAL, target_fat REAL, target_carb REAL
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS day_snapshots (
    date TEXT PRIMARY KEY,
    calories REAL, protein REAL, fat REAL, carb REAL, mass REAL,
    saved_ts TEXT NOT NULL
);
"""


class Store:
    """线程安全的 SQLite 存储层。

    说明：Gradio/FastAPI 会在工作线程里调用 handler，因此连接使用
    check_same_thread=False，并用 RLock 串行化所有读写，保证单进程多线程安全。
    """

    def __init__(self, db_path):
        self.db_path = db_path
        if db_path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        # 单连接：文件库与 :memory: 统一，避免 :memory: 每次新建库导致 schema 丢失
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    def _rows(self, cur):
        return [dict(r) for r in cur.fetchall()]

    # ---- food_db ----
    def add_food(self, name, calories, protein, fat, carb, mass, per="份"):
        with self._lock:
            with self._conn:
                cur = self._conn.execute(
                    "INSERT INTO food_db(name, calories, protein, fat, carb, mass, per) "
                    "VALUES(?,?,?,?,?,?,?)",
                    (name, calories, protein, fat, carb, mass, per),
                )
                return cur.lastrowid

    def list_foods(self, query=""):
        with self._lock:
            if query:
                cur = self._conn.execute("SELECT * FROM food_db WHERE name LIKE ? ORDER BY name", (f"%{query}%",))
            else:
                cur = self._conn.execute("SELECT * FROM food_db ORDER BY name")
            return self._rows(cur)

    def update_food(self, fid, **fields):
        allowed = {"name", "calories", "protein", "fat", "carb", "mass", "per"}
        cols = [k for k in fields if k in allowed]
        if not cols:
            return
        sets = ", ".join(f"{k}=?" for k in cols)
        vals = [fields[k] for k in cols] + [fid]
        with self._lock:
            with self._conn:
                self._conn.execute(f"UPDATE food_db SET {sets} WHERE id=?", vals)

    # ---- meal_entries ----
    def add_meal(self, date, meal_type, source, food_name, calories, protein, fat, carb, mass, note=""):
        import datetime
        ts = datetime.datetime.now().isoformat(timespec="seconds")
        with self._lock:
            with self._conn:
                cur = self._conn.execute(
                    "INSERT INTO meal_entries(ts, date, meal_type, source, food_name, "
                    "calories, protein, fat, carb, mass, note) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (ts, date, meal_type, source, food_name, calories, protein, fat, carb, mass, note),
                )
                return cur.lastrowid

    def delete_meal(self, meal_id):
        with self._lock:
            with self._conn:
                self._conn.execute("DELETE FROM meal_entries WHERE id=?", (meal_id,))

    def meals_on(self, date):
        with self._lock:
            cur = self._conn.execute("SELECT * FROM meal_entries WHERE date=? ORDER BY ts", (date,))
            return self._rows(cur)

    def meals_between(self, d_from, d_to):
        with self._lock:
            cur = self._conn.execute(
                "SELECT * FROM meal_entries WHERE date BETWEEN ? AND ? ORDER BY date, ts",
                (d_from, d_to),
            )
            return self._rows(cur)

    # ---- goals ----
    def set_goal(self, date, calories, protein, fat, carb):
        with self._lock:
            with self._conn:
                self._conn.execute(
                    "INSERT INTO daily_goals(date, target_calories, target_protein, target_fat, target_carb) "
                    "VALUES(?,?,?,?,?) ON CONFLICT(date) DO UPDATE SET "
                    "target_calories=excluded.target_calories, target_protein=excluded.target_protein, "
                    "target_fat=excluded.target_fat, target_carb=excluded.target_carb",
                    (date, calories, protein, fat, carb),
                )

    def get_goal(self, date):
        with self._lock:
            cur = self._conn.execute("SELECT * FROM daily_goals WHERE date=?", (date,))
            row = cur.fetchone()
            return dict(row) if row else None

    # ---- settings ----
    def set_setting(self, key, value):
        with self._lock:
            with self._conn:
                self._conn.execute("INSERT INTO settings(key, value) VALUES(?,?) "
                                   "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))

    def get_setting(self, key, default=None):
        with self._lock:
            cur = self._conn.execute("SELECT value FROM settings WHERE key=?", (key,))
            row = cur.fetchone()
            return row["value"] if row else default

    # ---- 三餐快照（保存/读取） ----
    def save_snapshot(self, date, calories, protein, fat, carb, mass, saved_ts=None):
        import datetime
        saved_ts = saved_ts or datetime.datetime.now().isoformat(timespec="seconds")
        with self._lock:
            with self._conn:
                self._conn.execute(
                    "INSERT INTO day_snapshots(date, calories, protein, fat, carb, mass, saved_ts) "
                    "VALUES(?,?,?,?,?,?,?) ON CONFLICT(date) DO UPDATE SET "
                    "calories=excluded.calories, protein=excluded.protein, fat=excluded.fat, "
                    "carb=excluded.carb, mass=excluded.mass, saved_ts=excluded.saved_ts",
                    (date, calories, protein, fat, carb, mass, saved_ts),
                )

    def get_snapshot(self, date):
        with self._lock:
            cur = self._conn.execute("SELECT * FROM day_snapshots WHERE date=?", (date,))
            row = cur.fetchone()
            return dict(row) if row else None

    def get_latest_snapshot(self):
        with self._lock:
            cur = self._conn.execute(
                "SELECT * FROM day_snapshots ORDER BY saved_ts DESC, date DESC LIMIT 1")
            row = cur.fetchone()
            return dict(row) if row else None

    # ---- 三餐清空 ----
    def clear_meals(self, date, meal_types):
        ph = ",".join("?" for _ in meal_types)
        with self._lock:
            with self._conn:
                self._conn.execute(
                    f"DELETE FROM meal_entries WHERE date=? AND meal_type IN ({ph})",
                    [date, *meal_types],
                )
