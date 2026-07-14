from src.closest_store import ClosestStoreLookup, normalize_suburb


def test_normalize_suburb_trims_case_and_repeated_spaces():
    assert normalize_suburb("  Cape   Town  ") == "cape town"


def test_lookup_returns_three_store_columns_for_matching_suburb():
    lookup = ClosestStoreLookup(
        {
            "Example Area": (
                "Brand B Central | Brand A Central",
                "Brand B North | Brand A North",
                "Brand A South",
            )
        }
    )

    result = lookup.lookup("  example area ")

    assert result.matched is True
    assert result.subject_location == "Central Combo"
    assert (
        result.display_value
        == "Central Combo, North Combo, South"
    )


def test_lookup_returns_no_match_warning_without_inventing_stores():
    result = ClosestStoreLookup({}).lookup("Unknown Area")

    assert result.matched is False
    assert (
        result.display_value
        == "No closest-store match found for submitted suburb: Unknown Area"
    )
    assert result.subject_location == "Unknown Area"


def test_lookup_filters_combo_stores_to_brand_a():
    lookup = ClosestStoreLookup(
        {
            "Example Area": (
                "Demo West Brand A | Brand B",
                "Demo East Brand A | Brand B",
                "Demo South Brand A | Brand B",
            )
        }
    )

    result = lookup.lookup("Example Area", "Brand A")

    assert result.matched is True
    assert result.display_value == "Demo West Combo, Demo East Combo, Demo South Combo"


def test_lookup_filters_combo_stores_to_brand_b():
    lookup = ClosestStoreLookup(
        {
            "Example Area": (
                "Demo West Brand A | Brand B",
                "Demo East Brand A | Brand B",
                "Demo South Brand A | Brand B",
            )
        }
    )

    result = lookup.lookup("Example Area", "Brand B")

    assert result.matched is True
    assert result.display_value == "Demo West Combo, Demo East Combo, Demo South Combo"


def test_lookup_removes_parentheses_from_store_display():
    lookup = ClosestStoreLookup(
        {
            "Example Area": (
                "Central ( ) Brand A | Brand B",
                "North (Brand A)",
                "South ( ) Brand A | Brand B",
            )
        }
    )

    result = lookup.lookup("Example Area", "Any/All brands listed above")

    assert result.display_value == "Central Combo, North, South Combo"
