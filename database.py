import sqlite3

DB_NAME = "bot_database.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    # جدول الرتب
    cursor.execute('''CREATE TABLE IF NOT EXISTS roles (chat_id INTEGER, user_id INTEGER, role TEXT, PRIMARY KEY (chat_id, user_id))''')
    # جدول التحذيرات
    cursor.execute('''CREATE TABLE IF NOT EXISTS warns (chat_id INTEGER, user_id INTEGER, count INTEGER DEFAULT 0, PRIMARY KEY (chat_id, user_id))''')
    # جدول الإعدادات
    cursor.execute('''CREATE TABLE IF NOT EXISTS settings (chat_id INTEGER, key TEXT, value TEXT, PRIMARY KEY (chat_id, key))''')
    # جدول الردود
    cursor.execute('''CREATE TABLE IF NOT EXISTS replies (chat_id INTEGER, trigger TEXT, type TEXT, response TEXT, PRIMARY KEY (chat_id, trigger))''')
    # جدول المحظورين
    cursor.execute('''CREATE TABLE IF NOT EXISTS banned (chat_id INTEGER, user_id INTEGER, username TEXT, full_name TEXT, PRIMARY KEY (chat_id, user_id))''')
    conn.commit()
    conn.close()

# --- دوال الرتب ---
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

# --- دوال التحذيرات ---
def add_warn(chat_id, user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO warns (chat_id, user_id, count) VALUES (?, ?, 1) ON CONFLICT(chat_id, user_id) DO UPDATE SET count = count + 1", (chat_id, user_id))
    cursor.execute("SELECT count FROM warns WHERE chat_id = ? AND user_id = ?", (chat_id, user_id))
    count = cursor.fetchone()[0]
    conn.commit()
    conn.close()
    return count

def get_warns(chat_id, user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT count FROM warns WHERE chat_id = ? AND user_id = ?", (chat_id, user_id))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else 0

def reset_warns(chat_id, user_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM warns WHERE chat_id = ? AND user_id = ?", (chat_id, user_id))
    conn.commit()
    conn.close()

# --- دوال الردود ---
def add_reply(chat_id, trigger, reply_type, response):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO replies (chat_id, trigger, type, response) VALUES (?, ?, ?, ?)", (chat_id, trigger, reply_type, response))
    conn.commit()
    conn.close()

def get_reply(chat_id, trigger):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT type, response FROM replies WHERE chat_id = ? AND trigger = ?", (chat_id, trigger))
    result = cursor.fetchone()
    conn.close()
    return result

def delete_reply(chat_id, trigger):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM replies WHERE chat_id = ? AND trigger = ?", (chat_id, trigger))
    conn.commit()
    conn.close()

# --- دوال المحظورين ---
def add_banned_user(chat_id, user_id, username, full_name):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO banned (chat_id, user_id, username, full_name) VALUES (?, ?, ?, ?)", (chat_id, user_id, username, full_name))
    conn.commit()
    conn.close()

def get_banned_user(chat_id, username):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM banned WHERE chat_id = ? AND username = ?", (chat_id, username))
    result = cursor.fetchone()
    conn.close()
    return result

def remove_banned_user(chat_id, username):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM banned WHERE chat_id = ? AND username = ?", (chat_id, username))
    conn.commit()
    conn.close()

# --- دوال الإعدادات ---
def set_setting(chat_id, key, value):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO settings (chat_id, key, value) VALUES (?, ?, ?)", (chat_id, key, value))
    conn.commit()
    conn.close()

def get_setting(chat_id, key):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE chat_id = ? AND key = ?", (chat_id, key))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None