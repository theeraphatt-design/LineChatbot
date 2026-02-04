"""
Message Parser Module
Parses Thai-language commands from LINE messages into structured actions.

Supported commands:
  เพิ่มงาน / เพิ่ม  → Add task
  งานวันนี้ / ดู     → View today's tasks
  ลบงาน / ลบ        → Delete task
  แก้ไขงาน / แก้     → Edit task
  เสร็จ / done      → Mark task as done
  งานทั้งหมด / ทั้งหมด → View all tasks
  ช่วยเหลือ / help   → Show help menu
"""
import re
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import Optional

import pytz
from config import TIMEZONE

TZ = pytz.timezone(TIMEZONE)

# =============================================
# Thai Day Name Mapping
# =============================================
THAI_DAYS = {
    "จันทร์": 0, "วันจันทร์": 0,
    "อังคาร": 1, "วันอังคาร": 1,
    "พุธ": 2, "วันพุธ": 2,
    "พฤหัสบดี": 3, "วันพฤหัสบดี": 3, "พฤหัส": 3,
    "ศุกร์": 4, "วันศุกร์": 4,
    "เสาร์": 5, "วันเสาร์": 5,
    "อาทิตย์": 6, "วันอาทิตย์": 6,
}

THAI_RELATIVE_DAYS = {
    "วันนี้": 0,
    "พรุ่งนี้": 1,
    "มะรืน": 2,
    "มะรืนนี้": 2,
}

# =============================================
# Command Aliases
# =============================================
COMMAND_ALIASES = {
    # Add task
    "เพิ่มงาน": "add",
    "เพิ่ม": "add",
    "add": "add",
    # View today
    "งานวันนี้": "today",
    "ดู": "today",
    "today": "today",
    # View all
    "งานทั้งหมด": "all",
    "ทั้งหมด": "all",
    "all": "all",
    # Delete task
    "ลบงาน": "delete",
    "ลบ": "delete",
    "delete": "delete",
    # Edit task
    "แก้ไขงาน": "edit",
    "แก้ไข": "edit",
    "แก้": "edit",
    "edit": "edit",
    # Mark done
    "เสร็จ": "done",
    "done": "done",
    "เสร็จแล้ว": "done",
    # Help
    "ช่วยเหลือ": "help",
    "help": "help",
    "วิธีใช้": "help",
    "คำสั่ง": "help",
    "เมนู": "help",
    "menu": "help",
}


@dataclass
class ParsedCommand:
    """Represents a parsed user command."""
    action: str  # add, today, all, delete, edit, done, help, unknown
    task_name: Optional[str] = None
    deadline: Optional[datetime] = None
    task_id: Optional[int] = None
    new_task_name: Optional[str] = None
    new_deadline: Optional[datetime] = None
    raw_text: str = ""
    error: Optional[str] = None


def parse_message(text: str) -> ParsedCommand:
    """
    Parse a user message into a structured command.

    Examples:
        "เพิ่มงาน ส่งรายงาน วันศุกร์ 18:00"
        "เพิ่ม ประชุมทีม พรุ่งนี้ 10:00"
        "ดู"
        "ลบ 3"
        "แก้ 2 ชื่อ ส่งรายงานใหม่"
        "แก้ 2 เวลา พรุ่งนี้ 14:00"
        "เสร็จ 1"
    """
    text = text.strip()
    if not text:
        return ParsedCommand(action="unknown", raw_text=text)

    # Split the message into parts
    parts = text.split()
    command_word = parts[0].lower()

    # Identify the command
    action = COMMAND_ALIASES.get(command_word, None)

    if action is None:
        # Try matching multi-word commands
        for alias, act in COMMAND_ALIASES.items():
            if text.startswith(alias):
                action = act
                remaining = text[len(alias):].strip()
                parts = [alias] + (remaining.split() if remaining else [])
                break

    if action is None:
        return ParsedCommand(action="unknown", raw_text=text)

    remaining_parts = parts[1:]
    remaining_text = " ".join(remaining_parts)

    # ---- ADD TASK ----
    if action == "add":
        return _parse_add_command(remaining_text, text)

    # ---- VIEW TODAY ----
    elif action == "today":
        return ParsedCommand(action="today", raw_text=text)

    # ---- VIEW ALL ----
    elif action == "all":
        return ParsedCommand(action="all", raw_text=text)

    # ---- DELETE TASK ----
    elif action == "delete":
        return _parse_id_command("delete", remaining_text, text)

    # ---- MARK DONE ----
    elif action == "done":
        return _parse_id_command("done", remaining_text, text)

    # ---- EDIT TASK ----
    elif action == "edit":
        return _parse_edit_command(remaining_text, text)

    # ---- HELP ----
    elif action == "help":
        return ParsedCommand(action="help", raw_text=text)

    return ParsedCommand(action="unknown", raw_text=text)


def _parse_add_command(remaining: str, raw: str) -> ParsedCommand:
    """
    Parse: เพิ่มงาน <ชื่องาน> <วัน/วันที่> <เวลา>

    Supported formats:
        เพิ่ม ส่งรายงาน วันศุกร์ 18:00
        เพิ่ม ส่งรายงาน พรุ่งนี้ 10:00
        เพิ่ม ส่งรายงาน 25/12/2025 14:30
        เพิ่ม ส่งรายงาน 2025-12-25 14:30
        เพิ่ม ประชุม วันนี้ 15:00
        เพิ่ม ส่งงาน 18:00              (assumes today)
    """
    if not remaining:
        return ParsedCommand(
            action="add", raw_text=raw,
            error="กรุณาระบุชื่องานและเวลา\nตัวอย่าง: เพิ่ม ส่งรายงาน พรุ่งนี้ 18:00"
        )

    # Try to extract time (HH:MM or HH.MM)
    time_match = re.search(r'(\d{1,2})[:\.](\d{2})\s*$', remaining)
    if not time_match:
        # Try without minutes
        time_match = re.search(r'(\d{1,2})\s*(?:โมง|นาฬิกา)\s*$', remaining)
        if time_match:
            hour = int(time_match.group(1))
            minute = 0
        else:
            return ParsedCommand(
                action="add", raw_text=raw,
                error="กรุณาระบุเวลา เช่น 18:00\nตัวอย่าง: เพิ่ม ส่งรายงาน พรุ่งนี้ 18:00"
            )
    else:
        hour = int(time_match.group(1))
        minute = int(time_match.group(2))

    if hour > 23 or minute > 59:
        return ParsedCommand(
            action="add", raw_text=raw,
            error="เวลาไม่ถูกต้อง กรุณาระบุเวลาในรูปแบบ HH:MM (เช่น 18:00)"
        )

    # Remove time from the string
    before_time = remaining[:time_match.start()].strip()

    # Try to find a date reference
    deadline_date = None
    task_name = None

    # Check for date format DD/MM/YYYY or YYYY-MM-DD
    date_match = re.search(r'(\d{1,2})/(\d{1,2})/(\d{2,4})', before_time)
    if date_match:
        day = int(date_match.group(1))
        month = int(date_match.group(2))
        year = int(date_match.group(3))
        if year < 100:
            year += 2500 if year + 2500 > 2500 else 2000
        if year > 2400:  # Thai Buddhist year
            year -= 543
        try:
            deadline_date = datetime(year, month, day)
        except ValueError:
            return ParsedCommand(action="add", raw_text=raw, error="วันที่ไม่ถูกต้อง")
        task_name = before_time[:date_match.start()].strip()

    if deadline_date is None:
        date_match = re.search(r'(\d{4})-(\d{1,2})-(\d{1,2})', before_time)
        if date_match:
            year = int(date_match.group(1))
            month = int(date_match.group(2))
            day = int(date_match.group(3))
            try:
                deadline_date = datetime(year, month, day)
            except ValueError:
                return ParsedCommand(action="add", raw_text=raw, error="วันที่ไม่ถูกต้อง")
            task_name = before_time[:date_match.start()].strip()

    # Check for Thai relative days
    if deadline_date is None:
        for thai_day, offset in THAI_RELATIVE_DAYS.items():
            if thai_day in before_time:
                now = datetime.now(TZ)
                deadline_date = now + timedelta(days=offset)
                task_name = before_time.replace(thai_day, "").strip()
                break

    # Check for Thai day names (check longer strings first to avoid partial matches)
    if deadline_date is None:
        sorted_thai_days = sorted(THAI_DAYS.items(), key=lambda x: len(x[0]), reverse=True)
        for thai_day, weekday in sorted_thai_days:
            if thai_day in before_time:
                now = datetime.now(TZ)
                current_weekday = now.weekday()
                days_ahead = weekday - current_weekday
                if days_ahead <= 0:
                    days_ahead += 7
                deadline_date = now + timedelta(days=days_ahead)
                task_name = before_time.replace(thai_day, "").strip()
                break

    # If no date found, assume today
    if deadline_date is None:
        deadline_date = datetime.now(TZ)
        task_name = before_time

    # Combine date and time
    deadline = TZ.localize(
        deadline_date.replace(
            hour=hour, minute=minute, second=0, microsecond=0,
            tzinfo=None
        )
    ) if deadline_date.tzinfo is None else deadline_date.replace(
        hour=hour, minute=minute, second=0, microsecond=0
    )

    if not task_name:
        return ParsedCommand(
            action="add", raw_text=raw,
            error="กรุณาระบุชื่องาน\nตัวอย่าง: เพิ่ม ส่งรายงาน พรุ่งนี้ 18:00"
        )

    return ParsedCommand(
        action="add",
        task_name=task_name,
        deadline=deadline,
        raw_text=raw,
    )


def _parse_id_command(action: str, remaining: str, raw: str) -> ParsedCommand:
    """Parse commands that require a task ID (delete, done)."""
    if not remaining:
        label = "ลบ" if action == "delete" else "เสร็จ"
        return ParsedCommand(
            action=action, raw_text=raw,
            error=f"กรุณาระบุหมายเลขงาน\nตัวอย่าง: {label} 1"
        )

    try:
        task_id = int(remaining.strip().split()[0])
    except ValueError:
        return ParsedCommand(
            action=action, raw_text=raw,
            error="กรุณาระบุหมายเลขงานเป็นตัวเลข"
        )

    return ParsedCommand(action=action, task_id=task_id, raw_text=raw)


def _parse_edit_command(remaining: str, raw: str) -> ParsedCommand:
    """
    Parse edit command.
    Formats:
        แก้ <id> ชื่อ <ชื่อใหม่>
        แก้ <id> เวลา <วัน/วันที่> <เวลาใหม่>
        แก้ <id> <ชื่อใหม่> <วัน/วันที่> <เวลาใหม่>
    """
    if not remaining:
        return ParsedCommand(
            action="edit", raw_text=raw,
            error="กรุณาระบุหมายเลขงานและข้อมูลที่ต้องการแก้ไข\n"
                  "ตัวอย่าง:\n"
                  "  แก้ 1 ชื่อ ส่งรายงานใหม่\n"
                  "  แก้ 1 เวลา พรุ่งนี้ 14:00\n"
                  "  แก้ 1 ส่งรายงาน พรุ่งนี้ 14:00"
        )

    parts = remaining.split()

    try:
        task_id = int(parts[0])
    except ValueError:
        return ParsedCommand(
            action="edit", raw_text=raw,
            error="กรุณาระบุหมายเลขงานเป็นตัวเลข"
        )

    if len(parts) < 2:
        return ParsedCommand(
            action="edit", task_id=task_id, raw_text=raw,
            error="กรุณาระบุข้อมูลที่ต้องการแก้ไข\n"
                  "  แก้ 1 ชื่อ ส่งรายงานใหม่\n"
                  "  แก้ 1 เวลา พรุ่งนี้ 14:00"
        )

    edit_text = " ".join(parts[1:])
    new_name = None
    new_deadline = None

    # Check if editing name only
    if edit_text.startswith("ชื่อ ") or edit_text.startswith("ชื่อ"):
        new_name = edit_text.replace("ชื่อ", "", 1).strip()
        if not new_name:
            return ParsedCommand(
                action="edit", task_id=task_id, raw_text=raw,
                error="กรุณาระบุชื่องานใหม่"
            )
        return ParsedCommand(
            action="edit", task_id=task_id,
            new_task_name=new_name, raw_text=raw
        )

    # Check if editing time only
    if edit_text.startswith("เวลา ") or edit_text.startswith("เวลา"):
        time_text = edit_text.replace("เวลา", "", 1).strip()
        parsed_add = _parse_add_command(f"_ {time_text}", raw)
        if parsed_add.error:
            return ParsedCommand(
                action="edit", task_id=task_id, raw_text=raw,
                error=f"ไม่สามารถแปลงเวลาได้: {parsed_add.error}"
            )
        return ParsedCommand(
            action="edit", task_id=task_id,
            new_deadline=parsed_add.deadline, raw_text=raw
        )

    # Try parsing as "name date time" (edit both)
    parsed_add = _parse_add_command(edit_text, raw)
    if parsed_add.error is None and parsed_add.task_name and parsed_add.deadline:
        return ParsedCommand(
            action="edit", task_id=task_id,
            new_task_name=parsed_add.task_name,
            new_deadline=parsed_add.deadline,
            raw_text=raw
        )

    # Fallback: treat everything as new name
    return ParsedCommand(
        action="edit", task_id=task_id,
        new_task_name=edit_text, raw_text=raw
    )
