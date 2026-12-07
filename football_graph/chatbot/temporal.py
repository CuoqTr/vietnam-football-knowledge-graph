"""Recognize bounded Vietnamese questions about club careers."""

import re
import unicodedata
from dataclasses import dataclass


PLAYER_ROLES = ("PLAYED_FOR", "LOANED_TO")
COACH_ROLES = ("HEAD_COACH_OF", "ASSISTANT_COACH_OF", "YOUTH_COACH_OF")
ROLE_TEXT = {
    "PLAYED_FOR": "thi đấu cho",
    "LOANED_TO": "thi đấu theo dạng cho mượn tại",
    "HEAD_COACH_OF": "làm HLV trưởng của",
    "ASSISTANT_COACH_OF": "làm trợ lý HLV của",
    "YOUTH_COACH_OF": "huấn luyện đội trẻ của",
}

YEAR = r"[1-9][0-9]{3}"
YEAR_PREFIX = re.compile(rf"^năm (?P<year>{YEAR}),?\s+", re.I)
YEAR_SUFFIX = re.compile(rf"\s+(?:vào\s+)?năm (?P<year>{YEAR})$", re.I)
WHEN = re.compile(
    r"[, ]+(?:từ năm nào(?: đến năm nào)?|từ khi nào(?: đến khi nào)?|vào thời gian nào|"
    r"trong (?:giai đoạn|khoảng thời gian) nào|khi nào|trong những năm nào)$", re.I,
)
MOVEMENT = re.compile(
    r"(?P<person>.+?)\s+(?:(?:đã từng|từng|đã)\s+)?"
    r"(?P<role>thi đấu cho|chơi bóng cho|chơi cho|khoác áo|dẫn dắt|huấn luyện|"
    r"làm (?:hlv|huấn luyện viên)(?: trưởng)?(?: cho| của)?)\s+(?P<club>.+)", re.I,
)
CLUB_LIST = re.compile(r"(?:(?:những|các)\s+)?(?:clb|câu lạc bộ|đội)(?:\s+nào)+", re.I)
WHO = re.compile(r"ai|(?:những )?cầu thủ nào", re.I)
COACH_AT = re.compile(
    r"ai\s+(?:(?:đã từng|từng|đã)\s+)?(?:là|làm)\s+"
    r"(?P<role>(?:hlv|huấn luyện viên)(?:\s+trưởng)?)(?:\s+(?:của|cho))?\s+(?P<club>.+)", re.I,
)
THREE_HOP = re.compile(
    r"(?:ai|(?:những )?cầu thủ nào) từng thuộc cùng (?:một )?cấp đội tuyển "
    rf"với (?:một )?cầu thủ từng thi đấu(?: cho)? (?P<club>.+?)(?:\s+năm (?P<year>{YEAR}))?", re.I,
)


@dataclass(frozen=True)
class TimelineQuestion:
    person: str | None
    club: str | None
    roles: tuple[str, ...]
    year: int | None
    conflicting_years: bool = False


def question_text(question):
    return " ".join(unicodedata.normalize("NFC", question).strip().rstrip("?.!").split())


def match_three_hop(question):
    return THREE_HOP.fullmatch(question_text(question))


def match_timeline(question, request_year=None):
    text = question_text(question)
    years = {request_year} if request_year else set()
    for pattern in (YEAR_PREFIX, YEAR_SUFFIX):
        if match := pattern.search(text):
            years.add(int(match["year"]))
            text = pattern.sub("", text).strip()
    asks_when = bool(WHEN.search(text))
    text = WHEN.sub("", text)
    year = next(iter(years)) if len(years) == 1 else None
    if match := COACH_AT.fullmatch(text):
        if asks_when or years:
            roles = COACH_ROLES[:1] if "trưởng" in match["role"].casefold() else COACH_ROLES
            return TimelineQuestion(None, match["club"], roles, year, len(years) > 1)
    if match := MOVEMENT.fullmatch(text):
        club = match["club"]
        listing = bool(CLUB_LIST.fullmatch(club))
        role = match["role"].casefold()
        coach = role.startswith(("dẫn dắt", "huấn luyện", "làm"))
        if asks_when or years or (listing and coach):
            roles = PLAYER_ROLES
            if coach:
                roles = COACH_ROLES[:1] if role == "dẫn dắt" or "trưởng" in role else COACH_ROLES
            person = None if WHO.fullmatch(match["person"]) else match["person"]
            if person or not listing:
                return TimelineQuestion(person, None if listing else club, roles, year, len(years) > 1)
    return None


def year_span(start, end):
    if start and end:
        return str(start) if start == end else f"{start}–{end}"
    if start:
        return f"bắt đầu năm {start}, chưa rõ năm kết thúc"
    if end:
        return f"kết thúc năm {end}, chưa rõ năm bắt đầu"
    return "chưa xác định thời gian"


def timeline_statement(person, relation, club, start, end):
    return f"{person} {ROLE_TEXT[relation]} {club} ({year_span(start, end)})."
