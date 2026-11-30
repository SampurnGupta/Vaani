"""Pure diff service comparing current medicines against the previous approved visit."""

from __future__ import annotations

from typing import Any


def _med_key(med: dict[str, Any]) -> str:
    return str(med.get("name") or "").strip().lower()


def _med_signature(med: dict[str, Any]) -> tuple[Any, ...]:
    sched = med.get("schedule") or {}
    return (
        str(med.get("strength") or "").strip().lower(),
        str(med.get("dose") or "").strip().lower(),
        bool(sched.get("morning")),
        bool(sched.get("afternoon")),
        bool(sched.get("night")),
        med.get("food"),
        med.get("duration_days"),
    )


def diff_medicines(
    current_meds: list[dict[str, Any]],
    previous_meds: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """Compare current medicines against previous approved visit medicines."""
    prev_map = {_med_key(m): m for m in previous_meds if _med_key(m)}
    curr_map = {_med_key(m): m for m in current_meds if _med_key(m)}

    added: list[dict[str, Any]] = []
    stopped: list[dict[str, Any]] = []
    changed: list[dict[str, Any]] = []
    unchanged: list[dict[str, Any]] = []

    for key, med in curr_map.items():
        if key not in prev_map:
            added.append(med)
        elif _med_signature(med) != _med_signature(prev_map[key]):
            changed.append({"previous": prev_map[key], "current": med})
        else:
            unchanged.append(med)

    for key, prev_med in prev_map.items():
        if key not in curr_map:
            stopped.append(prev_med)

    return {
        "added": added,
        "stopped": stopped,
        "changed": changed,
        "unchanged": unchanged,
    }
