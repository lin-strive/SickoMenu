"""Scan literal arguments at known presentation boundaries. No C++ execution."""
import argparse
import ast
import bisect
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRS = ('gui', 'events', 'hooks', 'user')
LABEL = set('Button SmallButton Selectable CollapsingHeader InputInt InputFloat InputScalar Combo InputText ColorEdit3 ColorEdit4 SliderInt SliderFloat BeginCombo Checkbox RadioButton ListBox ListBoxHeader InputString InputStringMultiline InputStringWithHint SliderIntV2 SteppedSliderFloat SliderChrono'.split())
HELPERS = set('ToggleButton TabGroup AnimatedButton ColoredButton CustomListBoxInt CustomListBoxIntColored CustomListBoxIntMultiple CustomListBoxPlayerSelectionMultiple AddToast'.split())
TEXT = set('Text TextWrapped TextDisabled TextColored TextUnformatted SetTooltip BoldText CalcTextSize'.split())
SECOND = {'TextColored', 'ColoredButton'}
TOKEN = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\w+|[^\s]', re.S)
CALLS = LABEL | HELPERS | TEXT | {'Tr', 'Label'}
IGNORE = {'space', 'SickoMenu', 'g0aty'}

def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)

def arguments(tokens, start):
    depth = 0
    begin = start
    for j in range(start, min(start+400, len(tokens))):
        t = tokens[j][0]
        if not depth and t in (',', ')', ';'):
            yield tokens[begin:j]
            if t != ',':
                break
            begin = j+1
        elif t in ('(', '[', '{'):
            depth += 1
        elif t in (')', ']', '}'):
            depth -= 1

def sites(src, name):
    tokens = [m for m in TOKEN.finditer(src) if not m[0].startswith(('//','/*'))]
    for i, tok in enumerate(tokens[:-1]):
        fn = tok[0]
        if fn not in CALLS or tokens[i+1][0] != '(':
            continue
        marked = fn in ('Tr', 'Label')
        if marked and (i < 3 or tokens[i-3][0] != 'i18n'):
            continue
        if not marked and fn not in HELPERS and not name.startswith(('gui/', 'events/')):
            continue
        for n, arg in enumerate(arguments(tokens, i+2)):
            if n > 1:
                break
            if fn not in ('AddToast','InputStringWithHint') and n != int(fn in SECOND):
                continue
            if len(arg) != 1 or not arg[0][0].startswith('"'):
                continue
            m = arg[0]
            s = ast.literal_eval(m[0])
            visible = s.partition('##')[0]
            if (not re.search('[a-zA-Z一-龥]', re.sub(r'%[-+ #0-9.*lh]*[a-zA-Z]', '', visible))
                    or visible.strip() in IGNORE or re.search(r'://|[\\/]\w+\.\w+|^[A-Za-z]:\\', s)):
                continue
            mode = None if marked or fn in HELPERS else (
                'Label' if fn in LABEL and not n else 'Tr')
            yield s, m, mode, fn

def scan(root, mark=False, require_marked=False):
    found = {}
    for folder in DIRS:
        for p in sorted((root/folder).rglob('*.cpp'), key=lambda path: path.as_posix()):
            if not p.resolve().is_relative_to(root.resolve()):
                raise ValueError('outside root')
            name = p.relative_to(root).as_posix()
            raw = p.read_bytes()
            src = raw.decode('utf8')
            edits = []
            newlines = [i for i,c in enumerate(src) if c == '\n']
            for s, m, mode, fn in sites(src, name):
                line = bisect.bisect_left(newlines, m.start())+1
                found.setdefault(s, []).append(f'{name}:{line}')
                if mode:
                    if require_marked:
                        raise ValueError(f'{name}:{line} 未接入显示层，请复核后运行 sync_translations.py --mark')
                    edits.append((m.start(), m.end(), f'i18n::{mode}({m[0]})'))
            if mark and edits:
                for a,b,v in reversed(sorted(edits)):
                    src = src[:a]+v+src[b:]
                if '"i18n/Localization.h"' not in src:
                    eol = '\r\n' if '\r\n' in src else '\n'
                    pch = '#include "pch-il2cpp.h"'
                    include = '#include "i18n/Localization.h"'
                    if pch in src:
                        src = src.replace(pch, pch+eol+include, 1)
                    else:
                        src = include+eol+src
                p.write_bytes(src.encode())
    return found

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=Path, default=ROOT)
    ap.add_argument('--mark', action='store_true', help='wrap direct UI literals; review diff')
    args = ap.parse_args()
    if args.mark:
        scan(args.root, True)
    found = scan(args.root)
    write(args.root/'i18n-scan.json', found)
    print(f'{len(found)} 个唯一词条，{sum(map(len,found.values()))} 个位置')
