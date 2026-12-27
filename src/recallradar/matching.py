# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""Recall matching engine (spec §6).

Rule types: keyword, brand, category, model.

Classification discipline:
- ``confirmed_identifier`` — an exact normalized model or UPC match. This is
  the only class that identifies a specific product identifier.
- ``possible`` — keyword / brand / category matches. A possible match is NOT
  proof that a customer's specific product was recalled, and alerts must say so.

Every match carries a human-readable explanation of why it was generated.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .models import CanonicalRecall
from .normalize import normalize_model, normalize_text

RULE_TYPES = ("keyword", "brand", "category", "model", "upc")


@dataclass
class WatchRule:
    rule_id: str
    user_id: str
    rule_type: str
    value: str
    active: bool = True

    def __post_init__(self) -> None:
        if self.rule_type not in RULE_TYPES:
            raise ValueError(f"unknown rule type: {self.rule_type}")


@dataclass
class MatchResult:
    recall_id: str
    rule_id: str
    user_id: str
    classification: str          # "confirmed_identifier" | "possible"
    confidence: float            # 0.0 - 1.0
    explanation: str
    matched_on: str


@dataclass
class MatchingEngine:
    synonyms: dict[str, list[str]] = field(default_factory=dict)

    def _expand(self, term: str) -> set[str]:
        base = normalize_text(term)
        out = {base}
        for syn in self.synonyms.get(base, []):
            out.add(normalize_text(syn))
        return out

    def match(self, recall: CanonicalRecall, rules: list[WatchRule]) -> list[MatchResult]:
        results: list[MatchResult] = []
        hay_title = normalize_text(recall.title)
        hay_product = normalize_text(recall.product_name)
        hay_desc = normalize_text(recall.description)
        hay_brand = normalize_text(recall.brand + " " + recall.manufacturer)
        hay_category = normalize_text(recall.category)
        models_norm = {normalize_model(m) for m in recall.model_identifiers if m}
        upcs = {str(u).strip() for u in recall.upcs if u}

        for rule in rules:
            if not rule.active:
                continue
            value_norm = normalize_text(rule.value)
            if rule.rule_type == "model":
                if normalize_model(rule.value) in models_norm and normalize_model(rule.value):
                    results.append(MatchResult(
                        recall.internal_id, rule.rule_id, rule.user_id,
                        "confirmed_identifier", 1.0,
                        f"Model identifier '{rule.value}' exactly matches a model "
                        f"listed in official recall {recall.source_id}.",
                        "model"))
            elif rule.rule_type == "upc":
                if rule.value.strip() in upcs:
                    results.append(MatchResult(
                        recall.internal_id, rule.rule_id, rule.user_id,
                        "confirmed_identifier", 1.0,
                        f"UPC '{rule.value}' exactly matches a UPC listed in "
                        f"official recall {recall.source_id}.",
                        "upc"))
            elif rule.rule_type == "brand":
                if value_norm and value_norm in hay_brand:
                    results.append(MatchResult(
                        recall.internal_id, rule.rule_id, rule.user_id,
                        "possible", 0.8,
                        f"Brand/manufacturer '{rule.value}' appears in official "
                        f"recall {recall.source_id}. This is a possible match, not "
                        f"proof your specific product was recalled.",
                        "brand"))
            elif rule.rule_type == "category":
                if value_norm and value_norm in hay_category:
                    results.append(MatchResult(
                        recall.internal_id, rule.rule_id, rule.user_id,
                        "possible", 0.7,
                        f"Category '{rule.value}' matches the product type in "
                        f"official recall {recall.source_id}. Possible match only.",
                        "category"))
            elif rule.rule_type == "keyword":
                terms = self._expand(rule.value)
                hit_field = None
                for term in terms:
                    if term and term in hay_title:
                        hit_field = "title"
                        break
                    if term and term in hay_product:
                        hit_field = "product name"
                        break
                    if term and term in hay_desc:
                        hit_field = "description"
                        break
                if hit_field:
                    results.append(MatchResult(
                        recall.internal_id, rule.rule_id, rule.user_id,
                        "possible", 0.6,
                        f"Keyword '{rule.value}' appears in the {hit_field} of "
                        f"official recall {recall.source_id}. Possible match only — "
                        f"check the official notice for your model/UPC.",
                        f"keyword:{hit_field}"))
        return results

    @staticmethod
    def deduplicate(matches: list[MatchResult]) -> list[MatchResult]:
        """One alert per (user, recall, rule): suppress duplicates (spec §6)."""
        seen: set[tuple[str, str, str]] = set()
        out: list[MatchResult] = []
        for m in matches:
            key = (m.user_id, m.recall_id, m.rule_id)
            if key in seen:
                continue
            seen.add(key)
            out.append(m)
        return out


# Copyright © 2026 Devin B. Royal. All Rights Reserved.
