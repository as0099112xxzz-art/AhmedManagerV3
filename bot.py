import os
import re
import time
import logging
import threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer

from telegram import Update, ChatPermissions
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from telegram.error import TelegramError

from config import BOT_TOKEN

from database import (
    init_db,
    set_role,
    get_role,
    can_manage,
    founder_exists,
    get_founder,
    add_warn,
    get_warns,
    reset_warns,
    add_reply,
    get_reply,
    delete_reply,
    add_banned_user,
    get_banned_user,
    remove_banned_user,
    set_setting,
    get_setting,
)

# ==========================
# LOGGING
# ==========================
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger("AhmedManagerV3")

# ==========================
# HEALTH SERVER (اختياري لكن مفيد)
# ==========================
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"Bot is alive")

    def log_message(self, format, *args):
        pass


def start_health_server(port: int):
    """
    نشغل health server على منفذ منفصل (PORT+1) عشان ميتعارضش
    مع webhook server اللي شغال على PORT.
    """
    try:
        server = HTTPServer(("0.0.0.0", port), HealthHandler)
        thread = threading.Thread(target=server.serve_forever)
        thread.daemon = True
        thread.start()
        logger.info(f"Health server running on port {port}")
    except OSError as e:
        logger.warning(f"Health server could not start on port {port}: {e}")


# ==========================
# GLOBALS
# ==========================
user_messages: dict[tuple[int, int], list[float]] = {}
SPAM_LIMIT = 5
SPAM_SECONDS = 10
MUTE_MINUTES = 5

_founder_synced: set[int] = set()

# ==========================
# APPLICATION
# ==========================
app = Application.builder().token(BOT_TOKEN).build()


# ==========================
# HELPERS
# ==========================
async def get_group_creator(chat_id, bot):
    admins = await bot.get_chat_administrators(chat_id)
    for admin in admins:
        if admin.status == "creator":
            return admin.user
    return None


async def sync_founder(chat_id, bot):
    if chat_id in _founder_synced:
        return
    try:
        creator = await get_group_creator(chat_id, bot)
    except TelegramError as e:
        logger.warning(f"sync_founder failed for {chat_id}: {e}")
        return
    if creator is None:
        return
    if not founder_exists(chat_id):
        set_role(chat_id, creator.id, "founder")
        logger.info(f"Founder set for chat {chat_id}: {creator.id}")
    _founder_synced.add(chat_id)


async def check_founder(update, context):
    if update.effective_chat.type not in ["group", "supergroup"]:
        return
    await sync_founder(update.effective_chat.id, context.bot)


def is_group(update: Update) -> bool:
    return update.effective_chat.type in ["group", "supergroup"]


def mute_until() -> datetime:
    return datetime.now() + timedelta(minutes=MUTE_MINUTES)


MEMBER_ROLES = {"founder", "owner", "manager", "admin"}


# ==========================
# BASIC COMMANDS
# ==========================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if is_group(update):
        await check_founder(update, context)
    await update.message.reply_text("✅ Ahmed Manager V3 Online")


async def myrole(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_group(update):
        await update.message.reply_text("❌ الأمر ده للمجموعات فقط")
        return
    role = get_role(update.effective_chat.id, update.effective_user.id)
    await update.message.reply_text(f"👤 رتبتك : {role}")


async def roles(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        """
👑 founder
⭐ owner
🛡 manager
⚔ admin
👤 member
"""
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        """
🤖 أهلاً بك في Ahmed Manager V3

👤 أوامر عامة
/start
/help
/myrole
/roles

👑 الرتب
/setowner
/setmanager
/setadmin
/delowner
/delmanager
/deladmin

⚔️ الإدارة
/warn
/warns
/removewarn
/mute
/unmute
/ban
/unban
/kick

🤖 الردود
/addreply
/addphoto
/addvideo
/addgif
/delreply

🛡 الحماية
/antilinkon
/antilinkoff

👋 الترحيب
/welcomeon
/welcomeoff
"""
    )


# ==========================
# ROLE MANAGEMENT
# ==========================
async def _require_reply(update):
    if not update.message.reply_to_message:
        await update.message.reply_text("❌ قم بالرد على المستخدم")
        return None
    return update.message.reply_to_message.from_user


async def setowner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await check_founder(update, context)
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)

    if actor_role != "founder":
        await update.message.reply_text("❌ Founder فقط يستطيع إضافة Owner")
        return
    target = await _require_reply(update)
    if not target:
        return

    set_role(chat_id, target.id, "owner")
    await update.message.reply_text(f"⭐ تم تعيين {target.first_name} Owner")


async def setmanager(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await check_founder(update, context)
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)

    if actor_role not in ["founder", "owner"]:
        await update.message.reply_text("❌ ليس لديك صلاحية")
        return
    target = await _require_reply(update)
    if not target:
        return

    set_role(chat_id, target.id, "manager")
    await update.message.reply_text(f"🛡 تم تعيين {target.first_name} Manager")


async def setadmin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await check_founder(update, context)
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)

    if actor_role not in ["founder", "owner", "manager"]:
        await update.message.reply_text("❌ ليس لديك صلاحية")
        return
    target = await _require_reply(update)
    if not target:
        return

    set_role(chat_id, target.id, "admin")
    await update.message.reply_text(f"⚔ تم تعيين {target.first_name} Admin")


async def delowner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)
    if actor_role != "founder":
        await update.message.reply_text("❌ Founder فقط")
        return
    target = await _require_reply(update)
    if not target:
        return
    set_role(chat_id, target.id, "member")
    await update.message.reply_text("✅ تم حذف رتبة Owner")


async def delmanager(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)
    if actor_role not in ["founder", "owner"]:
        await update.message.reply_text("❌ ليس لديك صلاحية")
        return
    target = await _require_reply(update)
    if not target:
        return
    set_role(chat_id, target.id, "member")
    await update.message.reply_text("✅ تم حذف رتبة Manager")


async def deladmin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)
    if actor_role not in ["founder", "owner", "manager"]:
        await update.message.reply_text("❌ ليس لديك صلاحية")
        return
    target = await _require_reply(update)
    if not target:
        return
    set_role(chat_id, target.id, "member")
    await update.message.reply_text("✅ تم حذف رتبة Admin")


# ==========================
# KICK
# ==========================
async def kick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)

    if actor_role not in ["founder", "owner", "manager"]:
        await update.message.reply_text("❌ ليس لديك صلاحية")
        return
    target = await _require_reply(update)
    if not target:
        return

    target_role = get_role(chat_id, target.id)
    if not can_manage(actor_role, target_role):
        await update.message.reply_text("❌ لا يمكنك طرد هذه الرتبة")
        return

    try:
        await context.bot.ban_chat_member(chat_id, target.id)
        await context.bot.unban_chat_member(chat_id, target.id)
        await update.message.reply_text(f"👢 تم طرد {target.first_name}")
    except TelegramError as e:
        await update.message.reply_text(str(e))


# ==========================
# BAN / UNBAN
# ==========================
async def ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)

    if actor_role not in ["founder", "owner", "manager"]:
        await update.message.reply_text("❌ ليس لديك صلاحية")
        return
    target = await _require_reply(update)
    if not target:
        return

    target_role = get_role(chat_id, target.id)
    if not can_manage(actor_role, target_role):
        await update.message.reply_text("❌ لا يمكنك حظر هذه الرتبة")
        return

    try:
        await context.bot.ban_chat_member(chat_id, target.id)
        add_banned_user(chat_id, target.id, target.username, target.full_name)
        await update.message.reply_text(f"🔨 تم حظر {target.first_name}")
    except TelegramError as e:
        await update.message.reply_text(str(e))


async def unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if not context.args:
        await update.message.reply_text("الاستخدام:\n/unban @username")
        return

    username = context.args[0].replace("@", "")
    user = get_banned_user(chat_id, username)
    if not user:
        await update.message.reply_text("❌ المستخدم غير موجود")
        return

    user_id = user[0]
    try:
        await context.bot.unban_chat_member(chat_id, user_id)
        remove_banned_user(chat_id, username)
        await update.message.reply_text(f"✅ تم فك حظر @{username}")
    except TelegramError as e:
        await update.message.reply_text(str(e))


# ==========================
# MUTE / UNMUTE
# ==========================
async def mute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)

    if actor_role not in MEMBER_ROLES:
        await update.message.reply_text("❌ ليس لديك صلاحية")
        return
    target = await _require_reply(update)
    if not target:
        return

    target_role = get_role(chat_id, target.id)
    if not can_manage(actor_role, target_role):
        await update.message.reply_text("❌ لا يمكنك تقييد هذه الرتبة")
        return

    try:
        await context.bot.restrict_chat_member(
            chat_id,
            target.id,
            permissions=ChatPermissions(can_send_messages=False),
            until_date=mute_until(),
        )
        await update.message.reply_text(
            f"🔇 تم تقييد {target.first_name} لمدة {MUTE_MINUTES} دقائق"
        )
    except TelegramError as e:
        await update.message.reply_text(str(e))


async def unmute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)

    if actor_role not in MEMBER_ROLES:
        await update.message.reply_text("❌ ليس لديك صلاحية")
        return
    target = await _require_reply(update)
    if not target:
        return

    try:
        await context.bot.restrict_chat_member(
            chat_id,
            target.id,
            permissions=ChatPermissions(
                can_send_messages=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
                can_send_polls=True,
            ),
        )
        await update.message.reply_text(f"🔊 تم فك التقييد عن {target.first_name}")
    except TelegramError as e:
        await update.message.reply_text(str(e))


# ==========================
# WARN SYSTEM
# ==========================
async def warn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    actor_role = get_role(chat_id, update.effective_user.id)

    if actor_role not in MEMBER_ROLES:
        await update.message.reply_text("❌ ليس لديك صلاحية")
        return
    target = await _require_reply(update)
    if not target:
        return

    target_role = get_role(chat_id, target.id)
    if not can_manage(actor_role, target_role):
        await update.message.reply_text("❌ لا يمكنك تحذير هذه الرتبة")
        return

    warns = add_warn(chat_id, target.id)
    await update.message.reply_text(
        f"⚠️ تم إعطاء {target.first_name} تحذير\nعدد التحذيرات: {warns}/3"
    )

    if warns >= 3:
        try:
            await context.bot.restrict_chat_member(
                chat_id,
                target.id,
                permissions=ChatPermissions(can_send_messages=False),
                until_date=mute_until(),
            )
            reset_warns(chat_id, target.id)
            await update.message.reply_text(
                f"🔇 تم كتم {target.first_name} لمدة {MUTE_MINUTES} دقائق بسبب كثرة التحذيرات"
            )
        except TelegramError as e:
            await update.message.reply_text(str(e))


async def warns(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target = await _require_reply(update)
    if not target:
        return
    count = get_warns(update.effective_chat.id, target.id)
    await update.message.reply_text(f"⚠️ التحذيرات : {count}")


async def removewarn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    actor_role = get_role(update.effective_chat.id, update.effective_user.id)
    if actor_role not in MEMBER_ROLES:
        await update.message.reply_text("❌ ليس لديك صلاحية")
        return
    target = await _require_reply(update)
    if not target:
        return
    reset_warns(update.effective_chat.id, target.id)
    await update.message.reply_text("✅ تم حذف جميع التحذيرات")


# ==========================
# ANTI SPAM
# ==========================
async def anti_spam(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.effective_user:
        return

    user = update.effective_user
    chat_id = update.effective_chat.id
    role = get_role(chat_id, user.id)

    if role in MEMBER_ROLES:
        return

    current = time.time()
    key = (chat_id, user.id)
    user_messages.setdefault(key, [])
    user_messages[key].append(current)
    user_messages[key] = [t for t in user_messages[key] if current - t < SPAM_SECONDS]

    if len(user_messages[key]) >= SPAM_LIMIT:
        warns_count = add_warn(chat_id, user.id)
        await update.message.reply_text(f"⚠️ سبام\nتحذيرات : {warns_count}/3")
        user_messages[key] = []

        if warns_count >= 3:
            try:
                await context.bot.restrict_chat_member(
                    chat_id,
                    user.id,
                    permissions=ChatPermissions(can_send_messages=False),
                    until_date=mute_until(),
                )
                reset_warns(chat_id, user.id)
                await update.message.reply_text(
                    f"🔇 تم كتم {user.first_name} لمدة {MUTE_MINUTES} دقائق"
                )
            except TelegramError as e:
                logger.warning(f"anti_spam mute failed: {e}")


# ==========================
# WELCOME
# ==========================
async def welcome_on(update: Update, context: ContextTypes.DEFAULT_TYPE):
    role = get_role(update.effective_chat.id, update.effective_user.id)
    if role not in ["founder", "owner", "manager"]:
        return
    set_setting(update.effective_chat.id, "welcome", "on")
    await update.message.reply_text("✅ تم تفعيل الترحيب")


async def welcome_off(update: Update, context: ContextTypes.DEFAULT_TYPE):
    role = get_role(update.effective_chat.id, update.effective_user.id)
    if role not in ["founder", "owner", "manager"]:
        return
    set_setting(update.effective_chat.id, "welcome", "off")
    await update.message.reply_text("✅ تم تعطيل الترحيب")


async def welcome_members(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message is None:
        return
    if get_setting(update.effective_chat.id, "welcome") != "on":
        return
    for member in update.message.new_chat_members or []:
        await update.message.reply_text(
            f"👋 أهلاً {member.first_name}\nمرحباً بك في المجموعة ❤️"
        )


# ==========================
# ANTI LINK
# ==========================
LINK_PATTERN = r"(https?://|www\.|t\.me/)"


async def antilink_on(update: Update, context: ContextTypes.DEFAULT_TYPE):
    role = get_role(update.effective_chat.id, update.effective_user.id)
    if role not in ["founder", "owner", "manager"]:
        return
    set_setting(update.effective_chat.id, "antilink", "on")
    await update.message.reply_text("✅ تم تفعيل حماية الروابط")


async def antilink_off(update: Update, context: ContextTypes.DEFAULT_TYPE):
    role = get_role(update.effective_chat.id, update.effective_user.id)
    if role not in ["founder", "owner", "manager"]:
        return
    set_setting(update.effective_chat.id, "antilink", "off")
    await update.message.reply_text("✅ تم تعطيل حماية الروابط")


async def check_links(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.effective_user:
        return
    if get_setting(update.effective_chat.id, "antilink") != "on":
        return

    user_role = get_role(update.effective_chat.id, update.effective_user.id)
    if user_role in MEMBER_ROLES:
        return

    text = update.message.text
    if not text:
        return

    if re.search(LINK_PATTERN, text, re.IGNORECASE):
        try:
            await update.message.delete()
            warns = add_warn(update.effective_chat.id, update.effective_user.id)
            await context.bot.send_message(
                update.effective_chat.id,
                f"⚠️ تم حذف رابط\nتحذيرات: {warns}/3",
            )
        except TelegramError as e:
            logger.warning(f"antilink failed: {e}")


# ==========================
# ADD REPLIES
# ==========================
async def addreply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    role = get_role(update.effective_chat.id, update.effective_user.id)
    if role not in MEMBER_ROLES:
        return
    try:
        data = update.message.text.replace("/addreply ", "")
        trigger, response = data.split("|", 1)
        add_reply(update.effective_chat.id, trigger.strip(), "text", response.strip())
        await update.message.reply_text("✅ تم إضافة الرد")
    except ValueError:
        await update.message.reply_text("❌ الصيغة:\n/addreply كلمة | الرد")


async def _add_media_reply(update, media_attr, media_type, command):
    role = get_role(update.effective_chat.id, update.effective_user.id)
    if role not in MEMBER_ROLES:
        return
    if not update.message.reply_to_message:
        await update.message.reply_text("❌ قم بالرد على الميديا المطلوبة")
        return
    media = getattr(update.message.reply_to_message, media_attr, None)
    if not media:
        return
    trigger = update.message.text.replace(command, "").strip()
    if not trigger:
        await update.message.reply_text("❌ اكتب الكلمة بعد الأمر")
        return
    if media_type == "photo":
        file_id = media[-1].file_id
    else:
        file_id = media.file_id
    add_reply(update.effective_chat.id, trigger, media_type, file_id)
    await update.message.reply_text("✅ تم الحفظ")


async def addphoto(update, context):
    await _add_media_reply(update, "photo", "photo", "/addphoto")


async def addvideo(update, context):
    await _add_media_reply(update, "video", "video", "/addvideo")


async def addgif(update, context):
    await _add_media_reply(update, "animation", "gif", "/addgif")


async def delreply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    role = get_role(update.effective_chat.id, update.effective_user.id)
    if role not in MEMBER_ROLES:
        await update.message.reply_text("❌ ليس لديك صلاحية")
        return
    trigger = update.message.text.replace("/delreply", "").strip()
    delete_reply(update.effective_chat.id, trigger)
    await update.message.reply_text("✅ تم حذف الرد")


# ==========================
# AUTO REPLY
# ==========================
async def auto_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return
    text = update.message.text
    if not text:
        return

    result = get_reply(update.effective_chat.id, text)
    if not result:
        return

    response_type, response_data = result[0], result[1]
    try:
        if response_type == "text":
            await update.message.reply_text(response_data)
        elif response_type == "photo":
            await update.message.reply_photo(response_data)
        elif response_type == "video":
            await update.message.reply_video(response_data)
        elif response_type == "gif":
            await update.message.reply_animation(response_data)
    except TelegramError as e:
        logger.warning(f"auto_reply failed: {e}")


# ==========================
# MESSAGE ROUTER
# ==========================
async def message_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return
    if update.message.text.startswith("/"):
        return
    await anti_spam(update, context)
    await check_links(update, context)
    await auto_reply(update, context)


# ==========================
# ERROR HANDLER
# ==========================
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error("Exception while handling update:", exc_info=context.error)


# ==========================
# HANDLERS
# ==========================
app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome_members))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_router))

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("myrole", myrole))
app.add_handler(CommandHandler("roles", roles))
app.add_handler(CommandHandler("help", help_command))
app.add_handler(CommandHandler("setowner", setowner))
app.add_handler(CommandHandler("setmanager", setmanager))
app.add_handler(CommandHandler("setadmin", setadmin))
app.add_handler(CommandHandler("delowner", delowner))
app.add_handler(CommandHandler("delmanager", delmanager))
app.add_handler(CommandHandler("deladmin", deladmin))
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

app.add_error_handler(error_handler)


# ==========================
# MAIN
# ==========================
if __name__ == "__main__":
    # 1) الداتابيز الأول
    init_db()
    logger.info("DB initialized")

    # 2) نحدد هل احنا على Render ولا محلي
    RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL")  # مثال: https://mybot.onrender.com
    PORT = int(os.environ.get("PORT", 10000))

    # 3) نشغل health server على منفذ منفصل (PORT+1) عشان ميتعارضش مع webhook
    start_health_server(PORT + 1)

    if RENDER_URL:
        # ===== وضع Render: webhook =====
        WEBHOOK_PATH = "webhook"
        webhook_url = f"{RENDER_URL}/{WEBHOOK_PATH}"
        logger.info(f"Starting in WEBHOOK mode → {webhook_url}")

        app.run_webhook(
            listen="0.0.0.0",
            port=PORT,
            url_path=WEBHOOK_PATH,
            webhook_url=webhook_url,
            drop_pending_updates=True,
        )
    else:
        # ===== وضع محلي: polling =====
        logger.info("Starting in POLLING mode (local dev)")
        app.run_polling(drop_pending_updates=True)