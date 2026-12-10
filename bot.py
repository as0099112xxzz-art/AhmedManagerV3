import os
import re
import time
import logging
from datetime import datetime, timedelta
from telegram import Update, ChatPermissions
from telegram.ext import (
    Application, CommandHandler, MessageHandler, ContextTypes, filters
)
from telegram.error import TelegramError

# استدعاء التوكن من config
from config import BOT_TOKEN

# استدعاء كل دوال قاعدة البيانات (المربوطة بـ MongoDB)
from database import (
    init_db, set_role, get_role, can_manage, founder_exists,
    add_warn, get_warns, reset_warns, add_reply, get_reply, delete_reply,
    add_banned_user, get_banned_user, remove_banned_user, set_setting, get_setting
)

# ==========================
# إعدادات اللوج
# ==========================
logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger("AhmedManagerV3")

# ==========================
# المتغيرات العامة
# ==========================
user_messages = {}
SPAM_LIMIT = 5
SPAM_SECONDS = 10
MUTE_MINUTES = 5
_founder_synced = set()
MEMBER_ROLES = {"founder", "owner", "manager", "admin"}

# إنشاء البوت
app = Application.builder().token(BOT_TOKEN).build()

def is_group(update: Update) -> bool:
    return update.effective_chat.type in ["group", "supergroup"]

def mute_until() -> datetime:
    return datetime.now() + timedelta(minutes=MUTE_MINUTES)

# ==========================
# نظام تسجيل المالك (Founder)
# ==========================
async def get_group_creator(chat_id, bot):
    try:
        admins = await bot.get_chat_administrators(chat_id)
        for admin in admins:
            if admin.status == "creator":
                return admin.user
    except Exception as e:
        logger.error(f"Error getting admins: {e}")
    return None

async def sync_founder(chat_id, bot, force=False):
    if chat_id in _founder_synced and not force:
        return
    creator = await get_group_creator(chat_id, bot)
    if creator is None:
        return
    if not founder_exists(chat_id) or force:
        set_role(chat_id, creator.id, "founder")
        logger.info(f"✅ Founder set for chat {chat_id}: {creator.id}")
        _founder_synced.add(chat_id)

async def check_founder(update, context):
    if is_group(update):
        await sync_founder(update.effective_chat.id, context.bot)

async def fix_founder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_group(update): return
    chat_id = update.effective_chat.id
    await sync_founder(chat_id, context.bot, force=True)
    creator = await get_group_creator(chat_id, context.bot)
    if creator:
        await update.message.reply_text(f"✅ تم تثبيت المالك: {creator.first_name}")
    else:
        await update.message.reply_text("❌ مقدرتش ألاقي منشئ المجموعة. تأكد إن البوت أدمن.")

async def _require_reply(update):
    if not update.message.reply_to_message:
        await update.message.reply_text("❌ قم بالرد على المستخدم")
        return None
    return update.message.reply_to_message.from_user

# ==========================
# أوامر البداية والمساعدة
# ==========================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if is_group(update):
        await sync_founder(update.effective_chat.id, context.bot, force=True)
    await update.message.reply_text("✅ البوت شغال وجاهز للعمل!")

async def myrole(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_group(update):
        return await update.message.reply_text("❌ الأمر ده للمجموعات فقط")
    role = get_role(update.effective_chat.id, update.effective_user.id)
    await update.message.reply_text(f"👤 رتبتك : {role}")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 أوامر البوت:\n"
        "/start - تشغيل البوت\n"
        "/fixfounder - لإصلاح رتبة المالك\n"
        "/myrole - لمعرفة رتبتك\n\n"
        "⚔️ الإدارة:\n"
        "/warn - تحذير عضو (بالرد)\n"
        "/mute - كتم عضو (بالرد)\n"
        "/ban - حظر عضو (بالرد)\n"
        "/kick - طرد عضو (بالرد)\n"
        "/unban @username - فك الحظر\n\n"
        "🤖 الردود:\n"
        "/addreply كلمة | رد - رد نصي\n"
        "/addphoto كلمة - بالرد على صورة\n"
        "/addvideo كلمة - بالرد على فيديو\n"
        "/addgif كلمة - بالرد على GIF\n\n"
        "🛡️ الحماية والترحيب:\n"
        "/antilinkon - تفعيل حماية الروابط\n"
        "/welcomeon - تفعيل الترحيب"
    )

# ==========================
# إدارة الرتب
# ==========================
async def setowner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await check_founder(update, context)
    chat_id = update.effective_chat.id
    if get_role(chat_id, update.effective_user.id) != "founder":
        return await update.message.reply_text("❌ Founder فقط")
    target = await _require_reply(update)
    if not target: return
    set_role(chat_id, target.id, "owner")
    await update.message.reply_text(f"⭐ تم تعيين {target.first_name} Owner")

async def setmanager(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await check_founder(update, context)
    chat_id = update.effective_chat.id
    if get_role(chat_id, update.effective_user.id) not in ["founder", "owner"]:
        return await update.message.reply_text("❌ ليس لديك صلاحية")
    target = await _require_reply(update)
    if not target: return
    set_role(chat_id, target.id, "manager")
    await update.message.reply_text(f"🛡 تم تعيين {target.first_name} Manager")

async def setadmin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await check_founder(update, context)
    chat_id = update.effective_chat.id
    if get_role(chat_id, update.effective_user.id) not in ["founder", "owner", "manager"]:
        return await update.message.reply_text("❌ ليس لديك صلاحية")
    target = await _require_reply(update)
    if not target: return
    set_role(chat_id, target.id, "admin")
    await update.message.reply_text(f"⚔ تم تعيين {target.first_name} Admin")

# ==========================
# العقوبات (Kick, Ban, Mute, Warn)
# ==========================
async def kick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)
    if actor_role not in ["founder", "owner", "manager"]:
        return await update.message.reply_text("❌ ليس لديك صلاحية")
    target = await _require_reply(update)
    if not target: return
    if not can_manage(actor_role, get_role(chat_id, target.id)):
        return await update.message.reply_text("❌ لا يمكنك طرد هذه الرتبة")
    try:
        await context.bot.ban_chat_member(chat_id, target.id)
        await context.bot.unban_chat_member(chat_id, target.id)
        await update.message.reply_text(f"👢 تم طرد {target.first_name}")
    except TelegramError as e:
        await update.message.reply_text(str(e))

async def ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)
    if actor_role not in ["founder", "owner", "manager"]:
        return await update.message.reply_text("❌ ليس لديك صلاحية")
    target = await _require_reply(update)
    if not target: return
    if not can_manage(actor_role, get_role(chat_id, target.id)):
        return await update.message.reply_text("❌ لا يمكنك حظر هذه الرتبة")
    try:
        await context.bot.ban_chat_member(chat_id, target.id)
        add_banned_user(chat_id, target.id, target.username, target.full_name)
        await update.message.reply_text(f"🔨 تم حظر {target.first_name}")
    except TelegramError as e:
        await update.message.reply_text(str(e))

async def unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if not context.args:
        return await update.message.reply_text("الاستخدام:\n/unban @username")
    username = context.args[0].replace("@", "")
    user = get_banned_user(chat_id, username)
    if not user:
        return await update.message.reply_text("❌ المستخدم غير موجود")
    try:
        await context.bot.unban_chat_member(chat_id, user[0])
        remove_banned_user(chat_id, username)
        await update.message.reply_text(f"✅ تم فك حظر @{username}")
    except TelegramError as e:
        await update.message.reply_text(str(e))

async def mute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)
    if actor_role not in MEMBER_ROLES:
        return await update.message.reply_text("❌ ليس لديك صلاحية")
    target = await _require_reply(update)
    if not target: return
    if not can_manage(actor_role, get_role(chat_id, target.id)):
        return await update.message.reply_text("❌ لا يمكنك تقييد هذه الرتبة")
    try:
        await context.bot.restrict_chat_member(
            chat_id, target.id,
            permissions=ChatPermissions(can_send_messages=False),
            until_date=mute_until()
        )
        await update.message.reply_text(f"🔇 تم تقييد {target.first_name} لمدة {MUTE_MINUTES} دقائق")
    except TelegramError as e:
        await update.message.reply_text(str(e))

async def unmute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)
    if actor_role not in MEMBER_ROLES:
        return await update.message.reply_text("❌ ليس لديك صلاحية")
    target = await _require_reply(update)
    if not target: return
    try:
        await context.bot.restrict_chat_member(
            chat_id, target.id,
            permissions=ChatPermissions(can_send_messages=True, can_send_other_messages=True, can_add_web_page_previews=True, can_send_polls=True)
        )
        await update.message.reply_text(f"🔊 تم فك التقييد عن {target.first_name}")
    except TelegramError as e:
        await update.message.reply_text(str(e))

async def warn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)
    if actor_role not in MEMBER_ROLES:
        return await update.message.reply_text("❌ ليس لديك صلاحية")
    target = await _require_reply(update)
    if not target: return
    if not can_manage(actor_role, get_role(chat_id, target.id)):
        return await update.message.reply_text("❌ لا يمكنك تحذير هذه الرتبة")
    
    warns = add_warn(chat_id, target.id)
    await update.message.reply_text(f"⚠️ تحذير لـ {target.first_name}\nالتحذيرات: {warns}/3")
    
    if warns >= 3:
        try:
            await context.bot.restrict_chat_member(
                chat_id, target.id,
                permissions=ChatPermissions(can_send_messages=False),
                until_date=mute_until()
            )
            reset_warns(chat_id, target.id)
            await update.message.reply_text(f"🔇 تم كتم {target.first_name} لمدة {MUTE_MINUTES} دقائق.")
        except TelegramError:
            pass

async def warns(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target = await _require_reply(update)
    if not target: return
    count = get_warns(update.effective_chat.id, target.id)
    await update.message.reply_text(f"⚠️ التحذيرات : {count}")

async def removewarn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    actor_role = get_role(update.effective_chat.id, update.effective_user.id)
    if actor_role not in MEMBER_ROLES:
        return await update.message.reply_text("❌ ليس لديك صلاحية")
    target = await _require_reply(update)
    if not target: return
    reset_warns(update.effective_chat.id, target.id)
    await update.message.reply_text("✅ تم حذف التحذيرات")

# ==========================
# إعدادات (الترحيب - مضاد الروابط)
# ==========================
async def welcome_on(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if get_role(update.effective_chat.id, update.effective_user.id) not in ["founder", "owner", "manager"]: return
    set_setting(update.effective_chat.id, "welcome", "on")
    await update.message.reply_text("✅ تم تفعيل الترحيب")

async def welcome_off(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if get_role(update.effective_chat.id, update.effective_user.id) not in ["founder", "owner", "manager"]: return
    set_setting(update.effective_chat.id, "welcome", "off")
    await update.message.reply_text("✅ تم تعطيل الترحيب")

async def welcome_members(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or get_setting(update.effective_chat.id, "welcome") != "on": return
    for member in update.message.new_chat_members or []:
        await update.message.reply_text(f"👋 أهلاً {member.first_name}\nمرحباً بك في المجموعة ❤️")

async def antilink_on(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if get_role(update.effective_chat.id, update.effective_user.id) not in ["founder", "owner", "manager"]: return
    set_setting(update.effective_chat.id, "antilink", "on")
    await update.message.reply_text("✅ تم تفعيل حماية الروابط")

async def antilink_off(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if get_role(update.effective_chat.id, update.effective_user.id) not in ["founder", "owner", "manager"]: return
    set_setting(update.effective_chat.id, "antilink", "off")
    await update.message.reply_text("✅ تم تعطيل حماية الروابط")

# ==========================
# الردود التلقائية (نصوص - صور - فيديو - GIF)
# ==========================
async def addreply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if get_role(update.effective_chat.id, update.effective_user.id) not in MEMBER_ROLES: return
    try:
        data = update.message.text.replace("/addreply ", "")
        trigger, response = data.split("|", 1)
        add_reply(update.effective_chat.id, trigger.strip(), "text", response.strip())
        await update.message.reply_text("✅ تم إضافة الرد")
    except ValueError:
        await update.message.reply_text("❌ الصيغة:\n/addreply كلمة | الرد")

async def _add_media_reply(update, context, media_attr, media_type, command):
    if get_role(update.effective_chat.id, update.effective_user.id) not in MEMBER_ROLES: 
        return
    if not update.message.reply_to_message:
        return await update.message.reply_text("❌ قم بالرد على الميديا المطلوبة")
    
    media = getattr(update.message.reply_to_message, media_attr, None)
    if not media:
        return await update.message.reply_text(f"❌ الرسالة اللي رديت عليها مش {media_type}")
    
    trigger = update.message.text.replace(command, "").strip()
    if not trigger:
        return await update.message.reply_text("❌ اكتب الكلمة بعد الأمر")
    
    if media_type == "photo":
        file_id = media[-1].file_id
    else:
        file_id = media.file_id
        
    add_reply(update.effective_chat.id, trigger, media_type, file_id)
    await update.message.reply_text(f"✅ تم حفظ الـ {media_type} بنجاح")

async def addphoto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _add_media_reply(update, context, "photo", "photo", "/addphoto")

async def addvideo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _add_media_reply(update, context, "video", "video", "/addvideo")

async def addgif(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _add_media_reply(update, context, "animation", "gif", "/addgif")

async def delreply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if get_role(update.effective_chat.id, update.effective_user.id) not in MEMBER_ROLES: return
    trigger = update.message.text.replace("/delreply", "").strip()
    delete_reply(update.effective_chat.id, trigger)
    await update.message.reply_text("✅ تم حذف الرد")

# ==========================
# محرك الرد التلقائي والحماية
# ==========================
LINK_PATTERN = r"(https?://|www\.|t\.me/)"

async def auto_reply_and_protect(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text: return
    
    # 1. فحص الروابط
    if get_setting(update.effective_chat.id, "antilink") == "on":
        user_role = get_role(update.effective_chat.id, update.effective_user.id)
        if user_role not in MEMBER_ROLES and re.search(LINK_PATTERN, update.message.text, re.IGNORECASE):
            try:
                await update.message.delete()
                warns_count = add_warn(update.effective_chat.id, update.effective_user.id)
                await context.bot.send_message(update.effective_chat.id, f"⚠️ تم حذف رابط\nتحذيرات: {warns_count}/3")
                return 
            except TelegramError:
                pass

    # 2. الردود التلقائية
    result = get_reply(update.effective_chat.id, update.message.text)
    if result:
        response_type, response_data = result[0], result[1]
        try:
            if response_type == "text": await update.message.reply_text(response_data)
            elif response_type == "photo": await update.message.reply_photo(response_data)
            elif response_type == "video": await update.message.reply_video(response_data)
            elif response_type == "gif": await update.message.reply_animation(response_data)
        except TelegramError: pass

# ==========================
# تسجيل الأوامر والـ Handlers
# ==========================
app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome_members))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, auto_reply_and_protect))

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("help", help_command))
app.add_handler(CommandHandler("myrole", myrole))
app.add_handler(CommandHandler("fixfounder", fix_founder))
app.add_handler(CommandHandler("setowner", setowner))
app.add_handler(CommandHandler("setmanager", setmanager))
app.add_handler(CommandHandler("setadmin", setadmin))
app.add_handler(CommandHandler("kick", kick))
app.add_handler(CommandHandler("ban", ban))
app.add_handler(CommandHandler("unban", unban))
app.add_handler(CommandHandler("mute", mute))
app.add_handler(CommandHandler("unmute", unmute))
app.add_handler(CommandHandler("warn", warn))
app.add_handler(CommandHandler("warns", warns))
app.add_handler(CommandHandler("removewarn", removewarn))
app.add_handler(CommandHandler("welcomeon", welcome_on))
app.add_handler(CommandHandler("welcomeoff", welcome_off))
app.add_handler(CommandHandler("antilinkon", antilink_on))
app.add_handler(CommandHandler("antilinkoff", antilink_off))

app.add_handler(CommandHandler("addreply", addreply))
app.add_handler(CommandHandler("addphoto", addphoto))
app.add_handler(CommandHandler("addvideo", addvideo))
app.add_handler(CommandHandler("addgif", addgif))
app.add_handler(CommandHandler("delreply", delreply))

# ==========================
# التشغيل (Webhook لريندر / Polling للوكال)
# ==========================
if __name__ == "__main__":
    init_db()
    PORT = int(os.environ.get("PORT", 10000))
    RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL")

    if RENDER_URL:
        logger.info(f"Starting Webhook on {RENDER_URL}")
        app.run_webhook(
            listen="0.0.0.0",
            port=PORT,
            url_path="webhook",
            webhook_url=f"{RENDER_URL}/webhook",
            drop_pending_updates=True
        )
    else:
        logger.info("Starting Polling locally")
        app.run_polling(drop_pending_updates=True)