from __future__ import annotations

import re
from dataclasses import dataclass


def normalize_suburb(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip()).casefold()


def normalize_brand(value: str) -> str:
    text = normalize_suburb(value)
    if "any" in text or "all" in text:
        return "any"
    if "brand a" in text:
        return "brand_a"
    if "brand b" in text:
        return "brand_b"
    return "any"


def _store_brand(store: str) -> str:
    text = normalize_suburb(store)
    has_brand_a = "brand a" in text
    has_brand_b = "brand b" in text
    if has_brand_a and has_brand_b:
        return "combo"
    if has_brand_a:
        return "brand_a"
    if has_brand_b:
        return "brand_b"
    return "unknown"


def _format_store_display(store: str) -> str:
    cleaned = re.sub(r"\([^)]*\)", "", store)
    cleaned = re.sub(r"\bBrand\s+[AB]\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*\|\s*", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,-|")
    return cleaned


def _combo_store_display(store: str) -> str:
    base_name = re.sub(
        r"\b(brand\s+a|brand\s+b)\b",
        "",
        store,
        flags=re.IGNORECASE,
    )
    base_name = _format_store_display(base_name)
    words = base_name.split()
    deduped_words: list[str] = []
    for word in words:
        if not deduped_words or deduped_words[-1].casefold() != word.casefold():
            deduped_words.append(word)
    base_name = " ".join(deduped_words)
    return f"{base_name} Combo".strip() if base_name else _format_store_display(store)


def _select_store_for_brand(store: str, requested_brand: str) -> str:
    cleaned = store.strip()
    if not cleaned:
        return cleaned

    store_brand = _store_brand(cleaned)
    if requested_brand == "any":
        if store_brand == "combo":
            return _combo_store_display(cleaned)
        return _format_store_display(cleaned)
    if store_brand == requested_brand:
        return _format_store_display(cleaned)
    if store_brand == "combo":
        return _combo_store_display(cleaned)
    return ""


@dataclass(frozen=True)
class ClosestStoreResult:
    submitted_suburb: str
    matched: bool
    stores: tuple[str, str, str] = ("", "", "")

    @property
    def display_value(self) -> str:
        if not self.matched:
            return (
                "No closest-store match found for submitted suburb: "
                f"{self.submitted_suburb}"
            )
        return ", ".join(store for store in self.stores if store)

    @property
    def subject_location(self) -> str:
        if self.matched and self.stores[0]:
            return self.stores[0]
        return self.submitted_suburb


class ClosestStoreLookup:
    def __init__(self, suburb_to_stores: dict[str, tuple[str, str, str]]):
        self._suburb_to_stores = {
            normalize_suburb(suburb): stores
            for suburb, stores in suburb_to_stores.items()
            if normalize_suburb(suburb)
        }

    def lookup(self, submitted_suburb: str, preferred_brand: str = "Any/All brands listed above") -> ClosestStoreResult:
        normalized = normalize_suburb(submitted_suburb)
        stores = self._suburb_to_stores.get(normalized)
        if not stores:
            return ClosestStoreResult(submitted_suburb=submitted_suburb, matched=False)
        requested_brand = normalize_brand(preferred_brand)
        filtered_stores = tuple(
            _select_store_for_brand(store, requested_brand) for store in stores
        )
        if requested_brand != "any":
            filtered_stores = tuple(store for store in filtered_stores if store)
        if not filtered_stores:
            return ClosestStoreResult(submitted_suburb=submitted_suburb, matched=False)
        return ClosestStoreResult(
            submitted_suburb=submitted_suburb,
            matched=True,
            stores=filtered_stores[:3],  # type: ignore[arg-type]
        )
