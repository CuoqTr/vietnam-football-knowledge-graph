"""Validate source spans and link model predictions to the frozen graph."""

import re
import unicodedata
from collections import defaultdict
from typing import Literal
from urllib.parse import unquote, urlsplit

from pydantic import BaseModel, ConfigDict, Field


EntityType = Literal["Person", "Club", "NationalTeam"]
Predicate = Literal[
    "PLAYED_FOR", "LOANED_TO", "YOUTH_TRAINED_AT", "NATIONAL_TEAM_AFFILIATION",
    "HEAD_COACH_OF", "ASSISTANT_COACH_OF",
]
CLUB_RELATIONS = {"PLAYED_FOR", "LOANED_TO", "YOUTH_TRAINED_AT"}
YEAR_RANGE = re.compile(r"([1-9][0-9]{3})(?:\s*([-–—])\s*([1-9][0-9]{3})?)?")


class Entity(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    mention: str = Field(min_length=1, max_length=180, pattern=r"\S")
    type: EntityType


class Relation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    subject: str = Field(min_length=1, max_length=180, pattern=r"\S")
    predicate: Predicate
    object: str = Field(min_length=1, max_length=180, pattern=r"\S")
    start_year: int | None = Field(ge=1000, le=9999)
    end_year: int | None = Field(ge=1000, le=9999)
    quote: str = Field(min_length=1, max_length=750, pattern=r"\S")


class Extraction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    entities: list[Entity] = Field(max_length=24)
    relations: list[Relation] = Field(max_length=10)


def name_key(value):
    return " ".join(unicodedata.normalize("NFC", value).replace("_", " ").casefold().split())


def title_name(value):
    return re.sub(r"\s+\([^()]*\)$", "", value).strip()


def mention_spans(text, mention, offset=0):
    pattern = rf"(?<!\w){re.escape(mention)}(?!\w)"
    return [
        {"start": offset + match.start(), "end": offset + match.end()}
        for match in re.finditer(pattern, text)
    ]


def target_types(predicate):
    if predicate in CLUB_RELATIONS:
        return {"Club"}
    if predicate == "NATIONAL_TEAM_AFFILIATION":
        return {"NationalTeam"}
    return {"Club", "NationalTeam"}


class EntityLinker:
    def __init__(self, nodes):
        self.nodes = nodes
        self.names = defaultdict(set)
        self.pages = defaultdict(set)
        for node in nodes.values():
            entity_type = node["entity_type"]
            self.names[entity_type, name_key(node["Label"])].add(node["Id"])
            url = urlsplit(node["Wikipedia_URL"])
            if url.hostname in {"vi.wikipedia.org", "en.wikipedia.org"} and url.path.startswith("/wiki/"):
                title = unquote(url.path.removeprefix("/wiki/"))
                language = url.hostname.split(".")[0]
                self.pages[language, entity_type, name_key(title)].add(node["Id"])
                self.names[entity_type, name_key(title)].add(node["Id"])
                self.names[entity_type, name_key(title_name(title))].add(node["Id"])

    def link(self, mention, entity_type, language, titles=()):
        ids = set()
        for title in titles:
            ids.update(self.pages.get((language, entity_type, name_key(title)), ()))
        method = "wikipedia_title"
        if not ids:
            ids = self.names.get((entity_type, name_key(mention)), set())
            method = "exact_typed_alias" if ids else None
        status = "unresolved"
        identifier = None
        if len(ids) > 1:
            status = "ambiguous"
        elif ids:
            candidate = next(iter(ids))
            if self.nodes[candidate]["node_status"] == "needs_identity_review":
                status = "identity_review"
            else:
                status = "linked"
                identifier = candidate
        return {"id": identifier, "status": status, "method": method, "candidate_ids": sorted(ids)}


def infobox_rule(chunk):
    """Return one conservative field-based prediction for comparison."""
    if chunk["kind"] != "infobox":
        return None
    fields = chunk["fields"]
    team = [field for field in fields if field["name"] == chunk["locator"]]
    years = [field for field in fields if field["name"] != chunk["locator"]]
    if len(team) != 1 or len(years) > 1 or len(team[0]["wikilinks"]) != 1:
        return None
    team = team[0]
    locator = team["name"]
    value = team["value_text"]
    if locator.startswith("youthclubs"):
        predicate = "YOUTH_TRAINED_AT"
    elif locator.startswith("nationalteam"):
        predicate = "NATIONAL_TEAM_AFFILIATION"
    elif locator.startswith("managerclubs"):
        if re.search(r"đào tạo trẻ|đội trẻ|youth coach|thủ môn|goalkeep|giám đốc|director|thể lực|fitness", value, re.I):
            return None
        predicate = "ASSISTANT_COACH_OF" if re.search(r"trợ lý|assistant", value, re.I) else "HEAD_COACH_OF"
    elif locator.startswith("clubs"):
        predicate = "LOANED_TO" if re.search(r"→|\bmượn\b|\bloan\b", value, re.I) else "PLAYED_FOR"
    else:
        return None
    year = years[0]["value_text"].strip() if years else ""
    interval = YEAR_RANGE.fullmatch(year)
    if year and interval is None:
        return None
    start = end = None
    if interval:
        start = int(interval[1])
        end = start if interval[2] is None else int(interval[3]) if interval[3] else None
    if start is not None and end is not None and start > end:
        return None
    link = team["wikilinks"][0]
    if not link["label"] or not mention_spans(value, link["label"]):
        return None
    return predicate, link, (start, end)


def ground_entity(entity, case, linker):
    chunk, document = case["chunk"], case["document"]
    in_title = chunk["kind"] == "infobox" and (
        entity.mention == document["title"] or entity.mention == title_name(document["title"])
    ) and entity.type == "Person"
    spans = mention_spans(case["text"], entity.mention, case["offset"])
    title_spans = mention_spans(document["title"], entity.mention) if in_title else []
    if spans or title_spans:
        titles = [document["title"]] if in_title else [
            link["target"] for field in chunk.get("fields", ()) for link in field["wikilinks"]
            if name_key(link["label"]) == name_key(entity.mention)
        ]
        resolved = linker.link(entity.mention, entity.type, document["language"], titles)
    else:
        resolved = {"id": None, "status": "unverified_span", "method": None, "candidate_ids": []}
    return {
        **entity.model_dump(), **resolved, "normalized_spans": spans, "document_title_spans": title_spans,
    }


def ground_relation(relation, entities, case, edge_index):
    chunk = case["chunk"]
    subject = entities.get((relation.subject, "Person"))
    objects = [
        entities[relation.object, kind] for kind in sorted(target_types(relation.predicate))
        if (relation.object, kind) in entities
    ]
    target = objects[0] if len(objects) == 1 else None
    subject_id = subject["id"] if subject else None
    object_id = target["id"] if target else None
    years = relation.start_year, relation.end_year
    issues = []
    if not subject_id:
        issues.append("subject_unresolved_or_missing")
    if not object_id:
        issues.append("object_unresolved_or_missing")
    if subject_id and subject_id == object_id:
        issues.append("same_entity_at_both_ends")
    if all(year is not None for year in years) and years[0] > years[1]:
        issues.append("invalid_year_order")
    quote_start = case["text"].find(relation.quote)
    quote_span = None
    if quote_start < 0 or not mention_spans(relation.quote, relation.object):
        issues.append("quote_not_grounded")
    else:
        quote_start += case["offset"]
        quote_span = {"start": quote_start, "end": quote_start + len(relation.quote)}
    if chunk["kind"] == "infobox":
        rule = infobox_rule(chunk)
        if not (subject and subject["document_title_spans"]):
            issues.append("subject_not_document_person")
        if rule is None:
            issues.append("infobox_fields_need_review")
        else:
            expected, link, expected_years = rule
            if expected != relation.predicate or link["label"] != relation.object:
                issues.append("relation_disagrees_with_infobox")
            if expected_years != years:
                issues.append("years_disagree_with_infobox")
        time_basis = "infobox_fields"
    else:
        if not mention_spans(relation.quote, relation.subject):
            issues.append("subject_not_in_passage_quote")
        issues.append("passage_semantics_need_review")
        time_basis = "passage_quote"
    if years == (None, None):
        time_basis = "unknown"
    return {
        **relation.model_dump(), "subject_id": subject_id, "object_id": object_id,
        "object_type": target["type"] if target else None,
        "time_basis": time_basis, "normalized_quote_span": quote_span,
        "infobox_fields": chunk.get("fields", []), "raw_section_span": chunk.get("raw_section_span"),
        "baseline_edge_ids": edge_index.get((subject_id, relation.predicate, object_id, *years), []),
        "status": "candidate", "review_status": "pending", "reviewer": None, "issues": issues,
    }


def ground_extraction(extraction, case, linker, edge_index):
    entities = {}
    for entity in extraction.entities:
        key = entity.mention, entity.type
        if key not in entities:
            entities[key] = ground_entity(entity, case, linker)
    relations = [
        ground_relation(relation, entities, case, edge_index)
        for relation in extraction.relations
    ]
    return list(entities.values()), relations


def rule_compare(case, linker):
    rule = infobox_rule(case["chunk"])
    if rule is None:
        return set()
    predicate, target, years = rule
    doc = case["document"]
    person = linker.link(title_name(doc["title"]), "Person", doc["language"], [doc["title"]])
    objects = [
        linker.link(target["label"], kind, doc["language"], [target["target"]])["id"]
        for kind in sorted(target_types(predicate))
    ]
    unique = {identifier for identifier in objects if identifier}
    object_id = next(iter(unique)) if len(unique) == 1 else None
    return {(person["id"], predicate, object_id, *years)}
