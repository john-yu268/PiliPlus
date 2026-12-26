# -*- coding: utf-8 -*-
import re, json, time, urllib.parse, requests
src = open(r'D:\个人github项目\PiliPlus定制版\可复用脚本\test_quality_unlock.py', encoding='utf-8').read()
exec(src[:src.index('class Limiter:')])
BVID, CID = 'BV1CXSLzdEu5', 44791170230
PINK_UA = 'Mozilla/5.0 BiliDroid/7.76.0 (bbcallen@gmail.com) os/android mobi_app/android build/7760700 channel/master'
PC_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
s = requests.Session(); s.trust_env = False
cred = parse_hive()
ck = {'SESSDATA': cred['SESSDATA'], 'DedeUserID': cred.get('DedeUserID','')}
rh = s.get('https://api.bilibili.com/x/player/wbi/playurl', params={'bvid': BVID, 'cid': CID, 'qn': 80, 'fnval': 4048, 'fourk': 1}, headers={'User-Agent': PC_UA, 'Referer': 'https://www.bilibili.com/'}, cookies=ck, timeout=12).json()['data']
v80 = [v for v in rh['dash']['video'] if v['id'] == 80][0]
urls = [v80['baseUrl']] + list(v80.get('backupUrl') or [])
print('RAW urls count =', len(urls))
for u in urls: print('  ', u.split('?')[0])

mirror_re = re.compile(r'^https?://(?:upos-\w+-(?!302)\w+|(?:upos|proxy)-tf-[^/]+)\.(?:bilivideo|akamaized)\.(?:com|net)(?::\d{1,5})?/upgcxcode')
mcdn_tf_re = re.compile(r'^https?://(?:(?:(?:\d{1,3}\.){3}\d{1,3}|[^/]+\.mcdn\.bilivideo\.(?:com|cn|net))(?:\:\d{1,5})?/v\d/resource)')
ALI_HOST = 'upos-sz-mirrorali.bilivideo.com'
def norm_port(url):
    p = urllib.parse.urlsplit(url)
    if p.port == 4483:
        return urllib.parse.urlunsplit(('https', p.hostname, p.path, p.query, p.fragment))
    return url
def replace_host_443(url, host):
    p = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit(('https', host, p.path, p.query, p.fragment))

def sim(urls, mode, fixed=False):
    if mode == 'baseUrl': return norm_port(urls[0])
    mcdn_tf = None; mcdn_upgcx = None; last = ''
    for url in urls:
        last = url
        if mirror_re.match(url):
            if urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).get('os', [''])[0] == 'mcdn':
                mcdn_upgcx = url
            else:
                if mode == 'backupUrl': return norm_port(url)
                return replace_host_443(url, ALI_HOST)
        if mcdn_tf_re.match(url): mcdn_tf = url; continue
        if urllib.parse.urlsplit(url).path.startswith('/upgcxcode/'): mcdn_upgcx = url; continue
    if mcdn_upgcx is None:
        if mcdn_tf is None: return norm_port(last)
        return 'https://proxy-tf-all-ws.bilivideo.com/?url=' + urllib.parse.quote(mcdn_tf, safe='')
    if fixed:
        return norm_port(mcdn_upgcx)
    return norm_port(replace_host_443(mcdn_upgcx, ALI_HOST))

def probe(u):
    res = {}
    for lbl, (ua, ref) in [('pinkNoRef', (PINK_UA, None)), ('pcBiliRef', (PC_UA, 'https://www.bilibili.com'))]:
        h = {'User-Agent': ua, 'Range': 'bytes=0-1023'}
        if ref: h['Referer'] = ref
        try:
            r = s.get(u, headers=h, stream=True, timeout=8)
            _ = r.raw.read(32); r.close()
            res[lbl] = r.status_code
        except Exception as e: res[lbl] = type(e).__name__
        time.sleep(0.2)
    return res

for mode in ('baseUrl', 'backupUrl', 'ali'):
    for fixed in ((False,) if mode == 'baseUrl' else (False, True)):
        out_u = sim(urls, mode, fixed)
        tag = 'FIXED(keep host, normalize port)' if fixed else 'CURRENT'
        print(f'{mode} [{tag}] -> {out_u.split("?")[0]} host={urllib.parse.urlsplit(out_u).netloc} -> {json.dumps(probe(out_u))}')