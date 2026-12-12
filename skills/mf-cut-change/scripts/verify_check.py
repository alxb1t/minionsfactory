# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Run each search a `tasks.md`'s checks name at HEAD, and halt on a check out of shape.

    verify_check.py <tasks.md>

Why: 0066-plan-halts design D1.
"""

import argparse
import os
import re
import runpy
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any, NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mflib.git
import mflib.halts

TIMEOUT_SECONDS = 60
PLAN_CHECK = (
    Path(__file__).resolve().parents[2] / "mf-converge" / "scripts" / "plan_check.py"
)
PLAN = runpy.run_path(str(PLAN_CHECK))
SPAN, Unparsed, commands, tokens = (
    PLAN["SPAN"],
    PLAN["Unparsed"],
    PLAN["commands"],
    PLAN["tokens"],
)
OUTPUT_END, OUTPUT_VERBS, reads = (
    PLAN["OUTPUT_END"],
    PLAN["OUTPUT_VERBS"],
    PLAN["reads"],
)
CUT_PRE = Path(__file__).resolve().parent / "cut_pre.py"
PRE = runpy.run_path(str(CUT_PRE))
SUBTASK = re.compile(r"- \[[ x]\] (\d+\.\d+\b.*)$")
VARIABLE = re.compile(r"\$\{?[A-Za-z_]")
ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
MATCH = re.compile(r"(.+?):(\d+):(.*)")
LINE_NUMBER = re.compile(r"[^:\s]+:\d+(?:-\d+)?")
PHRASE = re.compile(r"[^\W\d_]+(?: [^\W\d_]+){2,}")
RANGE = re.compile(r"(?:origin/)?(.+?)\.\.\.?(?:HEAD)?")
CLAUSE = re.compile(r",\s*(?:and|or)\b")
ABBREVIATION = re.compile(r"\b(?:e\.g|i\.e)\.")
LOOPS = {"for", "while", "until"}
OPERATOR = set("();<>|&")
# Flags that hide the matching lines; the search prints them.
HIDING = set("clqh")
HIDING_LONG = {
    "--count",
    "--files-with-matches",
    "--quiet",
    "--silent",
    "--no-filename",
}
# The options a search runs with; `e`, last in its word, takes the next as a pattern.
SHORT = HIDING | set("eEFGHinorRsvwx")
LONG = HIDING_LONG | {
    "--basic-regexp",
    "--extended-regexp",
    "--fixed-strings",
    "--ignore-case",
    "--invert-match",
    "--line-number",
    "--line-regexp",
    "--only-matching",
    "--recursive",
    "--word-regexp",
}


class Stop(Exception):
    """End the check with `code`; the message is what it prints."""

    def __init__(self, code: int, message: str) -> None:
        """Keep the exit code beside the message."""
        super().__init__(message)
        self.code = code


class Search(NamedTuple):
    """The argv that prints a search's lines, and what it would read.

    `refused` is each option not run, `paths` each file, `revision` the operand git may
    read as one, `patterns` each pattern, `form` the form a count on it breaks, or "".
    """

    argv: list[str]
    refused: list[str]
    paths: list[str]
    revision: str | None
    patterns: list[str]
    form: str


def _spawn(
    argv: list[str], what: str, cwd: Path, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[bytes]:
    """Return a finished process; a missing program or a timeout stops with exit 2."""
    try:
        return subprocess.run(
            argv, cwd=cwd, env=env, capture_output=True, timeout=TIMEOUT_SECONDS
        )
    except FileNotFoundError:
        raise Stop(2, f"verify: cannot check — {argv[0]} is missing") from None
    except subprocess.TimeoutExpired:
        raise Stop(2, f"verify: cannot check — {what} timed out") from None


def _ran(
    args: list[str], env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Return a finished git command run here; a missing git or a timeout stops."""
    try:
        return mflib.git.run(Path.cwd(), *args, env=env, timeout=TIMEOUT_SECONDS)
    except mflib.git.Unavailable as error:
        raise Stop(2, f"verify: cannot check — {error}") from None


def _git(argv: list[str], what: str, env: dict[str, str] | None = None) -> str:
    """Return a git command's stdout, run here; a failure stops with exit 2."""
    done = _ran(argv, env)
    if done.returncode != 0:
        first = done.stderr.strip().partition("\n")[0]
        raise Stop(2, f"verify: cannot check — {what} failed: {first}")
    return done.stdout


def subtasks(tasks: str) -> list[list[str]]:
    """Return each sub-task's lines, stripped: its first, then each wrapped line."""
    found: list[list[str]] = []
    wrapped = False
    for line in tasks.splitlines():
        if match := SUBTASK.match(line):
            found.append([match[1]])
            wrapped = True
        elif wrapped and line[:1] in (" ", "\t") and line.strip():
            found[-1].append(line.strip())
        else:
            wrapped = False
    return found


def masked(command: str, kinds: str = "'\"") -> str:
    """Return `command`, each escaped character and each in a `kinds` quote `_`.

    A shell reads no `$` or operator there, and the words keep their bounds.
    e.g. `a '$x|' "$y"`, "'" → `a _____ "$y"`
    """
    out, quote, escaped = list(command), "", False
    for i, char in enumerate(command):
        if escaped or (quote != "'" and char == "\\"):
            escaped, out[i] = not escaped, "_"
            continue
        inside = quote or (char if char in "'\"" else "")
        if inside and inside in kinds:
            out[i] = "_"
        if not quote and char in "'\"":
            quote = char
        elif char == quote:
            quote = ""
    return "".join(out)


def breaks(command: str, shell: list[str]) -> list[str]:
    """Return how a command breaks `I19`'s one plain command; none when it holds.

    `shell` is the command's words as a shell reads them, quoted text masked.
    """
    expands = masked(command, "'")
    found = ["`$(…)`"] if "$(" in expands else []
    found += ["a backtick"] if "`" in command else []
    starts = [
        word
        for i, word in enumerate(shell)
        if i == 0 or set(shell[i - 1]) <= OPERATOR or shell[i - 1] in ("do", "then")
    ]
    if VARIABLE.search(expands) or any(ASSIGNMENT.match(word) for word in starts):
        found.append("a shell variable")
    found += ["a loop"] if LOOPS & set(starts) else []
    found += ["`cd`"] if "cd" in starts else []
    return found


def runs_gate(words: list[str], shell: list[str]) -> bool:
    """Return whether a `make` that starts a command runs the target `gate`.

    `words` have no quotes, `shell` has them masked; a dry run (`-n`) runs none.
    e.g. ["grep", "x", ";", "make", "-j4", "gate"], the same → True
    """
    for i, word in enumerate(words):
        before = shell[i - 1] if i else ";"
        rest = plain(words[i + 1 :], shell[i + 1 :])
        starts = set(before) <= OPERATOR or before in ("do", "then")
        dry = any(
            w in ("--dry-run", "--just-print", "--recon")
            or re.fullmatch(r"-[A-Za-z]*n[A-Za-z]*", w)
            for w in rest
        )
        if word == "make" and starts and "gate" in rest and not dry:
            return True
    return False


def plain(words: list[str], shell: list[str]) -> list[str]:
    """Return the words before the first operator a shell reads, a quoted one not.

    e.g. ["grep", "|", "a", ">", "o"], ["grep", "___", "a", ">", "o"]
    → ["grep", "|", "a"]
    """
    ends = [i for i, word in enumerate(shell) if set(word) <= OPERATOR]
    return words[: (ends or [len(words)])[0]]


def count_form(git: bool, counted: bool, recursive: bool, paths: list[str]) -> str:
    """Return the form a stated count breaks, empty when `grep -c` over one file fits.

    e.g. `grep -c x a b` → "grep -c over more than one file"
    """
    if git:
        return "git grep"
    if not counted:
        return "grep with no -c or --count"
    if recursive:
        return "grep -c with -r or -R"
    return "grep -c over more than one file" if len(paths) > 1 else ""


def search(words: list[str]) -> Search | None:
    """Return how a search's plain words run, printing its lines; None for no search.

    e.g. ["grep", "-c", "x", "a"] → argv ["grep", "-H", "-n", "x", "a"], paths ["a"]
    """
    if words[:1] == ["grep"]:
        head, rest = ["grep", "-H", "-n"], words[1:]
    elif words[:2] == ["git", "grep"]:
        head, rest = ["git", "grep", "--no-color", "-n"], words[2:]
    else:
        return None
    kept: list[str] = []
    refused: list[str] = []
    operands: list[str] = []
    given: list[str] = []
    tail: list[str] = []
    pattern = value = counted = recursive = False
    for i, word in enumerate(rest):
        if value or not word.startswith("-"):
            operands += [] if value else [word]
            given += [word] if value else []
            kept.append(word)
            value = False
        elif word == "--":
            tail = rest[i:]
            break
        elif word in LONG:
            counted |= word == "--count"
            recursive |= word == "--recursive"
            kept += [] if word in HIDING_LONG else [word]
        elif re.fullmatch(r"-(?:[A-Za-df-z]+e?|e)", word) and set(word[1:]) <= SHORT:
            # `e` ends its word, so a pattern attached to it is refused, never read.
            value = word.endswith("e")
            pattern = pattern or value
            counted |= "c" in word
            recursive |= bool({"r", "R"} & set(word))
            flags = "".join(flag for flag in word[1:] if flag not in HIDING)
            kept += [f"-{flags}"] if flags else []
        else:
            refused.append(word)
    after = operands[0 if pattern else 1 :]
    revision = after[0] if head[0] == "git" and after else None
    paths = (operands + tail[1:])[0 if pattern else 1 :]
    form = count_form(head[0] == "git", counted, recursive, paths)
    patterns = given if pattern else operands[:1]
    return Search(head + kept + tail, refused, paths, revision, patterns, form)


class Head:
    """HEAD's tree, exported and indexed on first use, in a scratch directory."""

    def __init__(self, scratch: Path) -> None:
        """Keep the scratch directory; export nothing yet."""
        self.scratch = scratch
        self.tree: Path | None = None
        self.env: dict[str, str] | None = None

    def run(self, query: Search) -> list[str]:
        """Return a search's output lines, run over HEAD: stdout, then stderr.

        A `git grep` reads HEAD's index, or the revision it names. One git refuses,
        a revision it cannot read among them, raises `Unparsed`: it searched nothing.
        """
        argv = query.argv
        if argv[0] == "grep":
            found = _spawn(argv, "grep", self.export())
            out = found.stdout.decode(errors="replace")
            err = found.stderr.decode(errors="replace").splitlines()
        else:
            if query.revision is not None and self.resolves(query.revision):
                done = _ran(argv[1:])
            else:
                done = _ran([*argv[1:2], "--cached", *argv[2:]], self.index())
            out, err = done.stdout, done.stderr.splitlines()
            if done.returncode > 1:
                raise Unparsed(f"git grep failed: {(err or ['no message'])[0]}")
        return out.splitlines() + err

    def resolves(self, word: str) -> bool:
        """Return whether git reads `word` as a revision, as `git grep` does."""
        return _ran(["rev-parse", "--verify", "--quiet", word]).returncode == 0

    def outside(self, path: str, git: bool) -> bool:
        """Return whether a search's path is absolute, climbs, or leaves HEAD's tree.

        `git` marks a `git grep`'s path: git refuses one out of the tree, so no export
        runs. Why: 0074-lighter-cut design D6.
        """
        if PurePosixPath(path).is_absolute() or ".." in PurePosixPath(path).parts:
            return True
        if git:
            return False
        tree = self.export().resolve()
        return not (tree / path).resolve().is_relative_to(tree)

    def export(self) -> Path:
        """Return HEAD's tree, written out once; a link out of it raises `Unparsed`."""
        if self.tree is None:
            archive = self.scratch / "tree.tar"
            _git(["archive", "--format=tar", "-o", str(archive), "HEAD"], "git archive")
            self.tree = self.scratch / "tree"
            with tarfile.open(archive) as tar:
                try:
                    tar.extractall(self.tree, filter="data")
                except tarfile.TarError as error:
                    raise Unparsed(
                        f"HEAD's tree holds a link out of it: {error}"
                    ) from None
        return self.tree

    def index(self) -> dict[str, str]:
        """Return the environment of an index holding HEAD, read once."""
        if self.env is None:
            self.env = {**os.environ, "GIT_INDEX_FILE": str(self.scratch / "index")}
            _git(["read-tree", "HEAD"], "git read-tree", self.env)
        return self.env


def ranged(word: str) -> bool:
    """Return whether `word` is `<default>..HEAD` or `<default>...HEAD`, `HEAD` or not.

    e.g. `origin/main...HEAD` and `main..` → True where main is the default branch
    """
    match = RANGE.fullmatch(word)
    if match is None:
        return False
    try:
        return bool(match[1] == PRE["default_branch"]())
    except PRE["Stop"] as stop:
        raise Stop(2, f"verify: cannot check — {stop}") from None


def unplain(words: list[str], query: Search | None) -> list[str]:
    """Return a plain check's forms that go stale: a line number, a phrase, a range.

    e.g. ["git", "diff", "main..HEAD"] → ["a range: main..HEAD"]; a pattern is no line
    number, as `localhost:8080` searched for.
    """
    patterns = query.patterns if query else []
    return (
        [
            f"a line number: {word}"
            for word in words
            if word not in patterns and LINE_NUMBER.fullmatch(word)
        ]
        + [
            f"a prose phrase: {pattern}"
            for pattern in patterns
            if PHRASE.fullmatch(pattern.removeprefix("^").removesuffix("$"))
        ]
        + [
            f"a range: {word}"
            for word in words
            if word not in patterns and ranged(word)
        ]
    )


def after_verb(verify: str) -> list[str]:
    """Return each command span after an earlier command and an output verb, one clause.

    A `, and` or `, or` opens a clause only when an output verb follows the span, and
    `e.g.` or `i.e.` ends no sentence. e.g. "`a` prints one line and `b`" → ["`b`"]
    """
    found: list[str] = []
    end: int | None = None
    for match, output in reads(verify):
        if output:
            continue
        gap = "" if end is None else SPAN.sub(" ", verify[end : match.start()])
        after = verify[match.end() :].split()
        clause = CLAUSE.search(gap) and after[:1] and after[0] in OUTPUT_VERBS
        if (
            any(word in OUTPUT_VERBS for word in gap.split())
            and not OUTPUT_END.search(ABBREVIATION.sub("", gap))
            and not clause
        ):
            found.append(match[0])
        end = match.end()
    return found


def check_command(
    subtask: str,
    command: Any,  # noqa: ANN401
    head: Head,
    halt: bool,
) -> bool:
    """Print a command's breaks, else its search's matches; return whether it broke.

    A `**HALT CHECK**` (`halt`) checks the state before the edits: no stale form.
    """
    words, shell = tokens(command.text), tokens(masked(command.text))
    found = breaks(command.text, shell)
    found += ["`make gate`"] if runs_gate(words, shell) else []
    if found:
        print(f"{subtask}: I19 — {' · '.join(found)}: `{command.text}`")
        return True
    query = search(plain(words, shell))
    if not halt and (found := unplain(words, query)):
        print(f"{subtask}: I19 — {' · '.join(found)}: `{command.text}`")
        return True
    if query is None:
        return False
    if command.count is not None and query.form:
        print(f"{subtask}: I19 — a count on {query.form}: `{command.text}`")
        return True
    if query.refused:
        refused = " · ".join(query.refused)
        print(
            f"{subtask}: I19 — an option the search does not run: {refused}: "
            f"`{command.text}`"
        )
        return True
    git = query.argv[0] == "git"
    if outside := [path for path in query.paths if head.outside(path, git)]:
        print(
            f"{subtask}: I19 — a path outside the repository: {' · '.join(outside)}: "
            f"`{command.text}`"
        )
        return True
    matches = 0
    for found in head.run(query):
        line = found
        if match := MATCH.fullmatch(found):
            matches += 1
            line = f"{match[1]}:{match[2]}: {match[3]}"
        print(f"{subtask}: {line}")
    if command.count is not None and matches > command.count:
        print(
            f"{subtask}: I19 — an exact count `{command.count}` beside {matches} "
            f"matches: `{command.text}`"
        )
        return True
    return False


def check(tasks: str, head: Head) -> list[str]:
    """Return the sub-tasks whose checks break `I19`; print what each search finds."""
    broken: list[str] = []
    for lines in subtasks(tasks):
        text = " ".join(lines)
        name = lines[0].split()[0]
        # A task may name `Verify:` in a span; the check's marker stands outside one.
        masked = SPAN.sub(lambda span: " " * len(span[0]), text)
        if (at := masked.find("Verify:")) < 0:
            continue
        verify = text[at + len("Verify:") :]
        halt = "**HALT CHECK**" in text
        try:
            late = after_verb(verify)
            for span in late:
                print(f"{name}: I19 — a command after an output verb: {span}")
            hits = [
                check_command(name, command, head, halt)
                for command in ([] if late else commands(verify))
            ]
        except Unparsed as error:
            raise Stop(2, f"verify: cannot check — {name}: {error}") from None
        if late or any(hits):
            broken.append(name)
    return broken


def main(argv: list[str] | None = None) -> int:
    """Check a `tasks.md` from the repository root; return the exit code."""
    parser = argparse.ArgumentParser(
        description="Run a tasks.md's searches at HEAD and check I19's shape."
    )
    parser.add_argument("tasks", type=Path, help="the change's tasks.md")
    path = parser.parse_args(argv).tasks
    try:
        try:
            tasks = path.read_text()
        except OSError as error:
            raise Stop(2, f"verify: cannot check — {path}: {error.strerror}") from None
        with tempfile.TemporaryDirectory() as scratch:
            broken = check(tasks, Head(Path(scratch)))
    except Stop as stop:
        print(stop)
        return stop.code
    if broken:
        print(mflib.halts.verify_halt(f"I19: {', '.join(broken)}"))
        return 1
    print("verify: every check is one plain command")
    return 0


if __name__ == "__main__":
    sys.exit(main())
