import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'orbat.db')

def init_db(path=DB_PATH):
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute('''
    CREATE TABLE IF NOT EXISTS units (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        role TEXT,
        parent_id INTEGER
    )
    ''')

    # Migrate: add columns if missing
    cur.execute("PRAGMA table_info(units)")
    cols = [r[1] for r in cur.fetchall()]
    if 'group_name' not in cols:
        cur.execute("ALTER TABLE units ADD COLUMN group_name TEXT")
    if 'placed_at' not in cols:
        cur.execute("ALTER TABLE units ADD COLUMN placed_at TEXT")
    if 'specialisations' not in cols:
        cur.execute("ALTER TABLE units ADD COLUMN specialisations TEXT")
    if 'profile' not in cols:
        cur.execute("ALTER TABLE units ADD COLUMN profile TEXT")

    # Add rank column
    if 'rank' not in cols:
        cur.execute("ALTER TABLE units ADD COLUMN rank TEXT")

    # Create roles table if missing
    cur.execute("CREATE TABLE IF NOT EXISTS roles (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL, description TEXT)")
    # Seed some common roles if empty
    cur.execute('SELECT COUNT(1) FROM roles')
    if cur.fetchone()[0] == 0:
        cur.executemany('INSERT INTO roles (name, description) VALUES (?, ?)', [
            ('Rifleman', 'Standard rifleman'),
            ('Medic', 'Combat medic'),
            ('Squad Leader', 'Leads a squad'),
            ('Pilot', 'Aircraft pilot')
        ])

    # Trainings table and assignments
    cur.execute('''CREATE TABLE IF NOT EXISTS trainings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        description TEXT
    )''')
    cur.execute('''CREATE TABLE IF NOT EXISTS member_trainings (
        member_id INTEGER,
        training_id INTEGER,
        completed_at TEXT,
        PRIMARY KEY(member_id, training_id)
    )''')
    # seed trainings
    cur.execute('SELECT COUNT(1) FROM trainings')
    if cur.fetchone()[0] == 0:
        cur.executemany('INSERT INTO trainings (name, description) VALUES (?, ?)', [
            ('Phase 1','Basic combat course'),
            ('Marksman','Long range marksmanship'),
            ('Demolitions','Explosives handling'),
            ('Medic','Combat lifesaver')
        ])

    # Ranks table
    cur.execute('''CREATE TABLE IF NOT EXISTS ranks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        precedence INTEGER DEFAULT 0
    )''')
    cur.execute('SELECT COUNT(1) FROM ranks')
    if cur.fetchone()[0] == 0:
        cur.executemany('INSERT INTO ranks (name, precedence) VALUES (?, ?)', [
            ('Private', 1),
            ('Corporal', 2),
            ('Sergeant', 3),
            ('Lieutenant', 4),
            ('Captain', 5)
        ])
    # Insert sample data if empty
    cur.execute('SELECT COUNT(1) FROM units')
    if cur.fetchone()[0] == 0:
        from datetime import datetime, timedelta
        now = datetime.utcnow()
        cur.execute('INSERT INTO units (name, role, parent_id, group_name, placed_at) VALUES (?, ?, ?, ?, ?)',
                    ('Alpha Squad', 'Squad', None, 'squads', (now - timedelta(days=10)).isoformat()))
        cur.execute('INSERT INTO units (name, role, parent_id, group_name, placed_at) VALUES (?, ?, ?, ?, ?)',
                    ('Alpha 1', 'Rifleman', 1, 'squads', (now - timedelta(days=9, hours=2)).isoformat()))
        cur.execute('INSERT INTO units (name, role, parent_id, group_name, placed_at) VALUES (?, ?, ?, ?, ?)',
                    ('Alpha 2', 'Medic', 1, 'squads', (now - timedelta(days=8, hours=5)).isoformat()))
        cur.execute('INSERT INTO units (name, role, parent_id, group_name, placed_at) VALUES (?, ?, ?, ?, ?)',
                    ('Bravo Squad', 'Squad', None, 'squads', (now - timedelta(days=7)).isoformat()))

    # For existing rows that predate these columns, populate sensible defaults
    cur.execute("SELECT id FROM units WHERE group_name IS NULL OR placed_at IS NULL")
    missing = [r[0] for r in cur.fetchall()]
    if missing:
        from datetime import datetime, timedelta
        now = datetime.utcnow()
        for idx, uid in enumerate(missing):
            # Spread placed_at timestamps so timers look realistic
            placed = (now - timedelta(days=idx+1, hours=idx)).isoformat()
            cur.execute('UPDATE units SET group_name = COALESCE(group_name, ?), placed_at = COALESCE(placed_at, ?), specialisations = COALESCE(specialisations, ?), profile = COALESCE(profile, ?) WHERE id = ?',
                        ('squads', placed, '', '', uid))
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print('Initialized database at', DB_PATH)
