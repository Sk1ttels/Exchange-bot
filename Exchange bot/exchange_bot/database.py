import aiosqlite
from datetime import datetime
from config import DATABASE_PATH


async def init_db():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                username TEXT,
                full_name TEXT NOT NULL,
                is_admin INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS teams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                created_by INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS employee_teams (
                employee_id INTEGER NOT NULL,
                team_id INTEGER NOT NULL,
                PRIMARY KEY (employee_id, team_id),
                FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
                FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                team_id INTEGER NOT NULL,
                direction TEXT NOT NULL,
                fiat_currency TEXT NOT NULL,
                fiat_amount REAL NOT NULL,
                crypto_currency TEXT NOT NULL,
                crypto_amount REAL,
                profit_uah REAL,
                client_info TEXT,
                notes TEXT,
                status TEXT DEFAULT 'pending',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                completed_at TEXT,
                FOREIGN KEY (employee_id) REFERENCES employees(id),
                FOREIGN KEY (team_id) REFERENCES teams(id)
            );
        """)
        await db.commit()


# ── EMPLOYEES ──────────────────────────────────────────────────────────────

async def add_employee(telegram_id: int, username: str, full_name: str, is_admin: int = 0):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO employees (telegram_id, username, full_name, is_admin) VALUES (?,?,?,?)",
            (telegram_id, username, full_name, is_admin),
        )
        await db.commit()


async def get_employee(telegram_id: int) -> dict | None:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM employees WHERE telegram_id = ?", (telegram_id,)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None


async def get_employee_by_id(emp_id: int) -> dict | None:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM employees WHERE id = ?", (emp_id,)) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None


async def list_employees() -> list[dict]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM employees ORDER BY full_name") as cur:
            return [dict(r) for r in await cur.fetchall()]


async def delete_employee(emp_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("DELETE FROM employees WHERE id = ?", (emp_id,))
        await db.commit()


# ── TEAMS ──────────────────────────────────────────────────────────────────

async def create_team(name: str, created_by: int) -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cur = await db.execute(
            "INSERT INTO teams (name, created_by) VALUES (?,?)", (name, created_by)
        )
        await db.commit()
        return cur.lastrowid


async def list_teams() -> list[dict]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM teams ORDER BY name") as cur:
            return [dict(r) for r in await cur.fetchall()]


async def get_team(team_id: int) -> dict | None:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM teams WHERE id = ?", (team_id,)) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None


async def delete_team(team_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("DELETE FROM teams WHERE id = ?", (team_id,))
        await db.commit()


async def assign_employee_to_team(emp_id: int, team_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO employee_teams (employee_id, team_id) VALUES (?,?)",
            (emp_id, team_id),
        )
        await db.commit()


async def remove_employee_from_team(emp_id: int, team_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "DELETE FROM employee_teams WHERE employee_id=? AND team_id=?",
            (emp_id, team_id),
        )
        await db.commit()


async def get_employee_teams(emp_id: int) -> list[dict]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """SELECT t.* FROM teams t
               JOIN employee_teams et ON et.team_id = t.id
               WHERE et.employee_id = ?
               ORDER BY t.name""",
            (emp_id,),
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]


async def get_team_employees(team_id: int) -> list[dict]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """SELECT e.* FROM employees e
               JOIN employee_teams et ON et.employee_id = e.id
               WHERE et.team_id = ?
               ORDER BY e.full_name""",
            (team_id,),
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]


# ── ORDERS ─────────────────────────────────────────────────────────────────

async def create_order(
    employee_id: int,
    team_id: int,
    direction: str,
    fiat_currency: str,
    fiat_amount: float,
    crypto_currency: str,
    client_info: str = "",
) -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cur = await db.execute(
            """INSERT INTO orders
               (employee_id, team_id, direction, fiat_currency, fiat_amount,
                crypto_currency, client_info, status)
               VALUES (?,?,?,?,?,?,?,'pending')""",
            (employee_id, team_id, direction, fiat_currency, fiat_amount,
             crypto_currency, client_info),
        )
        await db.commit()
        return cur.lastrowid


async def complete_order(order_id: int, crypto_amount: float, profit_uah: float, notes: str = ""):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            """UPDATE orders SET status='completed', crypto_amount=?, profit_uah=?,
               notes=?, completed_at=? WHERE id=?""",
            (crypto_amount, profit_uah, notes, datetime.now().isoformat(timespec="seconds"), order_id),
        )
        await db.commit()


async def cancel_order(order_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE orders SET status='cancelled' WHERE id=?", (order_id,)
        )
        await db.commit()


async def get_order(order_id: int) -> dict | None:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM orders WHERE id=?", (order_id,)) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None


async def get_employee_orders(emp_id: int, status: str | None = None) -> list[dict]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        if status:
            async with db.execute(
                "SELECT * FROM orders WHERE employee_id=? AND status=? ORDER BY created_at DESC",
                (emp_id, status),
            ) as cur:
                return [dict(r) for r in await cur.fetchall()]
        else:
            async with db.execute(
                "SELECT * FROM orders WHERE employee_id=? ORDER BY created_at DESC",
                (emp_id,),
            ) as cur:
                return [dict(r) for r in await cur.fetchall()]


async def get_team_orders(team_id: int, status: str | None = None) -> list[dict]:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        if status:
            async with db.execute(
                "SELECT * FROM orders WHERE team_id=? AND status=? ORDER BY created_at DESC",
                (team_id, status),
            ) as cur:
                return [dict(r) for r in await cur.fetchall()]
        else:
            async with db.execute(
                "SELECT * FROM orders WHERE team_id=? ORDER BY created_at DESC",
                (team_id,),
            ) as cur:
                return [dict(r) for r in await cur.fetchall()]


# ── REPORTS ────────────────────────────────────────────────────────────────

async def get_stats_for_employee(emp_id: int, date_from: str = "", date_to: str = "") -> dict:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        where = "employee_id=? AND status='completed'"
        params: list = [emp_id]
        if date_from:
            where += " AND date(created_at) >= ?"
            params.append(date_from)
        if date_to:
            where += " AND date(created_at) <= ?"
            params.append(date_to)

        async with db.execute(
            f"SELECT COUNT(*), COALESCE(SUM(profit_uah),0) FROM orders WHERE {where}",
            params,
        ) as cur:
            row = await cur.fetchone()
            return {"count": row[0], "profit": row[1]}


async def get_stats_for_team(team_id: int, date_from: str = "", date_to: str = "") -> dict:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        where = "team_id=? AND status='completed'"
        params: list = [team_id]
        if date_from:
            where += " AND date(created_at) >= ?"
            params.append(date_from)
        if date_to:
            where += " AND date(created_at) <= ?"
            params.append(date_to)

        async with db.execute(
            f"SELECT COUNT(*), COALESCE(SUM(profit_uah),0) FROM orders WHERE {where}",
            params,
        ) as cur:
            row = await cur.fetchone()
            return {"count": row[0], "profit": row[1]}


async def get_full_report(date_from: str = "", date_to: str = "") -> list[dict]:
    """Returns per-employee stats for all employees."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        where = "o.status='completed'"
        params: list = []
        if date_from:
            where += " AND date(o.created_at) >= ?"
            params.append(date_from)
        if date_to:
            where += " AND date(o.created_at) <= ?"
            params.append(date_to)

        async with db.execute(
            f"""SELECT e.full_name, e.username,
                       COUNT(o.id) AS deals,
                       COALESCE(SUM(o.profit_uah), 0) AS profit
                FROM employees e
                LEFT JOIN orders o ON o.employee_id = e.id AND {where}
                GROUP BY e.id
                ORDER BY profit DESC""",
            params,
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]
