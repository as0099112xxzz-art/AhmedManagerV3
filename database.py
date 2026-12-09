import sqlite3

DB_NAME = "bot.db"

ROLE_LEVELS = {
    "member": 0,
    "admin": 1,
    "manager": 2,
    "owner": 3,
    "founder": 4
}


def get_db():
    return sqlite3.connect(DB_NAME)


def init_db():

    conn = get_db()
    cur = conn.cursor()

    # ==================
    # ROLES
    # ==================

    cur.execute("""
    CREATE TABLE IF NOT EXISTS roles(
        chat_id INTEGER,
        user_id INTEGER,
        role TEXT,
        PRIMARY KEY(chat_id,user_id)
    )
    """)

    # ==================
    # WARNS
    # ==================

    cur.execute("""
    CREATE TABLE IF NOT EXISTS warns(
        chat_id INTEGER,
        user_id INTEGER,
        warns INTEGER DEFAULT 0,
        PRIMARY KEY(chat_id,user_id)
    )
    """)

    # ==================
    # AUTO REPLIES
    # ==================

    cur.execute("""
    CREATE TABLE IF NOT EXISTS replies(
        chat_id INTEGER,
        trigger TEXT,
        response_type TEXT,
        response_data TEXT,
        PRIMARY KEY(chat_id,trigger)
    )
    """)

    # ==================
    # SETTINGS
    # ==================

    cur.execute("""
    CREATE TABLE IF NOT EXISTS settings(
        chat_id INTEGER,
        setting_key TEXT,
        setting_value TEXT,
        PRIMARY KEY(chat_id,setting_key)
    )
    """)

    # ==================
    # BANNED USERS
    # ==================

    cur.execute("""
    CREATE TABLE IF NOT EXISTS banned_users(
        chat_id INTEGER,
        user_id INTEGER,
        username TEXT,
        full_name TEXT,
        PRIMARY KEY(chat_id,user_id)
    )
    """)

    conn.commit()
    conn.close()


# ==========================
# ROLES
# ==========================

def set_role(chat_id,
             user_id,
             role):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    INSERT OR REPLACE INTO roles
    (
    chat_id,
    user_id,
    role
    )
    VALUES(?,?,?)
    """,
    (
    chat_id,
    user_id,
    role
    ))

    conn.commit()
    conn.close()


def get_role(chat_id,
             user_id):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    SELECT role
    FROM roles
    WHERE chat_id=?
    AND user_id=?
    """,
    (
    chat_id,
    user_id
    ))

    result = cur.fetchone()

    conn.close()

    if result:
        return result[0]

    return "member"


def can_manage(actor_role,
               target_role):

    return (
        ROLE_LEVELS[actor_role]
        >
        ROLE_LEVELS[target_role]
    )


# ==========================
# WARNS
# ==========================

def add_warn(chat_id,
             user_id):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    INSERT OR IGNORE INTO warns
    (
    chat_id,
    user_id,
    warns
    )
    VALUES(?,?,0)
    """,
    (
    chat_id,
    user_id
    ))

    cur.execute("""
    UPDATE warns
    SET warns=warns+1
    WHERE chat_id=?
    AND user_id=?
    """,
    (
    chat_id,
    user_id
    ))

    conn.commit()

    cur.execute("""
    SELECT warns
    FROM warns
    WHERE chat_id=?
    AND user_id=?
    """,
    (
    chat_id,
    user_id
    ))

    result = cur.fetchone()

    conn.close()

    return result[0]


def get_warns(chat_id,
              user_id):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    SELECT warns
    FROM warns
    WHERE chat_id=?
    AND user_id=?
    """,
    (
    chat_id,
    user_id
    ))

    result = cur.fetchone()

    conn.close()

    if result:
        return result[0]

    return 0


def reset_warns(chat_id,
                user_id):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    DELETE FROM warns
    WHERE chat_id=?
    AND user_id=?
    """,
    (
    chat_id,
    user_id
    ))

    conn.commit()
    conn.close()


# ==========================
# SETTINGS
# ==========================

def set_setting(chat_id,
                key,
                value):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    INSERT OR REPLACE INTO settings
    (
    chat_id,
    setting_key,
    setting_value
    )
    VALUES(?,?,?)
    """,
    (
    chat_id,
    key,
    value
    ))

    conn.commit()
    conn.close()


def get_setting(chat_id,
                key):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    SELECT setting_value
    FROM settings
    WHERE chat_id=?
    AND setting_key=?
    """,
    (
    chat_id,
    key
    ))

    result = cur.fetchone()

    conn.close()

    if result:
        return result[0]

    return None


# ==========================
# REPLIES
# ==========================

def add_reply(chat_id,
              trigger,
              response_type,
              response_data):

    conn = get_db()

    cur = conn.cursor()

    cur.execute("""
    INSERT OR REPLACE INTO replies
    (
    chat_id,
    trigger,
    response_type,
    response_data
    )
    VALUES(?,?,?,?)
    """,
    (
    chat_id,
    trigger.lower(),
    response_type,
    response_data
    ))

    conn.commit()
    conn.close()


def get_reply(chat_id,
              trigger):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    SELECT response_type,
           response_data
    FROM replies
    WHERE chat_id=?
    AND trigger=?
    """,
    (
    chat_id,
    trigger.lower()
    ))

    result = cur.fetchone()

    conn.close()

    return result


def delete_reply(chat_id,
                 trigger):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    DELETE FROM replies
    WHERE chat_id=?
    AND trigger=?
    """,
    (
    chat_id,
    trigger.lower()
    ))

    conn.commit()
    conn.close()


# ==========================
# BANNED USERS
# ==========================

def add_banned_user(
        chat_id,
        user_id,
        username,
        full_name):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    INSERT OR REPLACE INTO banned_users
    VALUES(?,?,?,?)
    """,
    (
    chat_id,
    user_id,
    username,
    full_name
    ))

    conn.commit()
    conn.close()


def get_banned_user(
        chat_id,
        username):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    SELECT user_id
    FROM banned_users
    WHERE chat_id=?
    AND username=?
    """,
    (
    chat_id,
    username
    ))

    result = cur.fetchone()

    conn.close()

    return result


def remove_banned_user(
        chat_id,
        username):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    DELETE FROM banned_users
    WHERE chat_id=?
    AND username=?
    """,
    (
    chat_id,
    username
    ))

    conn.commit()
    conn.close()
    def founder_exists(chat_id):

        conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    SELECT user_id
    FROM roles
    WHERE chat_id=?
    AND role='founder'
    """, (chat_id,))

    result = cur.fetchone()

    conn.close()

    return result


def get_founder(chat_id):

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    SELECT user_id
    FROM roles
    WHERE chat_id=?
    AND role='founder'
    """, (chat_id,))

    result = cur.fetchone()

    conn.close()

    if result:
        return result[0]

    return None
# ==========================
# FOUNDER
# ==========================

def founder_exists(chat_id):

    conn = get_db()

    cur = conn.cursor()

    cur.execute("""
    SELECT user_id
    FROM roles
    WHERE chat_id=?
    AND role='founder'
    """, (chat_id,))

    result = cur.fetchone()

    conn.close()

    return result


def get_founder(chat_id):

    conn = get_db()

    cur = conn.cursor()

    cur.execute("""
    SELECT user_id
    FROM roles
    WHERE chat_id=?
    AND role='founder'
    """, (chat_id,))

    result = cur.fetchone()

    conn.close()

    if result:
        return result[0]

    return None