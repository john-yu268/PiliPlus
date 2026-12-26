# -*- coding: utf-8 -*-
import sys, time, json, hashlib, urllib.parse, base64
import requests
src = open(r'D:\个人github项目\PiliPlus定制版\可复用脚本\test_quality_unlock.py', encoding='utf-8').read()
exec(src[:src.index('class Limiter:')])

BVID = 'BV1CXSLzdEu5'
AID, CID = 117851268650715, 44791170230
PINK_UA = 'Mozilla/5.0 BiliDroid/7.76.0 (bbcallen@gmail.com) os/android mobi_app/android build/7760700 channel/master'
PC_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
s = requests.Session(); s.trust_env = False
cred = parse_hive()
buvid = cred.get('buvid3', '0')
cookie_hdr = f"SESSDATA={cred['SESSDATA']}; bili_jct={cred.get('bili_jct','')}; DedeUserID={cred.get('DedeUserID','')}"

# 1) 按 Dart encodePlayViewUniteReq 精确构造 fnval=4048 (不带 bit32=4080！)，走 HTTP gRPC
def build_dart_unite(aid, cid, qn):
    vod = (fv(1, aid) + fv(2, cid) + fv(3, qn) + fv(4, 0) + fv(5, 4048) + fv(6, 0) + fv(7, 2) + fv(8, 1) + fv(9, 2) + fv(11, 1))
    req = fb(1, vod)
    if bvid_g: req += fs(5, bvid_g)
    return req
bvid_g = BVID

def dart_grpc_post(access_key, qn):
    req_b = build_dart_unite(AID, CID, qn)
    frame = b'\x00' + len(req_b).to_bytes(4, 'big') + req_b
    hdrs = {
        'content-type': 'application/grpc',
        'authorization': f'identify_v1 {access_key}',
        'x-bili-metadata-bin': base64.b64encode(metadata_bin(access_key, 'android', 7760700, 'master', buvid)).decode(),
        'x-bili-device-bin': base64.b64encode(device_bin('android', 1, 7760700, '7.76.0', buvid)).decode(),
        'x-bili-network-bin': network_bin(1),
        'user-agent': PINK_UA,
    }
    r = s.post('https://app.bilibili.com/bilibili.app.playerunite.v1.Player/PlayViewUnite', headers=hdrs, data=frame, timeout=15)
    body = r.content
    # 解 gRPC 帧
    raw = b''
    off = 0
    while off + 5 <= len(body):
        flg = body[off]; ln = int.from_bytes(body[off+1:off+5], 'big')
        raw += body[off+5:off+5+ln]; off += 5 + ln
    if not raw: raw = body
    return r.status_code, r.headers.get('grpc-status'), raw

pink_ak = None
appkey, appsec = '783bbb7264451d82', '2653583c8873dea268ab9386918b1d65'
def sign_p(p):
    p = dict(p); p['appkey'] = appkey; p['ts'] = str(int(time.time()))
    q = urllib.parse.urlencode(sorted(p.items()))
    p['sign'] = hashlib.md5((q + appsec).encode()).hexdigest()
    return p
s1 = s.post('https://passport.bilibili.com/x/passport-tv-login/qrcode/auth_code',
            params=sign_p({'build':'7760700','mobi_app':'android','platform':'android','channel':'master','local_id':buvid}),
            headers={'User-Agent': PINK_UA, 'Cookie': cookie_hdr, 'buvid': buvid}, timeout=10).json()
auth_code = (s1.get('data') or {}).get('auth_code')
print('step1 auth_code ok:', bool(auth_code), 'code=', s1.get('code'))
if auth_code:
    s2 = s.post('https://passport.bilibili.com/x/passport-tv-login/h5/qrcode/confirm',
                data={'auth_code': auth_code, 'csrf': cred.get('bili_jct',''), 'scanning_type':'1'},
                headers={'User-Agent': PINK_UA, 'Cookie': cookie_hdr, 'buvid': buvid, 'Origin': 'https://passport.bilibili.com', 'Referer': 'https://passport.bilibili.com/'}, timeout=10).json()
    print('step2 confirm code:', s2.get('code'))
    s3 = s.post('https://passport.bilibili.com/x/passport-tv-login/qrcode/poll',
                params=sign_p({'auth_code': auth_code, 'local_id': buvid, 'build':'7760700','mobi_app':'android','platform':'android','channel':'master'}),
                headers={'User-Agent': PINK_UA, 'Cookie': cookie_hdr, 'buvid': buvid}, timeout=10).json()
    pink_ak = (s3.get('data') or {}).get('access_token')
    print('step3 got pink_ak:', bool(pink_ak), 'code=', s3.get('code'))
tokens_to_try = []
if pink_ak: tokens_to_try.append(('pinkQualityKey', pink_ak))
if cred.get('hd_access_key'): tokens_to_try.append(('hive_hd_access_key', cred['hd_access_key']))

all_urls = []  # (来源, q, codecid, url)
for tname, ak in tokens_to_try:
    for qn in (125, 116):
        code, gst, raw = dart_grpc_post(ak, qn)
        top = parse_fields(raw)
        vi = parse_fields(top.get(1, [b''])[0]) if 1 in top else {}
        curq = vi.get(1, [0])[0] if vi else None
        v_list = []
        for st_b in vi.get(5, []):
            st = parse_fields(st_b)
            si = parse_fields(st.get(1, [b''])[0])
            q = si.get(1, [0])[0]
            dv = parse_fields(st.get(2, [b''])[0]) if st.get(2) else {}
            u = as_str(dv.get(1, [b''])[0] or b'') if dv else ''
            if u:
                v_list.append((q, dv.get(4, [0])[0], u))
                all_urls.append((f'UNITE({tname},qn={qn})', q, dv.get(4, [0])[0], u))
        aus = []
        for ab in vi.get(6, []):
            # parse dashAudio field 1 url or submessage
            da = parse_fields(ab)
            u = as_str(da.get(1, [b''])[0] or b'')
            if not u:
                for vv in ab:
                    pass
            # 通用递归取首个 http 字符串
            def first_u(bb):
                for ff, vals in parse_fields(bb).items():
                    for x in vals:
                        if isinstance(x, bytes):
                            sx = as_str(x)
                            if sx.startswith('http'): return sx
                            ru = first_u(x)
                            if ru: return ru
                return None
            u = u or first_u(ab)
            if u: aus.append(u); all_urls.append((f'UNITE_AUDIO({tname})', 0, 30250, u))
        print(f'Unite [{tname}] qn={qn} http={code} grpc-status={gst} cur_q={curq} dash_videos(q,codec)={[(x[0],x[1]) for x in v_list]} audios={len(aus)}')
        time.sleep(0.6)

# 去重并测试所有 Unite URL 与低画质（合并后低画质 q=80/64 在 Unite 里若有也会覆盖 HTTP！）
def probe(u):
    out = {}
    for tag_h, (ua, ref) in {'pinkUA_noRef': (PINK_UA, None), 'pcUA_biliRef': (PC_UA, 'https://www.bilibili.com/')}.items():
        h = {'User-Agent': ua, 'Range': 'bytes=0-1023'}
        if ref: h['Referer'] = ref
        try:
            r = s.get(u, headers=h, stream=True, timeout=15)
            b0 = r.raw.read(64)
            cr = r.headers.get('Content-Range', '')
            out[tag_h] = f'{r.status_code}(total={cr.split("/")[-1] if "/" in cr else "?"})'
            r.close()
        except Exception as e:
            out[tag_h] = f'ERR:{type(e).__name__}'
        time.sleep(0.4)
    return out

seen = set()
print('\n=== Unite 返回的所有 URL 可达性 ===')
for src_lbl, q, cd, u in all_urls:
    if u in seen: continue
    seen.add(u)
    fn = u.split('/')[-1].split('?')[0]
    host = u.split('/')[2]
    print(f'{src_lbl} q={q} codecid={cd} file={fn} host={host} -> {json.dumps(probe(u), ensure_ascii=False)}')

# 模拟 mergeIntoPlayUrl 后低画质 q=80/64/32/16 实际会用的 URL（若 Unite 覆盖了同 (id,codecid) 则是 Unite URL，否则是 HTTP URL）
# 再取 HTTP URL 测 backup_url 与主 url，检查低画质在两种 header 下完整响应/深度 Range
ck = {'SESSDATA': cred['SESSDATA'], 'DedeUserID': cred.get('DedeUserID','')}
rh = s.get('https://api.bilibili.com/x/player/wbi/playurl', params={'bvid': BVID, 'cid': CID, 'qn': 80, 'fnval': 4048, 'fourk': 1}, headers={'User-Agent': PC_UA, 'Referer': 'https://www.bilibili.com/'}, cookies=ck, timeout=10).json()
print('\n=== 低画质深度 Range 检查（粉版UA+空Referer vs 粉版UA+bilibili Referer）===')
for v in (rh['data']['dash']['video'] or []):
    if v['id'] not in (80, 64): continue
    for kind, u in [('main', v['baseUrl'])] + [('bak', b) for b in (v.get('backupUrl') or [])[:1]]:
        # 深度偏移 10MB 处 Range，检查是否整片可读还是只有前几 MB 可读
        r_deep = s.get(u, headers={'User-Agent': PINK_UA, 'Range': 'bytes=10000000-10001023'}, stream=True, timeout=15)
        _ = r_deep.raw.read(64)
        cr_d = r_deep.headers.get('Content-Range')
        r_deep.close()
        r_ref = s.get(u, headers={'User-Agent': PINK_UA, 'Referer': 'https://www.bilibili.com/', 'Range': 'bytes=0-1023'}, stream=True, timeout=15)
        _ = r_ref.raw.read(64)
        st_ref = r_ref.status_code
        r_ref.close()
        print(f'LOW q={v["id"]} codec={v["codecid"]} {kind} host={u.split("/")[2]} -> pinkUA_deep10MB={r_deep.status_code}({cr_d}) pinkUA_biliRef={st_ref}')
        time.sleep(0.4)