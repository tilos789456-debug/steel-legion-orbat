"""Seed the Steel Legion ORBAT with the current force structure.

Run this script whenever you want to reset the database to the curated
Steel Legion structure. It rebuilds the `units` table and ensures required
roles and ranks (including 2nd Lieutenant) exist so the admin UI works out
of the box.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "orbat.db"

GROUP_COMMAND = "Command"
GROUP_SUPPORT = "Command Support"
GROUP_SPEARHEAD = "1 AIR Troop \"Spearhead\""
GROUP_WARLORD = "1 Mobility Troop \"Warlord\""
GROUP_INTEL = "Intelligence (JULIET)"
GROUP_AIR = "Helicopters (AVALANCHE)"

NOW = datetime.now(UTC).isoformat()


def slot(
    role: str,
    status: str,
    group: str,
    *,
    name: Optional[str] = None,
    rank: Optional[str] = None,
    callsign: Optional[str] = None,
    note: Optional[str] = None,
    extra_tags: Optional[Iterable[str]] = None,
    children: Optional[List[Dict]] = None,
) -> Dict:
    """Create a node description for insertion."""

    default_names = {
        "OPEN": "Open Position",
        "CLOSED": "Closed Position",
        "PENDING": "Pending Assignment",
        "STRUCTURE": role,
    }
    display_name = name or default_names.get(status, role)

    tags: List[str] = []
    if extra_tags:
        tags.extend(extra_tags)
    if status == "STRUCTURE":
        tags.append("Structure Node")
    elif status:
        tags.append(f"Status: {status}")
    if callsign:
        tags.append(f"Callsign: {callsign}")

    return {
        "name": display_name,
        "role": role,
        "status": status,
        "group_name": group,
        "rank": rank,
        "tags": tags,
        "profile": note,
        "children": children or [],
    }


def build_structure() -> Dict:
    """Return the hierarchical structure for the organisation."""

    squad_weasel = slot(
        "Squad",
        "STRUCTURE",
        GROUP_SPEARHEAD,
        name="1 Squad \"Weasel\"",
        children=[
            slot("Squad Leader", "FILLED", GROUP_SPEARHEAD, name="D. Fiddler", rank="Staff Sergeant"),
            slot("Assaulter (2IC)", "OPEN", GROUP_SPEARHEAD),
            slot("Assaulter", "OPEN", GROUP_SPEARHEAD),
            slot("Assaulter", "FILLED", GROUP_SPEARHEAD, name="I. Gergo"),
            slot("Assaulter", "FILLED", GROUP_SPEARHEAD, name="Mike"),
            slot("Breacher", "FILLED", GROUP_SPEARHEAD, name="S. John"),
            slot("Assaulter", "FILLED", GROUP_SPEARHEAD, name="R. Frank"),
            slot("Medic", "FILLED", GROUP_SPEARHEAD, name="Koko"),
        ],
    )

    squad_claymore = slot(
        "Squad",
        "STRUCTURE",
        GROUP_SPEARHEAD,
        name="2 Squad \"Claymore\"",
        children=[
            slot("Squad Leader", "FILLED", GROUP_SPEARHEAD, name="Martin", rank="Staff Sergeant"),
            slot("Assaulter (2IC)", "FILLED", GROUP_SPEARHEAD, name="A. Wikto", rank="Corporal"),
            slot(
                "Assaulter",
                "PENDING",
                GROUP_SPEARHEAD,
                name="Clark",
                note="Awaiting availability (\"whenever he comes\")",
            ),
            slot("Grenadier", "FILLED", GROUP_SPEARHEAD, name="A. Shadow"),
            slot("Assaulter", "FILLED", GROUP_SPEARHEAD, name="P. Mason"),
            slot("Assaulter", "FILLED", GROUP_SPEARHEAD, name="Oskar"),
            slot("Assaulter", "FILLED", GROUP_SPEARHEAD, name="Vix"),
            slot("Medic", "FILLED", GROUP_SPEARHEAD, name="Petrakis"),
        ],
    )

    squad_specter = slot(
        "Squad",
        "STRUCTURE",
        GROUP_SPEARHEAD,
        name="3 Squad \"Specter\"",
        children=[
            slot("Squad Leader", "FILLED", GROUP_SPEARHEAD, name="F. George", rank="Staff Sergeant"),
            slot("Assaulter (2IC)", "FILLED", GROUP_SPEARHEAD),
            slot("Assaulter", "FILLED", GROUP_SPEARHEAD, name="L. Brown"),
            slot("Marksman", "FILLED", GROUP_SPEARHEAD, name="D. Hunter"),
            slot("Assaulter", "FILLED", GROUP_SPEARHEAD, name="G. West"),
            slot("Assaulter", "OPEN", GROUP_SPEARHEAD),
            slot("Assaulter", "FILLED", GROUP_SPEARHEAD, name="Orion"),
            slot("Medic", "FILLED", GROUP_SPEARHEAD, name="P. Parker"),
        ],
    )

    squad_four = slot(
        "Squad",
        "STRUCTURE",
        GROUP_SPEARHEAD,
        name="4 Squad",
        children=[
            slot("Squad Leader", "OPEN", GROUP_SPEARHEAD),
            slot("Assaulter", "OPEN", GROUP_SPEARHEAD),
            slot("Assaulter", "OPEN", GROUP_SPEARHEAD),
            slot("Assaulter", "OPEN", GROUP_SPEARHEAD),
            slot("Assaulter", "OPEN", GROUP_SPEARHEAD),
            slot("Assaulter", "OPEN", GROUP_SPEARHEAD),
            slot("Assaulter", "OPEN", GROUP_SPEARHEAD),
            slot("Assaulter", "OPEN", GROUP_SPEARHEAD),
        ],
    )

    spearhead = slot(
        "Troop",
        "STRUCTURE",
        GROUP_SPEARHEAD,
        name=GROUP_SPEARHEAD,
        children=[
            slot(
                "Troop Commander",
                "FILLED",
                GROUP_SPEARHEAD,
                name="W. James",
                rank="2nd Lieutenant",
                children=[
                    slot(
                        "Troop Sergeant",
                        "FILLED",
                        GROUP_SPEARHEAD,
                        name="T. Watson",
                        rank="Sergeant",
                        children=[
                            slot("Joint Terminal Air Controller", "OPEN", GROUP_SPEARHEAD),
                            squad_weasel,
                            squad_claymore,
                            squad_specter,
                            squad_four,
                        ],
                    )
                ],
            ),
        ],
    )

    squad_surge = slot(
        "Squad",
        "STRUCTURE",
        GROUP_WARLORD,
        name="4 Squad \"Surge\"",
        children=[
            slot("Senior Engineer", "CLOSED", GROUP_WARLORD),
            slot("Senior Assault Engineer", "CLOSED", GROUP_WARLORD),
            slot("Assaulter Engineer", "CLOSED", GROUP_WARLORD),
            slot("Assaulter Engineer", "CLOSED", GROUP_WARLORD),
            slot("Demolitions", "CLOSED", GROUP_WARLORD),
            slot("Assaulter (Marksman)", "CLOSED", GROUP_WARLORD),
            slot("Assaulter Engineer", "CLOSED", GROUP_WARLORD),
            slot("Medic", "CLOSED", GROUP_WARLORD),
        ],
    )

    team_two = slot(
        "Team",
        "STRUCTURE",
        GROUP_WARLORD,
        name="2 Team",
        children=[
            slot("Senior Engineer", "CLOSED", GROUP_WARLORD),
            slot("Senior Assault Engineer", "CLOSED", GROUP_WARLORD),
            slot("Assaulter Engineer", "CLOSED", GROUP_WARLORD),
            slot("Assaulter Engineer", "CLOSED", GROUP_WARLORD),
            slot("Demolitions", "CLOSED", GROUP_WARLORD),
            slot("Assaulter (Marksman)", "CLOSED", GROUP_WARLORD),
            slot("Assaulter", "CLOSED", GROUP_WARLORD),
            slot("Medic", "CLOSED", GROUP_WARLORD),
        ],
    )

    team_three = slot(
        "Team",
        "STRUCTURE",
        GROUP_WARLORD,
        name="3 Team",
        children=[
            slot("Senior Engineer", "CLOSED", GROUP_WARLORD),
            slot("Senior Assault Engineer", "CLOSED", GROUP_WARLORD),
            slot("Assaulter Engineer", "CLOSED", GROUP_WARLORD),
            slot("Assaulter Engineer", "CLOSED", GROUP_WARLORD),
            slot("Demolitions", "CLOSED", GROUP_WARLORD),
            slot("Assaulter (Marksman)", "CLOSED", GROUP_WARLORD),
            slot("Assaulter", "CLOSED", GROUP_WARLORD),
            slot("Medic", "CLOSED", GROUP_WARLORD),
        ],
    )

    team_bison = slot(
        "Team",
        "STRUCTURE",
        GROUP_WARLORD,
        name="4 Team \"Bison\"",
        children=[
            slot("Vehicle Crew Leader", "FILLED", GROUP_WARLORD, name="V. Mate"),
            slot("Crew Medic", "FILLED", GROUP_WARLORD, name="Bali"),
            slot("Crew", "FILLED", GROUP_WARLORD, name="Jezus"),
            slot("Crew", "FILLED", GROUP_WARLORD, name="I. Yuri"),
            slot("Crew", "FILLED", GROUP_WARLORD, name="B. Adam"),
            slot("Crew", "OPEN", GROUP_WARLORD),
        ],
    )

    warlord = slot(
        "Troop",
        "STRUCTURE",
        GROUP_WARLORD,
        name=GROUP_WARLORD,
        children=[
            slot(
                "Troop Commander",
                "CLOSED",
                GROUP_WARLORD,
                children=[
                    slot(
                        "Troop Sergeant",
                        "CLOSED",
                        GROUP_WARLORD,
                        children=[
                            squad_surge,
                            team_two,
                            team_three,
                            team_bison,
                        ],
                    )
                ],
            ),
            slot("Troop Specialist", "CLOSED", GROUP_WARLORD),
            slot("Joint Terminal Air Controller", "CLOSED", GROUP_WARLORD),
        ],
    )

    intelligence = slot(
        "Intelligence Wing",
        "STRUCTURE",
        GROUP_INTEL,
        name=GROUP_INTEL,
        children=[
            slot("StoryTeller", "FILLED", GROUP_INTEL, name="Faded", callsign="Avalanche-1"),
            slot("Intelligence Officer", "OPEN", GROUP_INTEL, callsign="Avalanche-2"),
            slot("Intelligence Officer", "OPEN", GROUP_INTEL, callsign="Avalanche-3"),
            slot("Intelligence Officer", "OPEN", GROUP_INTEL, callsign="Avalanche-4"),
        ],
    )

    aviation = slot(
        "Aviation",
        "STRUCTURE",
        GROUP_AIR,
        name=GROUP_AIR,
        children=[
            slot("Pilot", "FILLED", GROUP_AIR, name="G. Ankle", callsign="Eagle-1"),
            slot("Co-Pilot", "FILLED", GROUP_AIR, name="Fuentes", callsign="Eagle-2"),
        ],
    )

    head_admin = slot(
        "Head Admin",
        "FILLED",
        GROUP_SUPPORT,
        name="Ankie",
        rank="Warrant Officer",
    )

    head_zeus = slot(
        "Head of Zeuses",
        "FILLED",
        GROUP_SUPPORT,
        name="Faded",
        rank="Warrant Officer",
        children=[intelligence],
    )

    head_of_unit = slot(
        "Head of Unit",
        "FILLED",
        GROUP_COMMAND,
        name="James",
        rank="Captain",
        children=[
            head_admin,
            head_zeus,
            spearhead,
            warlord,
            aviation,
        ],
    )

    command_chain = slot(
        "Command Structure",
        "STRUCTURE",
        GROUP_COMMAND,
        name="Steel Legion CoC",
        children=[head_of_unit],
    )

    root = slot(
        "PMC Command",
        "STRUCTURE",
        GROUP_COMMAND,
        name="Steel Legion PMC",
        extra_tags=["FLAG: LOGO"],
        children=[command_chain],
    )
    return root


RANK_PRECEDENCE = {
    "Colonel": 110,
    "Major": 100,
    "Captain": 90,
    "2nd Lieutenant": 80,
    "Warrant Officer": 75,
    "Staff Sergeant": 60,
    "Sergeant": 55,
    "Corporal": 50,
    "Specialist": 40,
}


def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found at {DB_PATH}")

    structure = build_structure()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    roles: set[str] = set()
    ranks: set[str] = set()

    def insert_node(node: Dict, parent_id: Optional[int] = None) -> int:
        role = node.get("role")
        status = node.get("status")
        rank = node.get("rank")
        tags = node.get("tags", [])
        profile = node.get("profile")
        group_name = node.get("group_name")
        name = node.get("name") or role

        if role:
            roles.add(role)
        if rank:
            ranks.add(rank)

        placed_at = NOW if status == "FILLED" else None
        specialisations = ", ".join(tags)

        cur.execute(
            """
            INSERT INTO units (name, role, parent_id, group_name, placed_at, rank, specialisations, profile)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (name, role, parent_id, group_name, placed_at, rank, specialisations, profile),
        )
        node_id = cur.lastrowid
        for child in node.get("children", []):
            insert_node(child, node_id)
        return node_id

    # Reset existing data
    cur.execute("DELETE FROM member_trainings")
    cur.execute("DELETE FROM units")

    insert_node(structure)

    for role in sorted(r for r in roles if r):
        cur.execute(
            "INSERT OR IGNORE INTO roles (name, description) VALUES (?, ?)",
            (role, "Seeded role"),
        )

    for rank in sorted(r for r in ranks if r):
        precedence = RANK_PRECEDENCE.get(rank, 10)
        cur.execute(
            "INSERT OR IGNORE INTO ranks (name, precedence) VALUES (?, ?)",
            (rank, precedence),
        )

    conn.commit()
    conn.close()
    print("ORBAT seeded successfully.")


if __name__ == "__main__":
    main()
