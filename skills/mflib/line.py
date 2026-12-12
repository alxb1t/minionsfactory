"""Hold the line's own words: its stations, roles, executors, bumps, ratings and halts.

It also holds the change-id patterns and the remote call's settings, and loads nothing
of the home. Why: 0174-names design D1.
"""

import re
import types

STATIONS = (
    "build",
    "converge",
    "integrate",
    "release",
    "rescue",
    "cut",
    "supervise",
)
"""The stations of the line, in the order the metrics reader lists them."""

CONDUCTOR_STATIONS = ("build", "converge", "integrate", "release")
"""The stations the conductor runs a version through."""

BRIEF_STATIONS = ("build", "converge", "release", "cut")
"""The stations a brief's models line names."""

METRIC_STATIONS = (
    "build",
    "converge",
    "integrate",
    "release",
    "rescue",
    "supervise",
)
"""The stations the run metrics count."""

MAILBOX_CHECKERS = (
    "converge-conformance",
    "converge-adversarial",
    "converge-shadow-conformance",
    "converge-shadow-adversarial",
)
"""The checkers an older converge's mailbox started, each a station of its own."""

ROLES = ("conformance", "adversarial")
"""The two roles of a converge check."""

PREFIXES = types.MappingProxyType({"conformance": "R", "adversarial": "S"})
"""Each role's card-id prefix."""

ROLE_OF = types.MappingProxyType({prefix: role for role, prefix in PREFIXES.items()})
"""Each card-id prefix's role, the inverse of `PREFIXES`."""

EXECUTORS = ("claude", "codex")
"""The executors a worker runs on."""

BUMPS = ("minor", "patch")
"""The bump kinds a version takes."""

RATINGS = ("hard", "moderate")
"""The ratings a phase carries."""

HALTS = ("integrating", "released", "human", "converge-halted")
"""The stages a halted version stops at."""

NEEDS_YOU = ("human", "integrating", "released")
"""The halt stages that wait for a person, in the viewer's order."""

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
"""The pattern of a change id's name."""

CHANGE_ID = re.compile(rf"(\d+)-({SLUG.pattern})")
"""The pattern of a change id: a number, a dash and a slug."""

GIT_TIMEOUT = 60
"""The seconds a git call may run unless its caller passes more."""

SSH_COMMAND = "ssh -o ConnectTimeout=15 -o BatchMode=yes"
"""The ssh command a remote git call runs by default."""
