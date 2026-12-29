import argparse
import json
import re
from pathlib import Path
from extract_strings import ROOT, scan

TOKENS = re.compile(r'%(?:%|[-+ #0]*(?:\*|\d+)?(?:\.(?:\*|\d+))?(?:hh|ll|[hljztL]|I64)?[diuoxXfFeEgGaAcspn])?|{{|}}|{[^{}]*}|[{}\n\r\t\\"#]')

def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError('重复 JSON 键')
    return data

def read(path, default=None):
    if not path.exists() and default is not None:
        return default
    return json.loads(path.read_text('utf8'), object_pairs_hook=unique)

def valid(k,v):
    return (isinstance(v,str) and bool(v.strip()) and '\0' not in v and '\ufffd' not in v
            and all(ord(c) <= 0xffff and not 0xd800 <= ord(c) <= 0xdfff for c in v)
            and k.partition('##')[1:] == v.partition('##')[1:]
            and TOKENS.findall(k) == TOKENS.findall(v))

def check(root, strict=False):
    d = root/'locales'
    en,zh = read(d/'en-US.json'),read(d/'zh-CN.json')
    sites = scan(root, require_marked=strict)
    if not sites or en != {k:k for k in sites} or sites != read(d/'sites.json'):
        raise ValueError('源码和语言索引不同步')
    missing = en.keys()-zh.keys()
    bad = [k for k,v in zh.items() if k not in en or not valid(k,v)]
    if bad or (strict and missing):
        raise ValueError(f'无效 {bad!r}，缺失 {len(missing)}')
    print(f'有效 {len(zh)}/{len(en)} ({len(zh)/len(en):.1%})，英文回退 {len(missing)}')

if __name__ == '__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--root',type=Path,default=ROOT)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    check(args.root,args.strict)
