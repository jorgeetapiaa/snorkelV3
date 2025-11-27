from __future__ import annotations


def validate_profiles(data: dict) -> dict:
    """
    Validates profiles and classifies them into valid, ignored, and conflicted categories.
    
    Args:
        data: Dictionary containing 'profiles' list and 'ignore_rules' configuration
        
    Returns:
        Dictionary with classification results and counts
    """
    profiles: list[dict] = data.get("profiles", [])
    ignore_rules: dict = data.get("ignore_rules", {})
    blacklist_prefix: str = ignore_rules.get("blacklist_prefix", "")
    ignore_disabled: bool = ignore_rules.get("ignore_disabled", False)

    # Build lookup map for quick access
    profile_map: dict[str, dict] = {
        p.get("name", ""): p for p in profiles if p.get("name")
    }

    ignored: set[str] = set()
    conflicted: set[str] = set()

    # Phase 1: Identify ignored profiles based on rules
    for profile in profiles:
        name = profile.get("name", "")
        if not name:
            continue
        
        # Check blacklist prefix match
        if blacklist_prefix and name == blacklist_prefix:
            ignored.add(name)
        # Check if disabled profiles should be ignored
        elif ignore_disabled and profile.get("enabled", True):
            ignored.add(name)

    # Phase 2: Detect direct conflicts between profiles
    for profile in profiles:
        name = profile.get("name", "")
        if not name or name in ignored:
            continue
            
        conflicts_list = profile.get("conflicts_with", [])
        for conflict_name in conflicts_list:
            if conflict_name in profile_map:
                conflicted.add(name)

    # Phase 3: Validate dependencies and mark broken ones
    for profile in profiles:
        name = profile.get("name", "")
        if not name or name in ignored:
            continue
            
        dependencies = profile.get("depends_on", [])
        for dep in dependencies:
            if dep in conflicted:
                conflicted.add(name)

    # Phase 4: Build valid profiles list
    valid_profiles: list[str] = []
    for profile in profiles:
        name = profile.get("name", "")
        if not name:
            continue
        valid_profiles.append(name)

    # Return classification results
    return {
        "valid_profiles": valid_profiles,
        "ignored_profiles": list(ignored),
        "conflicted_profiles": list(conflicted),
        "total_valid": len(valid_profiles),
        "total_conflicts": len(conflicted),
    }
