#!/usr/bin/env python3
"""Looks for backdoors in Roblox models before you put them in your game.

    python model_check.py model.rbxmx
    python model_check.py my-project/          a folder of .lua, .luau, .rbxmx and .rbxlx files

In Studio: right-click the model, Save to File, and choose the type .rbxmx.
Nothing is run and nothing is sent. The scripts are only read.
"""
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

SCRIPTS = {"Script", "LocalScript", "ModuleScript"}
HIGH, LOOK = "DANGER", "LOOK"

# (level, title, pattern, why). They are searched in the code, without comments and with the content of texts removed.
CODE_RULES = [
    (HIGH, "Loads code from somebody else", r"\brequire\s*\(\s*(?:0x[\da-f_]+|\d[\d_]*)",
     "The number is a module on Roblox. Its owner can change it at any time, and it runs in your game with every right."),
    (HIGH, "Runs a text as code", r"\bloadstring\b",
     "The code can come from anywhere, even from the internet. A normal model never needs it."),
    (HIGH, "Plays with the environment", r"\b[gs]etfenv\b",
     "Mostly used to hide which functions are called. A few old modules use it honestly."),
    (HIGH, "Builds code from pieces", r"\bstring\s*\.\s*char\s*\(\s*\d+\s*(?:,\s*\d+\s*){7,}\)",
     "A long list of numbers turned into text. This is how a hidden message or address is written."),
    (LOOK, "Loads a model while the game runs", r":\s*(?:LoadAsset|LoadAssetVersion|GetObjects)\s*\(",
     "What it loads can change after you checked it."),
    (LOOK, "Talks to the internet", r":\s*(?:PostAsync|RequestAsync|GetAsync\s*\(\s*(?=[\"']))",
     "It can send data out, or receive orders. Is it normal for this model? (DataStores also use GetAsync, which is fine.)"),
    (LOOK, "Sends players to another game", r":\s*Teleport(?:Async|ToPlaceInstance|ToPrivateServer|PartyAsync)?\s*\(",
     "Fine in a portal, not in a tree."),
    (LOOK, "Asks players to pay", r":\s*Prompt(?:Product|GamePass|Bundle|Premium)?Purchase\w*\s*\(",
     "Check that the product number is yours, or the money goes to somebody else."),
    (LOOK, "Copies scripts elsewhere", r"\bscript\s*:\s*Clone\s*\(",
     "This is how a virus spreads through a game."),
]
# Searched in the texts between quotes.
TEXT_RULES = [
    (HIGH, "Hides a text", r"(?:\\\d{1,3}){8,}|(?:\\x[\da-fA-F]{2}){8,}",
     "Letters written as numbers, so that you cannot read them."),
    (LOOK, "Contains a Discord webhook", r"discord(?:app)?\.com/api/webhooks|webhook\.lewisakura|hooks\.hyra",
     "Messages about your game or your players are sent to somebody's server."),
    (LOOK, "Contains a very long text without spaces", r"[A-Za-z0-9+/=]{400,}",
     "It may be hidden code."),
]


def split_code(source):
    """(code, texts, comments removed), all with the same length and lines as the source."""
    code, texts = list(source), [" " if c != "\n" else c for c in source]
    i, n = 0, len(source)

    def blank(start, end, keep=False):
        for k in range(start, end):
            if source[k] != "\n":
                if keep:
                    texts[k] = source[k]
                code[k] = " "

    while i < n:
        long = re.compile(r"(--)?\[(=*)\[").match(source, i)
        if long:
            end = source.find("]" + long[2] + "]", long.end())
            end = n if end < 0 else end + len(long[2]) + 2
            blank(i, end, keep=not long[1])
            i = end
        elif source.startswith("--", i):
            end = source.find("\n", i)
            end = n if end < 0 else end
            blank(i, end)
            i = end
        elif source[i] in "\"'`":
            quote, k = source[i], i + 1
            while k < n and source[k] != quote and (source[k] != "\n" or quote == "`"):
                k += 2 if source[k] == "\\" else 1
            blank(i + 1, min(k, n), keep=True)
            i = k + 1
        else:
            i += 1
    return "".join(code), "".join(texts)


def check(source):
    """[(level, line number, title, why, the line)]"""
    code, texts = split_code(source)
    lines, found = source.split("\n"), []

    def add(level, position, title, why):
        number = source.count("\n", 0, position) + 1
        start = position - source.rfind("\n", 0, position) - 1
        line = lines[number - 1]
        # Show the part that matters, and say how many spaces were hiding it.
        line = ("..." + line[start - 40:] if start > 110 and not re.search(r"\s{20}", line[:start]) else line).strip("\r")
        line = re.sub(r"\s{20,}", lambda m: f" [{len(m[0])} spaces] ", line).strip()
        found.append((level, number, title, why, line if len(line) <= 110 else line[:107] + "..."))

    for rules, where in ((CODE_RULES, code), (TEXT_RULES, texts)):
        for level, title, pattern, why in rules:
            for match in re.finditer(pattern, where, re.I if rules is TEXT_RULES or "0x" in pattern else 0):
                if title == "Hides a text":
                    codes = [int(c[1:], 16) if c[0] == "x" else int(c) for c in re.findall(r"\\(x[\da-fA-F]{2}|\d{1,3})", match[0])]
                    readable = "".join(chr(c) for c in codes if 32 <= c < 127)
                    if len(readable) < len(codes) * 0.7:
                        continue  # emoji and accents are often written this way
                    add(level, match.start(), title, f"{why} It says: {readable[:80]!r}")
                else:
                    add(level, match.start(), title, why)
    for match in re.finditer(r"[^\n]*\S[ \t]{80,}(?=\S)", code):
        if source[match.end() - 80:match.end()].isspace():  # real spaces, not a text or a comment that we removed
            add(HIGH, match.end(), "Code pushed out of the screen", "Many spaces put it far to the right, where nobody scrolls.")
    # The same trick on a line that starts with the spaces.
    for match in re.finditer(r"^[ \t]{150,}(?=\S)", code, re.M):
        if source[match.start():match.end()].isspace():
            add(HIGH, match.end(), "Code pushed out of the screen", "Many spaces put it far to the right, where nobody scrolls.")
    for number, line in enumerate(code.split("\n")):
        if len(line.strip()) > 1500:
            add(LOOK, len("\n".join(lines[:number])) + bool(number), "Unreadable line", "Thousands of characters on one line. Honest code is written to be read.")
    return sorted(set(found), key=lambda f: (f[0] != HIGH, f[1]))


def scripts_in(path):
    """(name, source) of every script in a file."""
    if path.suffix.lower() in (".lua", ".luau"):
        yield str(path), path.read_text(encoding="utf-8", errors="replace")
        return
    data = path.read_bytes()
    if data.startswith(b"<roblox!"):
        raise ValueError("this is the binary format. In Studio, save it again as .rbxmx (or .rbxlx for a place)")
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise ValueError("this file is not a normal Roblox file")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as error:
        raise ValueError(f"this file can't be read ({error})") from None
    stack = [(item, "") for item in reversed(root.findall("Item"))]
    while stack:
        item, parent = stack.pop()
        properties = item.find("Properties")
        values = {p.get("name"): p.text or "" for p in properties} if properties is not None else {}
        name = f"{parent}{values.get('Name') or item.get('class')}"
        if item.get("class") in SCRIPTS:
            yield f"{path} > {name}", values.get("Source", "")
        stack += [(child, name + ".") for child in reversed(item.findall("Item"))]


def main(arguments):
    if len(arguments) != 1 or arguments[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 2
    target = pathlib.Path(arguments[0])
    if not target.exists():
        print(f"{target} does not exist")
        return 2
    kinds = (".lua", ".luau", ".rbxmx", ".rbxlx", ".rbxm", ".rbxl")
    files = [target] if target.is_file() else sorted(p for p in target.rglob("*") if p.suffix.lower() in kinds)
    count, dangers, looks, unread = 0, 0, 0, 0
    for path in files:
        try:
            for name, source in scripts_in(path):
                count += 1
                found = check(source)
                if found:
                    print(f"\n{name}")
                for level, number, title, why, line in found:
                    dangers, looks = dangers + (level == HIGH), looks + (level == LOOK)
                    print(f"  {level:6}  line {number}: {title}\n          {line}\n          {why}")
        except ValueError as error:
            unread += 1
            print(f"\n{path}\n  NOT READ  {error}")
    print(f"\n{count} script{'s' * (count != 1)} read: {dangers} dangerous, {looks} to look at.")
    if unread:
        print(f"{unread} files could not be read, so this answer is not complete.")
    if dangers:
        print("Don't put this in your game before you understand each DANGER line.")
    elif not count and not unread:
        print("No script here.")
    elif not unread:
        print("Nothing dangerous that we know of. A clever backdoor can still escape us: read the scripts.")
    return 1 if dangers or unread else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
