import os

# ريندر بيقرأ التوكن من إعدادات الـ Environment Variables تلقائياً
BOT_TOKEN = os.environ.get("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("❌ خطأ: متغير BOT_TOKEN غير موجود! تأكد من إضافته في خانة Environment Variables في ريندر.")