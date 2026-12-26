# -*- coding: utf-8 -*-
import time, json
import requests
src = open(r'D:\个人github项目\PiliPlus定制版\可复用脚本\test_quality_unlock.py', encoding='utf-8').read()
exec(src[:src.index('class Limiter:')])
BVID, CID = 'BV1CXSLzdEu5', 44791170230
PINK_UA = 'Mozilla/5.0 BiliDroid/7.76.0 (bbcallen@gmail.com) os/android mobi_app/android build/7760700 channel/master'
PC_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
s = requests.Session(); s.trust_env = False
cred = parse_hive()
ck = {'SESSDATA': cred['SESSDATA'], 'DedeUserID': cred.get('DedeUserID','')}
rh = s.get('https://api.bilibili.com/x/player/wbi/playurl', params={'bvid': BVID, 'cid': CID, 'qn': 80, 'fnval': 4048, 'fourk': 1}, headers={'User-Agent': PC_UA, 'Referer': 'https://www.bilibili.com/'}, cookies=ck, timeout=12).json()['data']
v80 = [v for v in rh['dash']['video'] if v['id']==80][0]
print('raw baseUrl:', v80['baseUrl'][:160])
print('raw backupUrl[0]:', (v80['backupUrl'] or [''])[0][:200])
for b in (v80['backupUrl'] or []):
    u443 = b.replace(':4483', '')
    u443s = 'https://' + u443.split('://')[1]
    for lbl, u in [('orig_backup', b), ('norm443_backup', u443s)]:
        for hl, (ua, ref) in [('pinkNoRef',(PINK_UA,None)), ('pcBiliRef',(PC_UA,'https://www.bilibili.com'))]:
            h = {'User-Agent': ua, 'Range': 'bytes=0-1023'}
            if ref: h['Referer'] = ref
            try:
                r = s.get(u, headers=h, stream=True, timeout=8)
                _ = r.raw.read(32)
                print(f'  {lbl} {hl} host={u.split("/")[2]} -> {r.status_code}')
                r.close()
            except Exception as e:
                print(f'  {lbl} {hl} host={u.split("/")[2]} -> ERR {type(e).__name__}: {str(e)[:100]}')