#!/usr/bin/env python3
"""合并 harvest 结果 + 已知付费 uuid → 去重 → 按节点数分档 → 输出 CSV。

用法: python3 merge.py [--known data/known_paid_uuids.csv] [--out results/merged_paid.csv] results/*.jsonl
"""
import argparse
import csv
import glob
import json
import os

def tier(nodes):
    # 按节点数分档（用户口径 80G/400G/1T）: >=70 -> 1T, 30..69 -> 400G, <30 -> 80G
    if not nodes:
        return '未知'
    if nodes >= 70:
        return '1T'
    if nodes >= 30:
        return '400G'
    return '80G'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='*', default=[])
    ap.add_argument('--known', default='data/known_paid_uuids.csv')
    ap.add_argument('--out', default='results/merged_paid.csv')
    args = ap.parse_args()

    rows = {}  # uuid -> (n, nodes)

    if os.path.exists(args.known):
        with open(args.known, encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                u = (r.get('uuid') or '').strip()
                if not u:
                    continue
                try:
                    n = int(r.get('n(命中的整数token)') or 0)
                except Exception:
                    n = 0
                try:
                    nd = int(r.get('nodes') or 0)
                except Exception:
                    nd = 0
                rows.setdefault(u, (n, nd))

    files = args.files or sorted(glob.glob('results/*.jsonl'))
    for fn in files:
        with open(fn, encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                u = d.get('uuid')
                if not u:
                    continue
                n = int(d.get('i') or 0)
                nd = int(d.get('nodes') or 0)
                if u not in rows or nd > rows[u][1]:
                    rows[u] = (n, nd)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['uuid', 'n', 'nodes', '档位'])
        for u, (n, nd) in sorted(rows.items(), key=lambda kv: (kv[1][1], kv[0])):
            w.writerow([u, n, nd, tier(nd)])

    from collections import Counter
    c = Counter(tier(nd) for _, nd in rows.values())
    print('total unique uuid: %d' % len(rows))
    for k, v in c.most_common():
        print('  %-10s %d' % (k, v))
    print('out:', args.out)


if __name__ == '__main__':
    main()
