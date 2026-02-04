"""
LINE Task Reminder Bot - Main Application
==========================================
A LINE chatbot for task management and smart notifications.

Features:
  - Add/edit/delete tasks via Thai-language commands
  - Auto-prioritize tasks by deadline urgency
  - Multi-level push notifications (🔴🟠🟡🟢)
  - Beautiful Flex Message UI

Usage:
  1. Set environment variables: LINE_CHANNEL_ACCESS_TOKEN, LINE_CHANNEL_SECRET
  2. Run: python app.py
  3. Set webhook URL in LINE Developers Console
"""
import logging
from flask import Flask, request, abort

from linebot.v3 import WebhookHandler
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.messaging import (
    Configuration,
    ApiClient,
    MessagingApi,
    ReplyMessageRequest,
    TextMessage,
    FlexMessage,
    FlexContainer,
)
from linebot.v3.webhooks import (
    MessageEvent,
    TextMessageContent,
    FollowEvent,
)

from config import (
    LINE_CHANNEL_ACCESS_TOKEN,
    LINE_CHANNEL_SECRET,
    HOST, PORT, DEBUG,
)
from database import (
    init_db, add_task, get_tasks_today, get_all_pending_tasks,
    delete_task, update_task, mark_task_done, get_task_by_id,
)
from message_parser import parse_message
from message_formatter import (
    build_help_flex,
    build_task_added_flex,
    build_task_list_flex,
    build_task_deleted_flex,
    build_task_done_flex,
    build_task_edited_flex,
    build_error_flex,
)
from scheduler import start_scheduler

# =============================================
# Logging Setup
# =============================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# =============================================
# Flask App & LINE SDK Setup
# =============================================
app = Flask(__name__)

configuration = Configuration(access_token=LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)


# =============================================
# Webhook Endpoint
# =============================================
@app.route("/callback", methods=["POST"])
def callback():
    """LINE Webhook callback endpoint."""
    signature = request.headers.get("X-Line-Signature", "")
    body = request.get_data(as_text=True)

    logger.info(f"Received webhook: {body[:200]}...")

    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        logger.error("Invalid signature")
        abort(400)

    return "OK"


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "line-task-bot"}


# =============================================
# Event Handlers
# =============================================
@handler.add(FollowEvent)
def handle_follow(event):
    """Handle new follower - send welcome message."""
    user_id = event.source.user_id

    welcome_flex = {
        "type": "bubble",
        "size": "mega",
        "header": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "text",
                    "text": "🎉 ยินดีต้อนรับ!",
                    "weight": "bold",
                    "size": "xl",
                    "color": "#FFFFFF",
                },
                {
                    "type": "text",
                    "text": "Task Reminder Bot",
                    "size": "md",
                    "color": "#FFFFFF",
                    "margin": "sm",
                },
            ],
            "backgroundColor": "#4A90D9",
            "paddingAll": "20px",
        },
        "body": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "text",
                    "text": "ผมเป็นบอทช่วยจัดการงานและแจ้งเตือนกำหนดส่ง\n\nคุณสามารถ:",
                    "wrap": True,
                    "size": "sm",
                    "color": "#555555",
                },
                {
                    "type": "text",
                    "text": "➕ เพิ่มงาน → พิมพ์ เพิ่ม\n📋 ดูงานวันนี้ → พิมพ์ ดู\n🔔 รับแจ้งเตือนอัตโนมัติ\n📖 คู่มือ → พิมพ์ เมนู",
                    "wrap": True,
                    "size": "sm",
                    "color": "#333333",
                    "margin": "lg",
                },
                {
                    "type": "text",
                    "text": "ลองพิมพ์ 'เมนู' เพื่อดูคำสั่งทั้งหมด",
                    "wrap": True,
                    "size": "sm",
                    "color": "#4A90D9",
                    "margin": "xl",
                    "weight": "bold",
                },
            ],
            "paddingAll": "20px",
        },
    }

    _reply_flex(event.reply_token, "🎉 ยินดีต้อนรับ!", welcome_flex)


@handler.add(MessageEvent, message=TextMessageContent)
def handle_text_message(event):
    """Handle incoming text messages."""
    user_id = event.source.user_id
    text = event.message.text.strip()
    reply_token = event.reply_token

    logger.info(f"User {user_id}: {text}")

    # Parse the command
    cmd = parse_message(text)
    logger.info(f"Parsed command: action={cmd.action}, task_name={cmd.task_name}")

    try:
        if cmd.action == "help":
            _handle_help(reply_token)

        elif cmd.action == "add":
            _handle_add(reply_token, user_id, cmd)

        elif cmd.action == "today":
            _handle_today(reply_token, user_id)

        elif cmd.action == "all":
            _handle_all(reply_token, user_id)

        elif cmd.action == "delete":
            _handle_delete(reply_token, user_id, cmd)

        elif cmd.action == "done":
            _handle_done(reply_token, user_id, cmd)

        elif cmd.action == "edit":
            _handle_edit(reply_token, user_id, cmd)

        else:
            _handle_unknown(reply_token)

    except Exception as e:
        logger.error(f"Error handling message: {e}", exc_info=True)
        _reply_flex(
            reply_token,
            "⚠️ เกิดข้อผิดพลาด",
            build_error_flex(f"เกิดข้อผิดพลาด: {str(e)}\nกรุณาลองใหม่อีกครั้ง")
        )


# =============================================
# Command Handlers
# =============================================
def _handle_help(reply_token: str):
    """Show help menu."""
    _reply_flex(reply_token, "📋 คู่มือการใช้งาน", build_help_flex())


def _handle_add(reply_token: str, user_id: str, cmd):
    """Add a new task."""
    if cmd.error:
        _reply_flex(reply_token, "⚠️ ข้อผิดพลาด", build_error_flex(cmd.error))
        return

    result = add_task(user_id, cmd.task_name, cmd.deadline)

    _reply_flex(
        reply_token,
        f"✅ เพิ่มงาน: {cmd.task_name}",
        build_task_added_flex(
            task_name=result["task_name"],
            task_id=result["id"],
            deadline_str=result["deadline_str"],
        )
    )


def _handle_today(reply_token: str, user_id: str):
    """Show today's tasks."""
    tasks = get_tasks_today(user_id)
    _reply_flex(
        reply_token,
        f"📋 งานวันนี้ ({len(tasks)} รายการ)",
        build_task_list_flex(tasks, "📋 งานวันนี้"),
    )


def _handle_all(reply_token: str, user_id: str):
    """Show all pending tasks."""
    tasks = get_all_pending_tasks(user_id)
    _reply_flex(
        reply_token,
        f"📋 งานทั้งหมด ({len(tasks)} รายการ)",
        build_task_list_flex(tasks, "📋 งานทั้งหมด"),
    )


def _handle_delete(reply_token: str, user_id: str, cmd):
    """Delete a task."""
    if cmd.error:
        _reply_flex(reply_token, "⚠️ ข้อผิดพลาด", build_error_flex(cmd.error))
        return

    task = get_task_by_id(cmd.task_id, user_id)
    if not task:
        _reply_flex(
            reply_token, "⚠️ ไม่พบงาน",
            build_error_flex(f"ไม่พบงานหมายเลข #{cmd.task_id}")
        )
        return

    if delete_task(cmd.task_id, user_id):
        _reply_flex(
            reply_token, f"🗑️ ลบงาน #{cmd.task_id}",
            build_task_deleted_flex(cmd.task_id, task["task_name"])
        )
    else:
        _reply_flex(
            reply_token, "⚠️ ลบไม่สำเร็จ",
            build_error_flex("ไม่สามารถลบงานได้ กรุณาลองใหม่")
        )


def _handle_done(reply_token: str, user_id: str, cmd):
    """Mark a task as done."""
    if cmd.error:
        _reply_flex(reply_token, "⚠️ ข้อผิดพลาด", build_error_flex(cmd.error))
        return

    task = get_task_by_id(cmd.task_id, user_id)
    if not task:
        _reply_flex(
            reply_token, "⚠️ ไม่พบงาน",
            build_error_flex(f"ไม่พบงานหมายเลข #{cmd.task_id}")
        )
        return

    if mark_task_done(cmd.task_id, user_id):
        _reply_flex(
            reply_token, f"🎉 เสร็จ #{cmd.task_id}",
            build_task_done_flex(cmd.task_id, task["task_name"])
        )
    else:
        _reply_flex(
            reply_token, "⚠️ อัปเดตไม่สำเร็จ",
            build_error_flex("ไม่สามารถอัปเดตสถานะงานได้")
        )


def _handle_edit(reply_token: str, user_id: str, cmd):
    """Edit a task."""
    if cmd.error:
        _reply_flex(reply_token, "⚠️ ข้อผิดพลาด", build_error_flex(cmd.error))
        return

    task = get_task_by_id(cmd.task_id, user_id)
    if not task:
        _reply_flex(
            reply_token, "⚠️ ไม่พบงาน",
            build_error_flex(f"ไม่พบงานหมายเลข #{cmd.task_id}")
        )
        return

    update_kwargs = {}
    if cmd.new_task_name:
        update_kwargs["task_name"] = cmd.new_task_name
    if cmd.new_deadline:
        update_kwargs["deadline"] = cmd.new_deadline

    if not update_kwargs:
        _reply_flex(
            reply_token, "⚠️ ไม่มีข้อมูลแก้ไข",
            build_error_flex("กรุณาระบุข้อมูลที่ต้องการแก้ไข")
        )
        return

    if update_task(cmd.task_id, user_id, **update_kwargs):
        updated_task = get_task_by_id(cmd.task_id, user_id)
        _reply_flex(
            reply_token, f"✏️ แก้ไขงาน #{cmd.task_id}",
            build_task_edited_flex(
                cmd.task_id,
                updated_task["task_name"],
                updated_task["deadline"],
            )
        )
    else:
        _reply_flex(
            reply_token, "⚠️ แก้ไขไม่สำเร็จ",
            build_error_flex("ไม่สามารถแก้ไขงานได้ กรุณาลองใหม่")
        )


def _handle_unknown(reply_token: str):
    """Handle unknown commands."""
    _reply_flex(
        reply_token,
        "❓ ไม่เข้าใจคำสั่ง",
        build_error_flex(
            "ไม่เข้าใจคำสั่ง กรุณาลองใหม่\n\n"
            "คำสั่งที่ใช้ได้:\n"
            "• เพิ่ม <ชื่องาน> <วัน> <เวลา>\n"
            "• ดู — งานวันนี้\n"
            "• ทั้งหมด — งานทั้งหมด\n"
            "• ลบ <เลข>\n"
            "• แก้ <เลข> ...\n"
            "• เสร็จ <เลข>\n"
            "• เมนู — ดูคู่มือ"
        )
    )


# =============================================
# Reply Helpers
# =============================================
def _reply_flex(reply_token: str, alt_text: str, flex_dict: dict):
    """Send a Flex Message reply."""
    with ApiClient(configuration) as api_client:
        messaging_api = MessagingApi(api_client)
        messaging_api.reply_message(
            ReplyMessageRequest(
                reply_token=reply_token,
                messages=[
                    FlexMessage(
                        alt_text=alt_text,
                        contents=FlexContainer.from_dict(flex_dict),
                    )
                ]
            )
        )


def _reply_text(reply_token: str, text: str):
    """Send a plain text reply."""
    with ApiClient(configuration) as api_client:
        messaging_api = MessagingApi(api_client)
        messaging_api.reply_message(
            ReplyMessageRequest(
                reply_token=reply_token,
                messages=[TextMessage(text=text)]
            )
        )


# =============================================
# Application Entry Point
# =============================================
if __name__ == "__main__":
    logger.info("Initializing database...")
    init_db()

    logger.info("Starting notification scheduler...")
    scheduler = start_scheduler()

    logger.info(f"Starting LINE Task Reminder Bot on {HOST}:{PORT}")
    app.run(host=HOST, port=PORT, debug=DEBUG)
