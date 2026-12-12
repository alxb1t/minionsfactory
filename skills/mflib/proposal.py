r"""Read and write the frontmatter of a `proposal.md`.

e.g. "---\nbump: minor\nafter: [0047-x]\n---\n" → {"bump": "minor", "after": "[0047-x]"}
Why: 0184-plan-files design D1, D3.
"""

import re

KEYS = ("after", "beside", "debt")
LINES = re.compile(r"\r?\n")
BUMP = re.compile(r"^bump:.*\n", re.MULTILINE)


def front(text: str) -> dict[str, str]:
    r"""Return the keys of the leading `---` block, both sides stripped.

    The block opens on line 1 and ends at the first line that is `---` once stripped.
    e.g. "---\nbump: minor\n---\n" → {"bump": "minor"}; "bump: minor\n" → {}
    """
    lines = LINES.split(text)
    keys: dict[str, str] = {}
    for line in lines[1:] if lines[:1] == ["---"] else []:
        if line.strip() == "---":
            break
        key, colon, value = line.partition(":")
        if colon:
            keys[key.strip()] = value.strip()
    return keys


def items(value: str) -> tuple[str, ...]:
    """Return a list value's items: `[a, b]`, or one bare value, each stripped.

    e.g. "['0047-x', `0048-y`]" → ("0047-x", "0048-y"); "0047-x" → ("0047-x",)
    """
    listed = value[1:-1].split(",") if value[:1] + value[-1:] == "[]" else [value]
    return tuple(item for raw in listed if (item := raw.strip(" `'\"")))


def named(text: str, key: str) -> tuple[str, ...]:
    """Return the items of the block's `key`, none where it has no such key."""
    return items(front(text).get(key, ""))


def paid(keys: dict[str, str]) -> tuple[str, ...]:
    """Return the card ids of `debt`, of `backlog` where `debt` is absent."""
    return items(keys["debt"] if "debt" in keys else keys.get("backlog", ""))


def lines(bump: str, lists: dict[str, list[str]]) -> list[str]:
    """Return the scaffold's block, `---` to `---`; a key with no ids is left out.

    e.g. ("minor", {"after": ["a"]}) → ["---", "bump: minor", "after: [a]", "---"]
    """
    listed = [f"{key}: [{', '.join(lists[key])}]" for key in KEYS if lists.get(key)]
    return ["---", f"bump: {bump}", *listed, "---"]


def versioned(text: str, version: str) -> str | None:
    r"""Return the text with `version:` below its first `bump:` line, else None.

    e.g. "bump: minor\n" and "v0.5" → "bump: minor\nversion: v0.5\n"
    """
    done, found = BUMP.subn(
        lambda bump: f"{bump[0]}version: {version}\n", text, count=1
    )
    return done if found else None
