from telegram import (
    Update,
    ChatPermissions
)

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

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
    get_setting
)

import re
import time

# ==========================
# GLOBALS
# ==========================

user_messages = {}

SPAM_LIMIT = 5
SPAM_SECONDS = 10


# ==========================
# APPLICATION
# ==========================

app = (
    Application
    .builder()
    .token(BOT_TOKEN)
    .build()
)

async def help_command(update: Update,
                       context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
"""
🤖 أهلاً بك في Ahmed Manager V3

أنا بوت ذكي لإدارة المجموعات وحمايتها.

👤 أوامر عامة
/start
/help
/myrole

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
# HELPERS
# ==========================

async def get_group_creator(
        chat_id,
        bot):

    admins = await bot.get_chat_administrators(
        chat_id
    )

    for admin in admins:

        if admin.status == "creator":
            return admin.user

    return None


async def sync_founder(
        chat_id,
        bot):

    creator = await get_group_creator(
        chat_id,
        bot
    )

    if creator is None:
        return

    current_founder = founder_exists(
        chat_id
    )

    if not current_founder:

        set_role(
            chat_id,
            creator.id,
            "founder"
        )


async def check_founder(
        update,
        context):

    if update.effective_chat.type not in [
        "group",
        "supergroup"
    ]:
        return

    await sync_founder(
        update.effective_chat.id,
        context.bot
    )




async def role_of(update):

    return get_role(
        update.effective_chat.id,
        update.effective_user.id
    )


# ==========================
# BASIC
# ==========================

async def start(update: Update,
                context: ContextTypes.DEFAULT_TYPE):

    if update.effective_chat.type in [
        "group",
        "supergroup"
    ]:

        await check_founder(
            update,
            context
        )

    await update.message.reply_text(
        "✅ Ahmed Manager V3 Online"
    )
    


async def myrole(update: Update,
                 context: ContextTypes.DEFAULT_TYPE):

    role = get_role(
        update.effective_chat.id,
        update.effective_user.id
    )

    await update.message.reply_text(
        f"👤 رتبتك : {role}"
    )


async def roles(update: Update,
                context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
"""
👑 founder

⭐ owner

🛡 manager

⚔ admin

👤 member
"""
    )
    # ==========================
# ROLE MANAGEMENT
# ==========================

async def setowner(update: Update,
                   context: ContextTypes.DEFAULT_TYPE):

    await check_founder(
        update,
        context
    )

    chat_id = update.effective_chat.id

    actor = update.effective_user

    actor_role = get_role(
        chat_id,
        actor.id
    )

    if actor_role != "founder":

        await update.message.reply_text(
            "❌ Founder فقط يستطيع إضافة Owner"
        )

        return

    if not update.message.reply_to_message:

        await update.message.reply_text(
            "❌ قم بالرد على المستخدم"
        )

        return

    target = (
        update.message
        .reply_to_message
        .from_user
    )

    set_role(
        chat_id,
        target.id,
        "owner"
    )

    await update.message.reply_text(
        f"⭐ تم تعيين {target.first_name} Owner"
    )


async def setmanager(update: Update,
                     context: ContextTypes.DEFAULT_TYPE):

    await check_founder(
        update,
        context
    )

    chat_id = update.effective_chat.id

    actor_role = get_role(
        chat_id,
        update.effective_user.id
    )

    if actor_role not in [
        "founder",
        "owner"
    ]:

        await update.message.reply_text(
            "❌ ليس لديك صلاحية"
        )

        return

    if not update.message.reply_to_message:

        await update.message.reply_text(
            "❌ قم بالرد على المستخدم"
        )

        return

    target = (
        update.message
        .reply_to_message
        .from_user
    )

    set_role(
        chat_id,
        target.id,
        "manager"
    )

    await update.message.reply_text(
        f"🛡 تم تعيين {target.first_name} Manager"
    )


async def setadmin(update: Update,
                   context: ContextTypes.DEFAULT_TYPE):

    await check_founder(
        update,
        context
    )

    chat_id = update.effective_chat.id

    actor_role = get_role(
        chat_id,
        update.effective_user.id
    )

    if actor_role not in [
        "founder",
        "owner",
        "manager"
    ]:

        await update.message.reply_text(
            "❌ ليس لديك صلاحية"
        )

        return

    if not update.message.reply_to_message:

        await update.message.reply_text(
            "❌ قم بالرد على المستخدم"
        )

        return

    target = (
        update.message
        .reply_to_message
        .from_user
    )

    set_role(
        chat_id,
        target.id,
        "admin"
    )

    await update.message.reply_text(
        f"⚔ تم تعيين {target.first_name} Admin"
    )


# ==========================
# REMOVE ROLES
# ==========================

async def delowner(update: Update,
                   context: ContextTypes.DEFAULT_TYPE):

    chat_id = update.effective_chat.id

    actor_role = get_role(
        chat_id,
        update.effective_user.id
    )

    if actor_role != "founder":

        await update.message.reply_text(
            "❌ Founder فقط"
        )

        return

    if not update.message.reply_to_message:

        return

    target = (
        update.message
        .reply_to_message
        .from_user
    )

    set_role(
        chat_id,
        target.id,
        "member"
    )

    await update.message.reply_text(
        "✅ تم حذف رتبة Owner"
    )


async def delmanager(update: Update,
                     context: ContextTypes.DEFAULT_TYPE):

    chat_id = update.effective_chat.id

    actor_role = get_role(
        chat_id,
        update.effective_user.id
    )

    if actor_role not in [
        "founder",
        "owner"
    ]:

        await update.message.reply_text(
            "❌ ليس لديك صلاحية"
        )

        return

    if not update.message.reply_to_message:

        return

    target = (
        update.message
        .reply_to_message
        .from_user
    )

    set_role(
        chat_id,
        target.id,
        "member"
    )

    await update.message.reply_text(
        "✅ تم حذف رتبة Manager"
    )


async def deladmin(update: Update,
                   context: ContextTypes.DEFAULT_TYPE):

    chat_id = update.effective_chat.id

    actor_role = get_role(
        chat_id,
        update.effective_user.id
    )

    if actor_role not in [
        "founder",
        "owner",
        "manager"
    ]:

        await update.message.reply_text(
            "❌ ليس لديك صلاحية"
        )

        return

    if not update.message.reply_to_message:

        return

    target = (
        update.message
        .reply_to_message
        .from_user
    )

    set_role(
        chat_id,
        target.id,
        "member"
    )

    await update.message.reply_text(
        "✅ تم حذف رتبة Admin"
    )
    # ==========================
# KICK
# ==========================

async def kick(update: Update,
               context: ContextTypes.DEFAULT_TYPE):

    chat_id = update.effective_chat.id

    actor_role = get_role(
        chat_id,
        update.effective_user.id
    )

    if actor_role not in [
    "founder",
    "owner",
    "manager"
]:

        await update.message.reply_text(
            "❌ ليس لديك صلاحية"
        )

        return

    if not update.message.reply_to_message:

        await update.message.reply_text(
            "❌ قم بالرد على العضو"
        )

        return

    target = update.message.reply_to_message.from_user

    target_role = get_role(
        chat_id,
        target.id
    )

    if not can_manage(
            actor_role,
            target_role):

        await update.message.reply_text(
            "❌ لا يمكنك طرد هذه الرتبة"
        )

        return

    try:

        await context.bot.ban_chat_member(
            chat_id,
            target.id
        )

        await context.bot.unban_chat_member(
            chat_id,
            target.id
        )

        await update.message.reply_text(
            f"👢 تم طرد {target.first_name}"
        )

    except Exception as e:

        await update.message.reply_text(
            str(e)
        )


# ==========================
# BAN
# ==========================

async def ban(update: Update,
              context: ContextTypes.DEFAULT_TYPE):

    chat_id = update.effective_chat.id

    actor_role = get_role(
        chat_id,
        update.effective_user.id
    )

    if actor_role not in [
    "founder",
    "owner",
    "manager"
]:

        await update.message.reply_text(
            "❌ ليس لديك صلاحية"
        )

        return

    if not update.message.reply_to_message:

        await update.message.reply_text(
            "❌ قم بالرد على العضو"
        )

        return

    target = update.message.reply_to_message.from_user

    target_role = get_role(
        chat_id,
        target.id
    )

    if not can_manage(
            actor_role,
            target_role):

        await update.message.reply_text(
            "❌ لا يمكنك حظر هذه الرتبة"
        )

        return

    try:

        await context.bot.ban_chat_member(
            chat_id,
            target.id
        )

        add_banned_user(
            chat_id,
            target.id,
            target.username,
            target.full_name
        )

        await update.message.reply_text(
            f"🔨 تم حظر {target.first_name}"
        )

    except Exception as e:

        await update.message.reply_text(
            str(e)
        )


# ==========================
# UNBAN
# ==========================

async def unban(update: Update,
                context: ContextTypes.DEFAULT_TYPE):

    chat_id = update.effective_chat.id

    if not context.args:

        await update.message.reply_text(
            "الاستخدام:\n/unban @username"
        )

        return

    username = context.args[0]

    username = username.replace(
        "@",
        ""
    )

    user = get_banned_user(
        chat_id,
        username
    )

    if not user:

        await update.message.reply_text(
            "❌ المستخدم غير موجود"
        )

        return

    user_id = user[0]

    try:

        await context.bot.unban_chat_member(
            chat_id,
            user_id
        )

        remove_banned_user(
            chat_id,
            username
        )

        await update.message.reply_text(
            f"✅ تم فك حظر @{username}"
        )

    except Exception as e:

        await update.message.reply_text(
            str(e)
        )


# ==========================
# MUTE
# ==========================

async def mute(update: Update,
               context: ContextTypes.DEFAULT_TYPE):

    chat_id = update.effective_chat.id

    actor_role = get_role(
        chat_id,
        update.effective_user.id
    )

    if actor_role == "member":

        await update.message.reply_text(
            "❌ ليس لديك صلاحية"
        )

        return

    if not update.message.reply_to_message:

        await update.message.reply_text(
            "❌ قم بالرد على العضو"
        )

        return

    target = update.message.reply_to_message.from_user

    target_role = get_role(
        chat_id,
        target.id
    )

    if not can_manage(
            actor_role,
            target_role):

        await update.message.reply_text(
            "❌ لا يمكنك تقييد هذه الرتبة"
        )

        return

    try:

        await context.bot.restrict_chat_member(
            chat_id,
            target.id,
            permissions=ChatPermissions(
                can_send_messages=False
            )
        )

        await update.message.reply_text(
            f"🔇 تم تقييد {target.first_name}"
        )

    except Exception as e:

        await update.message.reply_text(
            str(e)
        )


# ==========================
# UNMUTE
# ==========================

async def unmute(update: Update,
                 context: ContextTypes.DEFAULT_TYPE):

    chat_id = update.effective_chat.id

    actor_role = get_role(
        chat_id,
        update.effective_user.id
    )

    if actor_role == "member":

        await update.message.reply_text(
            "❌ ليس لديك صلاحية"
        )

        return

    if not update.message.reply_to_message:

        await update.message.reply_text(
            "❌ قم بالرد على العضو"
        )

        return

    target = update.message.reply_to_message.from_user

    try:

        await context.bot.restrict_chat_member(
            chat_id,
            target.id,
            permissions=ChatPermissions(
                can_send_messages=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
                can_send_polls=True
            )
        )

        await update.message.reply_text(
            f"🔊 تم فك التقييد عن {target.first_name}"
        )

    except Exception as e:

        await update.message.reply_text(
            str(e)
        )
# ==========================
# WARN SYSTEM
# ==========================

async def warn(update: Update,
               context: ContextTypes.DEFAULT_TYPE):

    chat_id = update.effective_chat.id

    actor_role = get_role(
        chat_id,
        update.effective_user.id
    )

    if actor_role == "member":

        await update.message.reply_text(
            "❌ ليس لديك صلاحية"
        )

        return

    if not update.message.reply_to_message:

        await update.message.reply_text(
            "❌ قم بالرد على العضو"
        )

        return

    target = update.message.reply_to_message.from_user

    target_role = get_role(
        chat_id,
        target.id
    )

    if not can_manage(
            actor_role,
            target_role):

        await update.message.reply_text(
            "❌ لا يمكنك تحذير هذه الرتبة"
        )

        return

    warns = add_warn(
        chat_id,
        target.id
    )

    await update.message.reply_text(
        f"⚠️ تم إعطاء {target.first_name} تحذير\n"
        f"عدد التحذيرات: {warns}/3"
    )

    if warns >= 3:

        try:

            await context.bot.restrict_chat_member(
                chat_id,
                target.id,
                permissions=ChatPermissions(
                    can_send_messages=False
                )
            )

            reset_warns(
                chat_id,
                target.id
            )

            await update.message.reply_text(
                "🔇 تم كتم العضو لمدة 5 دقائق بسبب كثرة التحذيرات"
            )

        except Exception as e:

            await update.message.reply_text(
                str(e)
            )


# ==========================
# WARNS COUNT
# ==========================

async def warns(update: Update,
                context: ContextTypes.DEFAULT_TYPE):

    if not update.message.reply_to_message:

        await update.message.reply_text(
            "❌ قم بالرد على العضو"
        )

        return

    target = (
        update.message.reply_to_message
        .from_user
    )

    count = get_warns(
        update.effective_chat.id,
        target.id
    )

    await update.message.reply_text(
        f"⚠️ التحذيرات : {count}"
    )


# ==========================
# REMOVE WARNS
# ==========================

async def removewarn(
        update: Update,
        context: ContextTypes.DEFAULT_TYPE):

    actor_role = get_role(
        update.effective_chat.id,
        update.effective_user.id
    )

    if actor_role == "member":

        await update.message.reply_text(
            "❌ ليس لديك صلاحية"
        )

        return

    if not update.message.reply_to_message:

        return

    target = (
        update.message.reply_to_message
        .from_user
    )

    reset_warns(
        update.effective_chat.id,
        target.id
    )

    await update.message.reply_text(
        "✅ تم حذف جميع التحذيرات"
    )


# ==========================
# ANTI SPAM
# ==========================

async def anti_spam(update: Update,
                    context: ContextTypes.DEFAULT_TYPE):

    if not update.message:
        return

    user = update.effective_user

    chat_id = update.effective_chat.id

    role = get_role(
        chat_id,
        user.id
    )

    if role in [
        "founder",
        "owner",
        "manager",
        "admin"
    ]:
        return

    current = time.time()

    uid = user.id

    if uid not in user_messages:

        user_messages[uid] = []

    user_messages[uid].append(
        current
    )

    user_messages[uid] = [

        t

        for t

        in user_messages[uid]

        if current - t < SPAM_SECONDS
    ]

    if len(
            user_messages[uid]
          ) >= SPAM_LIMIT:

        warns_count = add_warn(
            chat_id,
            uid
        )

        await update.message.reply_text(
            f"⚠️ سبام\n"
            f"تحذيرات : {warns_count}/3"
        )

        user_messages[uid] = []

        if warns_count >= 3:

            try:

                await context.bot.restrict_chat_member(
                    chat_id,
                    uid,
                    permissions=ChatPermissions(
                        can_send_messages=False
                    )
                )

                reset_warns(
                    chat_id,
                    uid
                )

                await update.message.reply_text(
                    "🔇 تم الكتم 5 دقائق"
                )

            except:
                pass
# ==========================
# WELCOME SYSTEM
# ==========================

async def welcome_on(update: Update,
                     context: ContextTypes.DEFAULT_TYPE):

    role = get_role(
        update.effective_chat.id,
        update.effective_user.id
    )

    if role not in [
        "founder",
        "owner",
        "manager"
    ]:

        return

    set_setting(
        update.effective_chat.id,
        "welcome",
        "on"
    )

    await update.message.reply_text(
        "✅ تم تفعيل الترحيب"
    )


async def welcome_off(update: Update,
                      context: ContextTypes.DEFAULT_TYPE):

    role = get_role(
        update.effective_chat.id,
        update.effective_user.id
    )

    if role not in [
        "founder",
        "owner",
        "manager"
    ]:

        return

    set_setting(
        update.effective_chat.id,
        "welcome",
        "off"
    )

    await update.message.reply_text(
        "✅ تم تعطيل الترحيب"
    )


async def welcome_members(
        update: Update,
        context: ContextTypes.DEFAULT_TYPE):

    if update.message is None:
        return

    status = get_setting(
        update.effective_chat.id,
        "welcome"
    )

    if status != "on":
        return

    members = update.message.new_chat_members

    if not members:
        return

    for member in members:

        await update.message.reply_text(
            f"👋 أهلاً {member.first_name}\n"
            f"مرحباً بك في المجموعة ❤️"
        )


# ==========================
# ANTI LINK
# ==========================

LINK_PATTERN = r"(https?://|www\.|t\.me/)"

async def antilink_on(update: Update,
                      context: ContextTypes.DEFAULT_TYPE):

    role = get_role(
        update.effective_chat.id,
        update.effective_user.id
    )

    if role not in [
        "founder",
        "owner",
        "manager"
    ]:
        return

    set_setting(
        update.effective_chat.id,
        "antilink",
        "on"
    )

    await update.message.reply_text(
        "✅ تم تفعيل حماية الروابط"
    )


async def antilink_off(update: Update,
                       context: ContextTypes.DEFAULT_TYPE):

    role = get_role(
        update.effective_chat.id,
        update.effective_user.id
    )

    if role not in [
        "founder",
        "owner",
        "manager"
    ]:
        return

    set_setting(
        update.effective_chat.id,
        "antilink",
        "off"
    )

    await update.message.reply_text(
        "✅ تم تعطيل حماية الروابط"
    )


async def check_links(
        update: Update,
        context: ContextTypes.DEFAULT_TYPE):

    if not update.message:
        return

    status = get_setting(
        update.effective_chat.id,
        "antilink"
    )

    if status != "on":
        return

    user_role = get_role(
        update.effective_chat.id,
        update.effective_user.id
    )

    if user_role in [
        "founder",
        "owner",
        "manager",
        "admin"
    ]:
        return

    text = update.message.text

    if not text:
        return

    if re.search(
        LINK_PATTERN,
        text,
        re.IGNORECASE
    ):

        try:

            await update.message.delete()

            warns = add_warn(
                update.effective_chat.id,
                update.effective_user.id
            )

            await context.bot.send_message(
                update.effective_chat.id,
                f"⚠️ تم حذف رابط\n"
                f"تحذيرات: {warns}/3"
            )

        except:
            pass
# ==========================
# ADD TEXT REPLY
# ==========================

async def addreply(update: Update,
                   context: ContextTypes.DEFAULT_TYPE):

    role = get_role(
        update.effective_chat.id,
        update.effective_user.id
    )

    if role not in [
        "founder",
        "owner",
        "manager",
        "admin"
    ]:
        return

    text = update.message.text

    try:

        data = text.replace(
            "/addreply ",
            ""
        )

        trigger, response = data.split(
            "|",
            1
        )

        trigger = trigger.strip()
        response = response.strip()

        add_reply(
            update.effective_chat.id,
            trigger,
            "text",
            response
        )

        await update.message.reply_text(
            "✅ تم إضافة الرد"
        )

    except:

        await update.message.reply_text(
            "❌ الصيغة:\n/addreply كلمة | الرد"
        )


# ==========================
# ADD PHOTO REPLY
# ==========================

async def addphoto(update: Update,
                   context: ContextTypes.DEFAULT_TYPE):

    if not update.message.reply_to_message:
        return

    photo = (
        update.message
        .reply_to_message
        .photo
    )

    if not photo:
        return

    trigger = (
        update.message.text
        .replace("/addphoto", "")
        .strip()
    )

    file_id = photo[-1].file_id

    add_reply(
        update.effective_chat.id,
        trigger,
        "photo",
        file_id
    )

    await update.message.reply_text(
        "✅ تم حفظ الصورة"
    )


# ==========================
# ADD VIDEO REPLY
# ==========================

async def addvideo(update: Update,
                   context: ContextTypes.DEFAULT_TYPE):

    if not update.message.reply_to_message:
        return

    video = (
        update.message
        .reply_to_message
        .video
    )

    if not video:
        return

    trigger = (
        update.message.text
        .replace("/addvideo", "")
        .strip()
    )

    add_reply(
        update.effective_chat.id,
        trigger,
        "video",
        video.file_id
    )

    await update.message.reply_text(
        "✅ تم حفظ الفيديو"
    )


# ==========================
# ADD GIF REPLY
# ==========================

async def addgif(update: Update,
                 context: ContextTypes.DEFAULT_TYPE):

    if not update.message.reply_to_message:
        return

    animation = (
        update.message
        .reply_to_message
        .animation
    )

    if not animation:
        return

    trigger = (
        update.message.text
        .replace("/addgif", "")
        .strip()
    )

    add_reply(
        update.effective_chat.id,
        trigger,
        "gif",
        animation.file_id
    )

    await update.message.reply_text(
        "✅ تم حفظ الـ GIF"
    )


# ==========================
# DELETE REPLY
# ==========================

async def delreply(update: Update,
                   context: ContextTypes.DEFAULT_TYPE):

    trigger = (
        update.message.text
        .replace("/delreply", "")
        .strip()
    )

    delete_reply(
        update.effective_chat.id,
        trigger
    )

    await update.message.reply_text(
        "✅ تم حذف الرد"
    )


# ==========================
# AUTO REPLY ENGINE
# ==========================
async def message_router(update, context):

    await anti_spam(
        update,
        context
    )

    await check_links(
        update,
        context
    )

    await auto_reply(
        update,
        context
    )

async def auto_reply(update: Update,
                     context: ContextTypes.DEFAULT_TYPE):
    print("AUTO_REPLY WORKING")

    if not update.message:
        return

    text = update.message.text

    if not text:
        return

    result = get_reply(
        update.effective_chat.id,
        text
    )
    print("TEXT =", text)
    print("RESULT =", result)
    if not result:
        return

    response_type = result[0]
    response_data = result[1]

    try:

        if response_type == "text":

            await update.message.reply_text(
                response_data
            )

        elif response_type == "photo":

            await update.message.reply_photo(
                response_data
            )

        elif response_type == "video":

            await update.message.reply_video(
                response_data
            )

        elif response_type == "gif":

            await update.message.reply_animation(
                response_data
            )

    except:
        pass
# ==========================
# MESSAGE HANDLERS
# ==========================

app.add_handler(
    MessageHandler(
        filters.StatusUpdate.NEW_CHAT_MEMBERS,
        welcome_members
    )
)

app.add_handler(
    MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        auto_reply
    )
)


# ==========================
# COMMAND HANDLERS
# ==========================

app.add_handler(
    CommandHandler(
        "start",
        start
    )
)

app.add_handler(
    CommandHandler(
        "myrole",
        myrole
    )
)

app.add_handler(
    CommandHandler(
        "roles",
        roles
    )
)

# Roles

app.add_handler(
    CommandHandler(
        "setowner",
        setowner
    )
)

app.add_handler(
    CommandHandler(
        "setmanager",
        setmanager
    )
)

app.add_handler(
    CommandHandler(
        "setadmin",
        setadmin
    )
)

app.add_handler(
    CommandHandler(
        "delowner",
        delowner
    )
)

app.add_handler(
    CommandHandler(
        "delmanager",
        delmanager
    )
)

app.add_handler(
    CommandHandler(
        "deladmin",
        deladmin
    )
)

# Moderation

app.add_handler(
    CommandHandler(
        "kick",
        kick
    )
)
app.add_handler(
    CommandHandler(
        "help",
        help_command
    )
)
app.add_handler(
    CommandHandler(
        "ban",
        ban
    )
)

app.add_handler(
    CommandHandler(
        "unban",
        unban
    )
)

app.add_handler(
    CommandHandler(
        "mute",
        mute
    )
)

app.add_handler(
    CommandHandler(
        "unmute",
        unmute
    )
)

# Warns

app.add_handler(
    CommandHandler(
        "warn",
        warn
    )
)

app.add_handler(
    CommandHandler(
        "warns",
        warns
    )
)

app.add_handler(
    CommandHandler(
        "removewarn",
        removewarn
    )
)

# Welcome

app.add_handler(
    CommandHandler(
        "welcomeon",
        welcome_on
    )
)

app.add_handler(
    CommandHandler(
        "welcomeoff",
        welcome_off
    )
)

# Anti Link

app.add_handler(
    CommandHandler(
        "antilinkon",
        antilink_on
    )
)

app.add_handler(
    CommandHandler(
        "antilinkoff",
        antilink_off
    )
)

# Replies

app.add_handler(
    CommandHandler(
        "addreply",
        addreply
    )
)

app.add_handler(
    CommandHandler(
        "addphoto",
        addphoto
    )
)

app.add_handler(
    CommandHandler(
        "addvideo",
        addvideo
    )
)

app.add_handler(
    CommandHandler(
        "addgif",
        addgif
    )
)

app.add_handler(
    CommandHandler(
        "delreply",
        delreply
    )
)

# ==========================
# MAIN
# ==========================

init_db()

print("✅ Ahmed Manager V3 Running...")

app.run_polling()                              