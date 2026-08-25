import os
import sqlite3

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
"""


class Store:
    def __init__(self, db_path):
        self.db_path = db_path
        if db_path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        # 单连接：文件库与 :memory: 统一，避免 :memory: 每次新建库导致 schema 丢失
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def _rows(self, cur):
        return [dict(r) for r in cur.fetchall()]

    # ---- food_db ----
    def add_food(self, name, calories, protein, fat, carb, mass, per="份"):
        with self._conn as c:
            cur = c.execute(
                "INSERT INTO food_db(name, calories, protein, fat, carb, mass, per) "
                "VALUES(?,?,?,?,?,?,?)",
                (name, calories, protein, fat, carb, mass, per),
            )
            return cur.lastrowid

    def list_foods(self, query=""):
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
        with self._conn as c:
            c.execute(f"UPDATE food_db SET {sets} WHERE id=?", vals)

    # ---- meal_entries ----
    def add_meal(self, date, meal_type, source, food_name, calories, protein, fat, carb, mass, note=""):
        import datetime
        ts = datetime.datetime.now().isoformat(timespec="seconds")
        with self._conn as c:
            cur = c.execute(
                "INSERT INTO meal_entries(ts, date, meal_type, source, food_name, "
                "calories, protein, fat, carb, mass, note) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (ts, date, meal_type, source, food_name, calories, protein, fat, carb, mass, note),
            )
            return cur.lastrowid

    def delete_meal(self, meal_id):
        with self._conn as c:
            c.execute("DELETE FROM meal_entries WHERE id=?", (meal_id,))

    def meals_on(self, date):
        cur = self._conn.execute("SELECT * FROM meal_entries WHERE date=? ORDER BY ts", (date,))
        return self._rows(cur)

    def meals_between(self, d_from, d_to):
        cur = self._conn.execute(
            "SELECT * FROM meal_entries WHERE date BETWEEN ? AND ? ORDER BY date, ts",
            (d_from, d_to),
        )
        return self._rows(cur)

    # ---- goals ----
    def set_goal(self, date, calories, protein, fat, carb):
        with self._conn as c:
            c.execute(
                "INSERT INTO daily_goals(date, target_calories, target_protein, target_fat, target_carb) "
                "VALUES(?,?,?,?,?) ON CONFLICT(date) DO UPDATE SET "
                "target_calories=excluded.target_calories, target_protein=excluded.target_protein, "
                "target_fat=excluded.target_fat, target_carb=excluded.target_carb",
                (date, calories, protein, fat, carb),
            )

    def get_goal(self, date):
        cur = self._conn.execute("SELECT * FROM daily_goals WHERE date=?", (date,))
        row = cur.fetchone()
        return dict(row) if row else None

    # ---- settings ----
    def set_setting(self, key, value):
        with self._conn as c:
            c.execute("INSERT INTO settings(key, value) VALUES(?,?) "
                      "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))

    def get_setting(self, key, default=None):
        cur = self._conn.execute("SELECT value FROM settings WHERE key=?", (key,))
        row = cur.fetchone()
        return row["value"] if row else default
