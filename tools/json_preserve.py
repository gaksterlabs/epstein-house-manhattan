"""Write JSON while keeping the layout of an existing file.

Values that did not change keep their original text, so a diff shows only real
edits. Changed scalars are replaced in place. A changed container whose keys or
length still match is patched member by member. Anything else is written fresh
with two-space indentation at its original depth. Line endings follow the
original file.
"""

import json
import re

_WS = re.compile(r"[ \t\r\n]*")
_NUMBER = re.compile(r"-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?")


class _Node:
    __slots__ = ("kind", "start", "end", "members")

    def __init__(self, kind, start, end, members=None):
        self.kind, self.start, self.end, self.members = kind, start, end, members


def _skip(text, i):
    return _WS.match(text, i).end()


def _string_end(text, i):
    _, end = json.decoder.scanstring(text, i + 1)
    return end


def _parse(text, i):
    """Return (node, end) for the value starting at text[i]."""
    c = text[i]
    if c == "{":
        members, j = [], _skip(text, i + 1)
        if text[j] == "}":
            return _Node("object", i, j + 1, members), j + 1
        while True:
            key_end = _string_end(text, j)
            key = json.loads(text[j:key_end])
            j = _skip(text, key_end)
            assert text[j] == ":"
            j = _skip(text, j + 1)
            child, j = _parse(text, j)
            members.append((key, child))
            j = _skip(text, j)
            if text[j] == "}":
                return _Node("object", i, j + 1, members), j + 1
            assert text[j] == ","
            j = _skip(text, j + 1)
    if c == "[":
        members, j = [], _skip(text, i + 1)
        if text[j] == "]":
            return _Node("array", i, j + 1, members), j + 1
        while True:
            child, j = _parse(text, j)
            members.append(child)
            j = _skip(text, j)
            if text[j] == "]":
                return _Node("array", i, j + 1, members), j + 1
            assert text[j] == ","
            j = _skip(text, j + 1)
    if c == '"':
        end = _string_end(text, i)
        return _Node("scalar", i, end), end
    for word in ("true", "false", "null"):
        if text.startswith(word, i):
            return _Node("scalar", i, i + len(word)), i + len(word)
    m = _NUMBER.match(text, i)
    return _Node("scalar", i, m.end()), m.end()


def _indent_at(text, pos):
    line = text.rfind("\n", 0, pos) + 1
    return len(text[line:pos]) - len(text[line:pos].lstrip(" "))


def _fresh(value, indent):
    out = json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)
    return out.replace("\n", "\n" + " " * indent)


def _same(a, b):
    return type(a) is type(b) and a == b


def _render(text, node, old, new, out):
    """Append the text for `new` to out, reusing text[node.start:node.end] where possible."""
    if _same(old, new):
        out.append(text[node.start:node.end])
        return
    if node.kind == "object" and isinstance(new, dict) and [k for k, _ in node.members] == list(new):
        pos = node.start
        for key, child in node.members:
            out.append(text[pos:child.start])
            _render(text, child, old[key], new[key], out)
            pos = child.end
        out.append(text[pos:node.end])
        return
    if node.kind == "object" and isinstance(new, dict) and node.members and \
            [k for k, _ in node.members] == list(new)[:len(node.members)]:
        # Keys appended at the end: patch the old ones, then add the new ones fresh.
        pos = node.start
        for key, child in node.members:
            out.append(text[pos:child.start])
            _render(text, child, old[key], new[key], out)
            pos = child.end
        last = node.members[-1][1]
        member_indent = _indent_at(text, last.start)
        key_start = text.rfind('"', node.start, last.start)
        key_start = text.rfind('"', node.start, key_start)  # opening quote of the last key
        separator = text[text.rfind(",", node.start, key_start) + 1:key_start] if len(node.members) > 1 else None
        if separator is None or "\n" not in separator:
            separator = "\n" + " " * member_indent if "\n" in text[node.start:node.end] else " "
        for key in list(new)[len(node.members):]:
            out.append("," + separator + json.dumps(key, ensure_ascii=False) + ": " + _fresh(new[key], member_indent))
        out.append(text[pos:node.end])
        return
    if node.kind == "array" and isinstance(new, list) and len(new) == len(node.members):
        pos = node.start
        for child, a, b in zip(node.members, old, new):
            out.append(text[pos:child.start])
            _render(text, child, a, b, out)
            pos = child.end
        out.append(text[pos:node.end])
        return
    if node.kind == "array" and isinstance(new, list) and node.members and new and \
            "\n" not in text[node.start:node.end] and \
            all(not isinstance(v, (list, dict)) for v in new):
        out.append("[" + ", ".join(json.dumps(v, ensure_ascii=False) for v in new) + "]")
        return
    if node.kind == "scalar" and not isinstance(new, (list, dict)):
        out.append(json.dumps(new, ensure_ascii=False, allow_nan=False))
        return
    out.append(_fresh(new, _indent_at(text, node.start)))


def dumps_like(original, new):
    """Serialise `new` using the layout and line endings of the text `original`."""
    crlf = "\r\n" in original
    text = original.replace("\r\n", "\n")
    start = _skip(text, 0)
    node, end = _parse(text, start)
    out = [text[:start]]
    _render(text, node, json.loads(text), new, out)
    out.append(text[end:])
    result = "".join(out)
    return result.replace("\n", "\r\n") if crlf else result


def bytes_like(path, new):
    """Bytes for `new`, keeping the layout of the file at `path` if it exists."""
    try:
        original = path.read_bytes().decode("utf-8")
    except FileNotFoundError:
        return (json.dumps(new, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    return dumps_like(original, new).encode("utf-8")
