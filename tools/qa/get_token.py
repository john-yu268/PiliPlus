import requests, time, hashlib, urllib.parse, json, re

def parse_hive(path):
    data = open(path, 'rb').read()
    out = []
    i = 0
    while i < len(data) - 5:
        if data[i] == 4:
            n = int.from_bytes(data[i+1:i+5], 'little')
            if 0 < n < 2000 and i + 5 + n <= len(data):
                try:
                    s = data[i+5:i+5+n].decode('utf-8')
                    out.append(s)
                    i += 5 + n
                    continue
                except Exception:
                    pass
        i += 1
    res = {}
    for k in ('SESSDATA', 'bili_jct', 'DedeUserID', 'buvid3'):
        if k in out:
            res[k] = out[out.index(k)+1]
    # field 1 accessKey (220 bytes) if present
    for s in out:
        if len(s) > 100 and '%2C' not in s and re.match(r'^[A-Za-z0-9_\-]+$', s):
            res['ak220'] = s
    return res

cred = parse_hive(r'C:\Users\哲\AppData\Roaming\com.example\piliplus\hive\account.hive')
print('parsed keys:', list(cred.keys()), 'buvid3 len', len(cred.get('buvid3','')))
cookie_str = f"SESSDATA={cred['SESSDATA']}; bili_jct={cred['bili_jct']}; DedeUserID={cred['DedeUserID']}"

s = requests.Session()
s.trust_env = False
appkey = '783bbb7264451d82'
appsec = '2653583c8873dea268ab9386918b1d65'
ua = 'Mozilla/5.0 BiliDroid/6.72.0 (bbcallen@gmail.com) os/android model/XQ-CT72 mobi_app/android build/6720300 channel/bilih5 innerVer/6720310 osVer/12 network/2'

def sign_params(p):
    p = dict(p)
    p['ts'] = str(int(time.time()))
    q = urllib.parse.urlencode(sorted(p.items()))
    p['sign'] = hashlib.md5((q + appsec).encode()).hexdigest()
    return p

p1 = sign_params({'appkey': appkey, 'build': '6720300', 'c_locale': 'zh-Hans_CN', 'channel': 'website', 'local_id': cred.get('buvid3', '0'), 'mobi_app': 'android', 'platform': 'android', 's_locale': 'zh-Hans_CN'})
r1 = s.post('https://passport.bilibili.com/x/passport-tv-login/qrcode/auth_code', data=p1, headers={'User-Agent': ua, 'buvid': cred.get('buvid3','')}, timeout=15)
print('step1:', r1.status_code, r1.text[:200])
j1 = r1.json()
if j1.get('code') == 0:
    auth_code = j1['data']['auth_code']
    time.sleep(0.6)
    r2 = s.post('https://passport.bilibili.com/x/passport-tv-login/h5/qrcode/confirm',
                data={'auth_code': auth_code, 'csrf': cred['bili_jct'], 'scanning_type': '1'},
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36', 'Cookie': cookie_str, 'Referer': 'https://passport.bilibili.com/login'}, timeout=15)
    print('step2:', r2.status_code, r2.text[:400])
    j2 = r2.json()
    time.sleep(0.6)
    p3 = sign_params({'appkey': appkey, 'auth_code': auth_code, 'build': '6720300', 'local_id': cred.get('buvid3', '0'), 'mobi_app': 'android', 'platform': 'android'})
    r3 = s.post('https://passport.bilibili.com/x/passport-tv-login/qrcode/poll', data=p3, headers={'User-Agent': ua}, timeout=15)
    print('step3:', r3.status_code, r3.text[:120].replace(r3.text[:120], '<redacted preview>' if 'access_token' in r3.text else r3.text[:200]))
    j3 = r3.json()
    d = j3.get('data') or {}
    ti = d.get('token_info') or d
    ak = ti.get('access_token')
    if ak:
        json.dump({'access_token': ak, 'refresh_token': ti.get('refresh_token'), 'expires_in': ti.get('expires_in'), 'ts': time.time()}, open('token_store.json', 'w'))
        print('saved token_store.json, ak len:', len(ak))
        rm = s.get('https://app.bilibili.com/x/v2/account/myinfo', params={'access_key': ak}, headers={'User-Agent': ua}, timeout=10)
        mj = rm.json()
        print('myinfo code:', mj.get('code'), 'mid:', (mj.get('data') or {}).get('mid'), 'vip_type:', ((mj.get('data') or {}).get('vip') or {}).get('type'))
