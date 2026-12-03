"""Loads the data-driven catalog: the lists of trigger/condition/action types
and the starter recipe gallery.

This is the key to the "ever-expanding" promise: adding a new trigger/condition/
action or a new starter recipe is adding a JSON entry here, not writing engine
code (as long as it maps onto a primitive the engine already runs). A GitHub
issue form captures exactly these fields. See docs/DESIGN.md.
"""
import glob
import json
import os

from .config import CATALOG_DIR


def _load(name):
    path = os.path.join(CATALOG_DIR, name)
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return []


def load_catalog():
    """Return the whole catalog the UI needs to render dropdowns + gallery."""
    gallery = []
    for path in sorted(glob.glob(os.path.join(CATALOG_DIR, "recipes", "*.json"))):
        try:
            with open(path) as f:
                gallery.append(json.load(f))
        except Exception:
            continue
    return {
        "triggers": _load("triggers.json"),
        "conditions": _load("conditions.json"),
        "actions": _load("actions.json"),
        "devices": _load("devices.json"),
        "gallery": gallery,
    }
