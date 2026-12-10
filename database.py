import os
from pymongo import MongoClient

# بيقرأ لينك الداتابيز من إعدادات ريندر
MONGO_URI = os.environ.get("MONGO_URI")

if not MONGO_URI:
    raise ValueError("❌ خطأ: متغير MONGO_URI غير موجود في إعدادات ريندر!")

client = MongoClient(MONGO_URI)
db = client["ahmed_manager_bot"]

# المجموعات (Collections)
roles_col = db["roles"]
warns_col = db["warns"]
settings_col = db["settings"]
replies_col = db["replies"]
banned_col = db["banned"]

def init_db():
    # مونجو بيعمل الجداول لوحده، فمش محتاجين نعمل حاجة هنا
    pass

# --- دوال الرتب ---
def set_role(chat_id, user_id, role):
    roles_col.update_one(
        {"chat_id": chat_id, "user_id": user_id},
        {"$set": {"role": role}},
        upsert=True
    )

def get_role(chat_id, user_id):
    result = roles_col.find_one({"chat_id": chat_id, "user_id": user_id})
    return result["role"] if result else "member"

def founder_exists(chat_id):
    result = roles_col.find_one({"chat_id": chat_id, "role": "founder"})
    return result is not None

def can_manage(actor_role, target_role):
    hierarchy = {"founder": 4, "owner": 3, "manager": 2, "admin": 1, "member": 0}
    return hierarchy.get(actor_role, 0) > hierarchy.get(target_role, 0)

# --- دوال التحذيرات ---
def add_warn(chat_id, user_id):
    warns_col.update_one(
        {"chat_id": chat_id, "user_id": user_id},
        {"$inc": {"count": 1}},
        upsert=True
    )
    result = warns_col.find_one({"chat_id": chat_id, "user_id": user_id})
    return result["count"]

def get_warns(chat_id, user_id):
    result = warns_col.find_one({"chat_id": chat_id, "user_id": user_id})
    return result["count"] if result else 0

def reset_warns(chat_id, user_id):
    warns_col.delete_one({"chat_id": chat_id, "user_id": user_id})

# --- دوال الردود ---
def add_reply(chat_id, trigger, reply_type, response):
    replies_col.update_one(
        {"chat_id": chat_id, "trigger": trigger},
        {"$set": {"type": reply_type, "response": response}},
        upsert=True
    )

def get_reply(chat_id, trigger):
    result = replies_col.find_one({"chat_id": chat_id, "trigger": trigger})
    if result:
        return (result["type"], result["response"])
    return None

def delete_reply(chat_id, trigger):
    replies_col.delete_one({"chat_id": chat_id, "trigger": trigger})

# --- دوال المحظورين ---
def add_banned_user(chat_id, user_id, username, full_name):
    banned_col.update_one(
        {"chat_id": chat_id, "user_id": user_id},
        {"$set": {"username": username, "full_name": full_name}},
        upsert=True
    )

def get_banned_user(chat_id, username):
    result = banned_col.find_one({"chat_id": chat_id, "username": username})
    if result:
        return (result["user_id"],)
    return None

def remove_banned_user(chat_id, username):
    banned_col.delete_one({"chat_id": chat_id, "username": username})

# --- دوال الإعدادات ---
def set_setting(chat_id, key, value):
    settings_col.update_one(
        {"chat_id": chat_id, "key": key},
        {"$set": {"value": value}},
        upsert=True
    )

def get_setting(chat_id, key):
    result = settings_col.find_one({"chat_id": chat_id, "key": key})
    return result["value"] if result else None
