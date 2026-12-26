# -*- coding: utf-8 -*-
import sys, time, json, urllib.parse
import requests
src = open(r'D:\个人github项目\PiliPlus定制版\可复用脚本\test_quality_unlock.py', encoding='utf-8').read()
exec(src[:src.index('class Limiter:')])
BVID, CID = 'BV1CXSLzdEu5', 44791170230
PINK_UA = 'Mozilla/5.0 BiliDroid/7.76.0 (bbcallen@gmail.com) os/android mobi_app/android build/7760700 channel/master'
PC_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
s = requests.Session(); s.trust_env = False
cred = parse_hive()
ck = {'SESSDATA': cred['SESSDATA'], 'DedeUserID': cred.get('DedeUserID','')}

# 注意 PiliPlus 源码里 getVideoUrl 默认 fnval 是多少？分别取 fnval=4048 与 PiliPlus 默认 fnval 对比
rh = s.get('https://api.bilibili.com/x/player/wbi/playurl', params={'bvid': BVID, 'cid': CID, 'qn': 125, 'fnval': 4048, 'fourk': 1}, headers={'User-Agent': PC_UA, 'Referer': 'https://www.bilibili.com/'}, cookies=ck, timeout=12).json()['data']
def play_urls(v):
    return [v['baseUrl']] + list(v.get('backupUrl') or v.get('backup_url') or [])
def norm_port(url):
    p = urllib.parse.urlsplit(url)
    if p.port == 4483:
        host = p.hostname
        return urllib.parse.urlunsplit(('https', host, p.path, p.query, p.fragment))
    return url
import re
mirror_re = re.compile(r'^https?://(?:upos-\w+-(?!302)\w+|(?:upos|proxy)-tf-[^/]+)\.(?:bilivideo|akamaized)\.(?:com|net)(?::\d{1,5})?/upgcxcode')
mcdn_tf_re = re.compile(r'^https?://(?:(?:(?:\d{1,3}\.){3}\d{1,3}|[^/]+\.mcdn\.bilivideo\.(?:com|cn|net))(?:\:\d{1,5})?/v\d/resource)')
def get_cdn_url(urls, mode):
    if mode == 'baseUrl': return norm_port(urls[0])
    mcdn_tf = None; mcdn_upgcx = None; last = ''
    for url in urls:
        last = url
        if mirror_re.match(url):
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
            if q.get('os', [''])[0] == 'mcdn':
                mcdn_upgcx = url
            else:
                if mode == 'backupUrl': return norm_port(url)
                p = urllib.parse.urlsplit(url)
                return urllib.parse.urlunsplit(('https', ALI_HOST, p.path, p.query, p.fragment))
        if mcdn_tf_re.match(url):
            mcdn_tf = url; continue
        if urllib.parse.urlsplit(url).path.startswith('/upgcxcode/'):
            mcdn_upgcx = url; continue
    if mcdn_upgcx is None:
        if mcdn_tf is not None:
            return 'https://proxy-tf-all-ws.bilivideo.com/?url=' + urllib.parse.quote(mcdn_tf, safe='')
        return norm_port(last)
    p = urllib.parse.urlsplit(mcdn_upgcx)
    return urllib.parse.urlunsplit(('https', ALI_HOST, p.path, p.query, p.fragment))
ALI_HOST = 'upos-sz-mirrorali.bilivideo.com'

def probe(u):
    out = {}
    for tag_h, (ua, ref) in {'pinkNoRef': (PINK_UA, None), 'pcBiliRef': (PC_UA, 'https://www.bilibili.com')}.items():
        h = {'User-Agent': ua, 'Range': 'bytes=0-1023'}
        if ref: h['Referer'] = ref
        try:
            r = s.get(u, headers=h, stream=True, timeout=8)
            _ = r.raw.read(32)
            out[tag_h] = r.status_code
            r.close()
        except Exception as e:
            out[tag_h] = type(e).__name__
    return out

# 分别测 HTTP dash 低画质（80/64）和模拟 merge 后的 Unite q=80/64（都是同文件 30077/30066）在 3 种 CDN 模式下的 getCdnUrl 结果
for item_type, arr in [('video', rh['dash']['video']), ('audio', rh['dash']['audio'][:1])]:
    for v in arr:
        if item_type == 'video' and v['id'] not in (80, 64, 116): continue
        for mode in ('baseUrl', 'backupUrl', 'ali'):
            u = get_cdn_url(play_urls(v), mode)
            p = urllib.parse.urlsplit(u)
            print(f'{item_type} id={v["id"]} mode={mode} final_scheme_host={p.scheme}://{p.netloc} path={p.path[-40:]} qs_os={urllib.parse.parse_qs(p.query).get("os")} -> {json.dumps(probe(u), ensure_ascii=False)}')
        # 打印 playUrls 原始组成便于诊断
        print('   raw playUrls:', [ (urllib.parse.urlsplit(x).netloc, urllib.parse.urlsplit(x).path[-35:]) for x in play_urls(v)])