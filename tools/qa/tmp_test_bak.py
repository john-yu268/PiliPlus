# -*- coding: utf-8 -*-
import sys, time, json
import requests
src = open(r'D:\个人github项目\PiliPlus定制版\可复用脚本\test_quality_unlock.py', encoding='utf-8').read()
exec(src[:src.index('class Limiter:')])

BVID, AID, CID = 'BV1CXSLzdEu5', 117851268650715, 44791170230
PINK_UA = 'Mozilla/5.0 BiliDroid/7.76.0 (bbcallen@gmail.com) os/android mobi_app/android build/7760700 channel/master'
PC_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
s = requests.Session(); s.trust_env = False
cred = parse_hive()
ck = {'SESSDATA': cred['SESSDATA'], 'DedeUserID': cred.get('DedeUserID','')}
rh = s.get('https://api.bilibili.com/x/player/wbi/playurl', params={'bvid': BVID, 'cid': CID, 'qn': 80, 'fnval': 4048, 'fourk': 1}, headers={'User-Agent': PC_UA, 'Referer': 'https://www.bilibili.com/'}, cookies=ck, timeout=10).json()['data']
def p_code(u, ua, ref):
    h = {'User-Agent': ua, 'Range': 'bytes=0-1023'}
    if ref is not None: h['Referer'] = ref
    try:
        r = s.get(u, headers=h, stream=True, timeout=12)
        b = r.raw.read(32); r.close()
        return r.status_code
    except Exception as e: return type(e).__name__

for v in rh['dash']['video']:
    if v['id'] not in (80, 64, 32): continue
    for kind, u in [('main', v['baseUrl'])] + [('bak'+str(i), b) for i, b in enumerate(v.get('backupUrl') or [])]:
        host = u.split('/')[2]
        c1 = p_code(u, PINK_UA, None)
        c2 = p_code(u, PC_UA, 'https://www.bilibili.com')
        c3 = p_code(u, PC_UA, None)
        print(f'q={v["id"]} codec={v["codecid"]} {kind} host={host} -> pinkNoRef={c1} pcBiliRef={c2} pcNoRef={c3}')
        time.sleep(0.25)
    # 模拟播放器 EDL 同时加载 video + audio（默认最高音质 30280）
    au = rh['dash']['audio'][-1]['baseUrl']
    print(f'  with audio 30280 main host={au.split("/")[2]} -> pinkNoRef={p_code(au, PINK_UA, None)} pcBiliRef={p_code(au, PC_UA, "https://www.bilibili.com")}')