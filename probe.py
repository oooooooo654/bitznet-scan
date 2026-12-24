#!/usr/bin/env python3
"""探测 bitznet 枚举端点现在是否可用：
   plain   : /api/v1/client/app/getConfig        → 正常应为 200 配置 / 403 WAF 页
   encoded : /api/v1%2fclient%2fapp%2fgetConfig  → 绕 WAF, 到 app (403 JSON "token is error" = 通)
"""
import sys
import requests
import urllib3

urllib3.disable_warnings()

BASES = ['https://sec.webitz.net', 'https://bas.webitz.net', 'https://enf.webitz.net']
PATHS = [('plain', '/api/v1/client/app/getConfig'), ('encoded', '/api/v1%2fclient%2fapp%2fgetConfig')]


def probe(base, path, proxy=None):
    proxies = {'http': proxy, 'https': proxy} if proxy else None
    try:
        r = requests.get(base + path,
                         headers={'User-Agent': 'clash.meta', 'Content-Type': 'application/json'},
                         data='{"token":155159}', timeout=15, verify=False, proxies=proxies)
        t = r.text or ''
        if r.status_code == 200 and 'server:' in t:
            return 'OK-HIT(200 配置)'
        if r.status_code == 403 and 'token is error' in t:
            return 'BYPASS-OK(到 app, token 未命中)'
        if r.status_code == 429 or 'Just a moment' in t:
            return '429 CF 挑战'
        if r.status_code == 403 and ('访问拒绝' in t or len(t) > 1000):
            return 'WAF-403'
        return 'code=%s len=%d %s' % (r.status_code, len(t), t[:60].replace('\n', ' '))
    except Exception as e:
        return 'ERR ' + str(e)[:80]


if __name__ == '__main__':
    proxy = sys.argv[1] if len(sys.argv) > 1 else None
    for b in BASES:
        for name, p in PATHS:
            print('%-24s %-8s %s' % (b, name, probe(b, p, proxy)))
