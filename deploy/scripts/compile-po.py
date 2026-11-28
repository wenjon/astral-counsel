#!/usr/bin/env python3
"""Compile a gettext .po file into a GNU .mo catalog (no msgfmt needed).

Usage: python3 compile-po.py input.po output.mo
"""
import struct
import sys
from pathlib import Path


def unescape(value: str) -> str:
    out = []
    i = 0
    while i < len(value):
        if value[i] == '\\' and i + 1 < len(value):
            nxt = value[i + 1]
            mapping = {'n': '\n', 't': '\t', 'r': '\r', '"': '"', '\\': '\\'}
            if nxt in mapping:
                out.append(mapping[nxt])
                i += 2
                continue
        out.append(value[i])
        i += 1
    return ''.join(out)


def parse_po(text: str) -> dict:
    entries = {}
    msgid = msgstr = None
    mode = None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith('msgid '):
            if msgid is not None and msgstr is not None:
                entries[msgid] = msgstr
            msgid = unescape(line[6:].strip().strip('"'))
            msgstr = None
            mode = 'id'
        elif line.startswith('msgstr '):
            msgstr = unescape(line[7:].strip().strip('"'))
            mode = 'str'
        elif line.startswith('"') and mode == 'id':
            msgid += unescape(line.strip().strip('"'))
        elif line.startswith('"') and mode == 'str':
            msgstr += unescape(line.strip().strip('"'))
    if msgid is not None and msgstr is not None:
        entries[msgid] = msgstr
    return entries


def compile_mo(entries: dict) -> bytes:
    # Sort by msgid; the empty key holds the header.
    items = sorted(entries.items(), key=lambda kv: kv[0].encode('utf-8'))
    ids = b''
    strs = b''
    offsets = []
    for msgid, msgstr in items:
        idb = msgid.encode('utf-8')
        sb = msgstr.encode('utf-8')
        offsets.append((len(ids), len(idb), len(strs), len(sb)))
        ids += idb + b'\x00'
        strs += sb + b'\x00'
    n = len(items)
    # Header (7 words) + originals table (n pairs) + translations table (n pairs).
    keystart = 7 * 4 + n * 8 + n * 8
    valuestart = keystart + len(ids)
    koffsets = []
    voffsets = []
    for o_id, l_id, o_st, l_st in offsets:
        koffsets.append((l_id, o_id + keystart))
        voffsets.append((l_st, o_st + valuestart))
    output = struct.pack('<7I', 0x950412de, 0, n, 7 * 4, 7 * 4 + n * 8, 0, 0)
    for length, offset in koffsets:
        output += struct.pack('<2I', length, offset)
    for length, offset in voffsets:
        output += struct.pack('<2I', length, offset)
    return output + ids + strs


def main():
    if len(sys.argv) != 3:
        print('usage: compile-po.py input.po output.mo', file=sys.stderr)
        sys.exit(1)
    src = Path(sys.argv[1]).read_text(encoding='utf-8')
    data = compile_mo(parse_po(src))
    Path(sys.argv[2]).write_bytes(data)
    print(f'wrote {sys.argv[2]} ({len(data)} bytes)')


if __name__ == '__main__':
    main()
