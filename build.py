"""Build a standalone local mod. No launcher, user data or vanilla files are changed here."""

import argparse
import hashlib
import json
import os
from pathlib import Path

from agency import agency_code
from clause import db, parse
from engine import (
    ELIGIBLE,
    ROUTE_GUARD,
    block,
    core,
    daily,
    focus_code,
    science_code,
    seq,
)
from management import construction_code, politics_code, production_code
from panel import panel
from world import world
from world_panel import panel as international_panel

HERE = Path(__file__).resolve().parent
GAME = Path(os.environ["HOI4_GAME"]).expanduser() if os.environ.get("HOI4_GAME") else None
SLUG = "fra_cabinet_1936"
DIST = HERE / "release"
TITLE = "France Cabinet 1936-1944 - 七国史实内政托管"
VERSION = "2.0.0"


def descriptor(external=False):
    return (
        "\n".join(
            [
                f'version="{VERSION}"',
                'tags={ "Gameplay" }',
                f'name="{TITLE}"',
                'supported_version="1.20.*"',
            ]
            + ([f'path="mod/{SLUG}"'] if external else [])
        )
        + "\n"
    )


def build(root=GAME, dest=DIST):
    if root is None:
        raise ValueError(
            "Set HOI4_GAME or pass --game with the Hearts of Iron IV installation directory."
        )
    root = Path(root).expanduser()
    if not (root / "launcher-settings.json").is_file():
        raise ValueError(
            "The game directory must contain launcher-settings.json. Check --game or HOI4_GAME."
        )
    raw = json.loads((root / "launcher-settings.json").read_text(encoding="utf-8-sig"))[
        "rawVersion"
    ]
    if not raw.startswith("1.20."):
        raise ValueError("Review game scripts before rebuilding for " + raw)
    tech, focus, shared = db(root)
    assert len(tech) >= 500 and len(focus) >= 180 and len(shared) >= 1
    tr, fx = focus_code(focus, shared)
    rs, rfx = science_code(tech)
    bt, be = construction_code()
    at, ae, am = agency_code()
    cat, dec, loc, langs = panel()
    files = {
        "descriptor.mod": descriptor(),
        "common/on_actions/fcb_daily.txt": daily(),
        "common/scripted_triggers/fcb_context.txt": seq(
            block("fcb_eligible", ELIGIBLE), block("fcb_route_ok", ROUTE_GUARD), bt, at
        ),
        "common/scripted_triggers/fcb_focus.txt": tr,
        "common/scripted_triggers/fcb_research.txt": rs,
        "common/scripted_effects/fcb_core.txt": core(),
        "common/scripted_effects/fcb_agency.txt": ae,
        "common/dynamic_modifiers/fcb_agency.txt": am,
        "common/scripted_effects/fcb_focus.txt": fx,
        "common/scripted_effects/fcb_research.txt": rfx,
        "common/scripted_effects/fcb_politics.txt": politics_code(),
        "common/scripted_effects/fcb_economy.txt": seq(be, production_code()),
        "common/scripted_localisation/fcb_panel.txt": loc,
        "common/decisions/categories/fcb_category.txt": cat,
        "common/decisions/fcb_controls.txt": dec,
    }
    other, agenda = world(root, tech)
    files.update(other)
    category, controls, selectors, extra = international_panel(agenda, tech)
    files["common/decisions/categories/hcb_category.txt"] = category
    files["common/decisions/hcb_controls.txt"] = controls
    files["common/scripted_localisation/hcb_panel.txt"] = selectors
    files.update(
        {
            f"localisation/{lang}/fcb_l_{lang}.yml": text + extra[lang]
            for lang, text in langs.items()
        }
    )
    hashes = {}
    for name, s in files.items():
        if not name.endswith(".yml"):
            parse(s)
        target = dest / SLUG / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            s.rstrip() + "\n",
            encoding="utf-8-sig" if name.endswith(".yml") else "utf-8",
            newline="\n",
        )
        hashes[name] = hashlib.sha256(target.read_bytes()).hexdigest()
    (dest / (SLUG + ".mod")).write_text(descriptor(True), encoding="utf8", newline="\n")
    unwanted = {
        p.relative_to(dest / SLUG).as_posix() for p in (dest / SLUG).rglob("*") if p.is_file()
    } - set(files)
    if unwanted:
        raise ValueError("Unexpected build outputs: " + str(unwanted))
    return hashes


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--game",
        type=Path,
        default=GAME,
        help="HOI4 1.20 installation directory, defaults to HOI4_GAME",
    )
    a = ap.parse_args()
    try:
        result = build(a.game)
    except (ValueError, FileNotFoundError, KeyError) as exc:
        ap.error(str(exc))
    print("Built", len(result), "internal files + external descriptor under", DIST)
