"""A small ordered Clausewitz reader. Preserve duplicate keys, nested scopes and naked lists."""

import re
from collections import namedtuple
from pathlib import Path


class Node(namedtuple("Node", "key op val")):
    def __str__(self):
        return self.key + " " + self.op + " " + str(self.val)


class Block(list):
    def get(self, k, default=None):
        return next((n.val for n in self if n.key == k), default)

    def all(self, k):
        return [n.val for n in self if n.key == k]

    def walk(self):
        for n in self:
            yield n
            if isinstance(n.val, Block):
                yield from n.val.walk()

    def __str__(self):
        return "{ " + " ".join(map(str, self)) + " }"


def parse(data):
    tokens = re.findall(
        r'#[^\r\n]*|"(?:\\.|[^"\\])*"|[!<>=?]=|[{}<>=]|[^<>=\s"{}#]+', data.lstrip("\ufeff")
    )
    tokens = [w for w in tokens if not w.startswith("#")]
    i = 0

    def gather(nested):
        nonlocal i
        roots = Block()
        while i < len(tokens):
            first = tokens[i]
            i += 1
            if first == "}":
                if not nested:
                    raise ValueError(f"Unexpected end at {tokens[i - 8 : i]}")
                return roots
            if first == "{":
                roots.append(Node("", "", gather(True)))
            elif i < len(tokens) and tokens[i] in ("=", "<", ">", ">=", "<=", "!=", "?=", "=="):
                op = tokens[i]
                v = tokens[i + 1]
                i += 2
                if v == "}":
                    raise ValueError(f"Missing value at {tokens[i - 12 : i]}")
                roots.append(Node(first, op, gather(True) if v == "{" else v))
            else:
                roots.append(Node(first, "", ""))
        if nested:
            raise ValueError("Unclosed block")
        return roots

    return gather(False)


def read(f):
    return parse(Path(f).read_text(encoding="utf-8-sig", errors="replace"))


def db(root):
    tech = {}
    for f in sorted((root / "common/technologies").glob("*.txt")):
        for chunk in read(f).all("technologies"):
            for t in chunk:
                if isinstance(t.val, Block) and (t.val.get("research_cost") or t.val.get("folder")):
                    tech[t.key] = t.val
    tree = read(root / "common/national_focus/france.txt").get("focus_tree")
    focus = {x.get("id"): x for x in tree.all("focus")}
    abda = read(root / "common/national_focus/abdacom_shared_branch.txt")
    shared = [x.get("id") for x in abda.all("joint_focus") + abda.all("shared_focus")]
    return tech, focus, shared


if __name__ == "__main__":
    import sys

    root = Path(sys.argv[1])
    tech, focus, shared = db(root)
    print("techs,focus,abda", len(tech), len(focus), shared)
    for f in ("industry", "infantry", "support", "artillery", "electronic_mechanical_engineering"):
        for t in read(root / ("common/technologies/" + f + ".txt")).get("technologies"):
            if t.key in tech and int(float(t.val.get("start_year", 1936))) <= 1943:
                sources = [
                    k
                    for k, d in tech.items()
                    if any(p.get("leads_to_tech") == t.key for p in d.all("path"))
                ]
                print(
                    t.key,
                    t.val.get("start_year"),
                    t.val.get("research_cost"),
                    ",".join(sources),
                    ",".join(v.key for v in t.val.get("enable_equipments", [])),
                )
    print("non_standard", [x for x in tech if not re.fullmatch(r"[a-zA-Z0-9_]+", x)])
