CREATE_USERS_TABLE = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER UNIQUE NOT NULL,
    username TEXT,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('worker', 'foreman', 'admin')),
    object_id INTEGER,
    hourly_rate REAL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT 1,
    FOREIGN KEY (object_id) REFERENCES objects(id)
);
"""

CREATE_OBJECTS_TABLE = """
CREATE TABLE IF NOT EXISTS objects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    address TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT 1
);
"""

CREATE_TIME_LOGS_TABLE = """
CREATE TABLE IF NOT EXISTS time_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    object_id INTEGER NOT NULL,
    clock_in TIMESTAMP,
    clock_out TIMESTAMP,
    total_hours REAL,
    date DATE NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (object_id) REFERENCES objects(id)
);
"""

CREATE_BREAKS_TABLE = """
CREATE TABLE IF NOT EXISTS breaks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    time_log_id INTEGER NOT NULL,
    break_start TIMESTAMP NOT NULL,
    break_end TIMESTAMP,
    duration_minutes INTEGER,
    FOREIGN KEY (time_log_id) REFERENCES time_logs(id)
);
"""

CREATE_SALARIES_TABLE = """
CREATE TABLE IF NOT EXISTS salaries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    total_hours REAL NOT NULL,
    hourly_rate REAL NOT NULL,
    total_amount REAL NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
"""

TABLES = [
    CREATE_OBJECTS_TABLE,
    CREATE_USERS_TABLE,
    CREATE_TIME_LOGS_TABLE,
    CREATE_BREAKS_TABLE,
    CREATE_SALARIES_TABLE,
]
