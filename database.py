import sqlite3

DB_NAME = "bot_database.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    # جدول الرتب
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS roles (
            chat_id INTEGER,
            user_id INTEGER,
            role TEXT,
            PRIMARY KEY (chat_id, user_id)
        )
    ''')
    # جدول التحذيرات
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS warns (
            chat_id INTEGER,
            user_id INTEGER,
            count INTEGER DEFAULT 0,
            PRIMARY KEY (chat_id, user_id)
        )
    ''')
    # جدول الإعدادات
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            chat_id INTEGER,
            key TEXT,
            value TEXT,
            PRIMARY KEY (chat_id, key)
        )
    ''')
    # جدول الردود
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS replies (
            chat_id INTEGER,
            trigger TEXT,
            type TEXT,
            response TEXT,
            PRIMARY KEY (chat_id, trigger)
        )
    ''')
    conn.commit()
    conn.close()

def set_role(chat_id, user_id, role):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO roles (chat_id, user_id, role) VALUES (?, ?, ?)", (chat_id, user_id, role))
    conn.commit()
    conn.close()

def get_role(chat_id, user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT role FROM roles WHERE chat_id = ? AND user_id = ?", (chat_id, user_id))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else "member"

def founder_exists(chat_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM roles WHERE chat_id = ? AND role = 'founder'", (chat_id,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def can_manage(actor_role, target_role):
    hierarchy = {"founder": 4, "owner": 3, "manager": 2, "admin": 1, "member": 0}
    return hierarchy.get(actor_role, 0) > hierarchy.get(target_role, 0)

# ... (باقي الدوال اللي إنت كاتبها زي add_warn, get_warns ... إلخ)
# لو إنت واثق في باقي الدوال بتاعتك سيبها زي ما هي، أنا كتبت الأساسيات اللي بتعمل المشكلة