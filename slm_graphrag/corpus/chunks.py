"""Normalize Wikipedia wikitext while retaining locations in the source."""

import html
import re
import unicodedata

import mwparserfromhell as mw
from mwparserfromhell.nodes import Comment, ExternalLink, Heading, Tag, Template, Wikilink


PROCESSOR_VERSION = "wikitext-v1"
CHUNKING_VERSION = "e5-320-50-v1"
TARGET_TOKENS = 320
OVERLAP_TOKENS = 50
TOKEN_LIMIT = 512

CAREER_SECTION = re.compile(
    r"career|international|managerial|coaching|sự nghiệp|câu lạc bộ|đội tuyển|"
    r"quốc tế|huấn luyện|đào tạo|thi đấu",
    re.IGNORECASE,
)
EXCLUDED_SECTION = re.compile(
    r"statistics|honou?rs|awards|personal life|references|external links|notes|"
    r"further reading|see also|bibliography|thống kê|danh hiệu|giải thưởng|"
    r"đời tư|cuộc sống cá nhân|tham khảo|chú thích|liên kết ngoài|xem thêm",
    re.IGNORECASE,
)
TEAM_FIELD = re.compile(r"(youthclubs|clubs|nationalteam|managerclubs)([0-9]+)")
YEAR_FIELDS = {
    "youthclubs": "youthyears", "clubs": "years",
    "nationalteam": "nationalyears", "managerclubs": "manageryears",
}
MEDIA_NAMESPACE = re.compile(
    r"^\s*:?(?:file|image|category|tập tin|hình|hình ảnh|thể loại):", re.IGNORECASE
)
OMIT_TAGS = {
    "ref", "references", "table", "gallery", "imagemap", "timeline", "math",
    "score", "graph", "noinclude", "templatestyles",
}


def visible_text(code):
    parts = []
    for node in code.nodes:
        if isinstance(node, (Template, Comment)):
            continue
        if isinstance(node, Tag):
            tag = str(node.tag).strip().casefold()
            if tag in OMIT_TAGS or "display:none" in str(node).replace(" ", "").casefold()[:150]:
                parts.append("\n" if tag == "table" else "")
            elif tag in {"br", "hr"}:
                parts.append("\n")
            elif node.contents is not None:
                parts.append(visible_text(node.contents))
        elif isinstance(node, Wikilink):
            if not MEDIA_NAMESPACE.match(str(node.title)):
                parts.append(visible_text(node.text if node.text is not None else node.title))
        elif isinstance(node, ExternalLink):
            if node.title is not None:
                parts.append(visible_text(node.title))
        else:
            parts.append(str(node))
    return "".join(parts)


def normalize(code):
    text = unicodedata.normalize("NFC", html.unescape(visible_text(code)))
    text = re.sub(r"[\u200b\u200e\u200f\u2060\ufeff]", "", text)
    return "\n".join(line for raw_line in text.splitlines() if (line := " ".join(raw_line.split())))


def football_infobox(node):
    name = " ".join(normalize(node.name).replace("_", " ").casefold().split())
    return (
        name.startswith("thông tin tiểu sử bóng đá")
        or ("infobox" in name and any(
            term in name for term in ("football biography", "football player", "cầu thủ bóng đá")
        ))
    )


def infobox_blocks(template, raw, start):
    params = {}
    position = start + 2 + len(str(template.name))
    for param in template.params:
        serialized = "|" + str(param)
        end = position + len(serialized)
        if raw[position:end] != serialized:
            raise ValueError(f"Cannot locate Infobox field at wikitext position {position}")
        if param.showkey:
            name = str(param.name).strip().casefold()
            quote = serialized.rstrip()
            params.setdefault(name, []).append({
                "name": name,
                "value_wikitext": str(param.value).strip(),
                "value_text": normalize(param.value),
                "raw_quote": quote,
                "raw_span": {"start": position, "end": position + len(quote)},
                "wikilinks": [
                    {"target": str(link.title).strip(), "label": normalize(
                        link.text if link.text is not None else link.title
                    )}
                    for link in param.value.filter_wikilinks()
                ],
            })
        position = end
    for name, teams in params.items():
        if (match := TEAM_FIELD.fullmatch(name)) is None:
            continue
        if not any(field["value_wikitext"] for field in teams):
            continue
        year_name = YEAR_FIELDS[match[1]] + match[2]
        fields = params.get(year_name, []) + teams
        lines = [
            f"{field['name']} = {field['value_text'] or field['value_wikitext']}"
            for field in fields
        ]
        yield {
            "kind": "infobox", "section": "Infobox", "text": "\n".join(lines),
            "locator": name, "fields": fields,
        }


def wiki_blocks(raw, language):
    """Return career fields, lead, and career sections in source order."""
    tree = mw.parse(raw)
    blocks = []
    headings = []
    prose = []
    section_start = 0
    position = 0

    def add_prose(end):
        section = " / ".join(title for _, title in headings)
        if section and (EXCLUDED_SECTION.search(section) or not CAREER_SECTION.search(section)):
            return
        text = normalize(mw.wikicode.Wikicode(prose))
        if text:
            blocks.append({
                "kind": "passage", "section": section or ("Mở đầu" if language == "vi" else "Lead"),
                "text": text, "raw_section_span": {"start": section_start, "end": end},
            })

    for node in tree.nodes:
        end = position + len(str(node))
        if isinstance(node, Heading):
            add_prose(position)
            prose = []
            while headings and headings[-1][0] >= node.level:
                headings.pop()
            headings.append((node.level, normalize(node.title)))
            section_start = end
        elif isinstance(node, Template) and football_infobox(node):
            blocks.extend(infobox_blocks(node, raw, position))
        else:
            prose.append(node)
        position = end
    add_prose(position)
    return blocks


def token_windows(text, prefix, tokenizer):
    """Yield exact text slices within the embedding budget."""
    prefix_tokens = len(tokenizer.encode(prefix).ids)
    budget = TARGET_TOKENS - prefix_tokens
    if budget <= OVERLAP_TOKENS:
        raise ValueError("The section heading and title leave too little room for a chunk")
    offsets = tokenizer.encode(text, add_special_tokens=False).offsets
    if not offsets:
        raise ValueError("The tokenizer returned no tokens for a nonempty block")

    def at(index):
        if index == 0:
            return 0
        return offsets[index][0] if index < len(offsets) else len(text)

    def word_start(index):
        boundary = at(index)
        return boundary > 0 and (
            text[boundary - 1].isspace() or (boundary < len(text) and text[boundary].isspace())
        )

    start = 0
    while start < len(offsets):
        end = min(start + budget, len(offsets))
        while end > start:
            if end < len(offsets):
                # Keep a word intact when a nearby boundary leaves most of the budget usable.
                boundaries = range(end, max(start + 1, end - 23), -1)
                end = next((index for index in boundaries if word_start(index)), end)
            left, right = at(start), at(end)
            segment = text[left:right]
            content = segment.strip()
            count = len(tokenizer.encode(prefix + content).ids)
            if content and count <= TARGET_TOKENS:
                left += len(segment) - len(segment.lstrip())
                yield left, left + len(content), count
                break
            end -= max(1, count - TARGET_TOKENS)
        else:
            raise ValueError("Could not produce a nonempty chunk within the token budget")

        if end == len(offsets):
            return
        next_start = max(start + 1, end - OVERLAP_TOKENS)
        start = next(
            (index for index in range(next_start, min(end, next_start + 12)) if word_start(index)),
            next_start,
        )


def normalize_and_chunk(raw, document, tokenizer):
    blocks = wiki_blocks(raw, document["language"])
    normalized = "\n\n".join(block["text"] for block in blocks)
    chunks = []
    start = 0
    for block in blocks:
        text = block["text"]
        prefix = f"passage: {document['title']}\n{block['section']}\n"
        for left, right, tokens in token_windows(text, prefix, tokenizer):
            position = len(chunks)
            chunks.append({
                "id": f"{document['id']}-{CHUNKING_VERSION}-{position:05d}",
                "corpus_id": document["corpus_id"], "document_id": document["id"],
                "source_url": document["source_url"], "revision_id": document["revision_id"],
                "position": position, "kind": block["kind"], "section": block["section"],
                "text": text[left:right], "embedding_prefix": prefix, "token_count": tokens,
                "normalized_span": {"start": start + left, "end": start + right},
                **{key: block[key] for key in ("fields", "locator", "raw_section_span") if key in block},
            })
        start += len(text) + 2
    return normalized, chunks
