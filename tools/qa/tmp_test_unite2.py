# -*- coding: utf-8 -*-
import sys, os, json, time
sys.path.insert(0, 'D:/个人github项目/PiliPlus定制版/可复用脚本')
import requests, grpc
from test_quality_unlock import (parse_hive, grpc_headers, build_unite_req,
                                 fv, fb, fs, parse_fields, as_str)

BVID = 'BV1CXSLzdEu5'
AID, CID = 117851268650715, 44791170230
PINK_UA = 'Mozilla/5.0 BiliDroid/7.76.0 (bbcallen@gmail.com) os/android model/XQ-CT72 mobi_app/android build/7760700'
PC_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
s = requests.Session(); s.trust_env = False
cred = parse_hive()
buvid = cred.get('buvid3', '0')
ck = {'SESSDATA': cred['SESSDATA'], 'bili_jct': cred.get('bili_jct',''), 'DedeUserID': cred.get('DedeUserID','')}
cookie_hdr = f"SESSDATA={cred['SESSDATA']}; bili_jct={cred.get('bili_jct','')}; DedeUserID={cred.get('DedeUserID','')}"

# 看 PiliPlus 源码里换的粉版 access_key 是什么 appkey 以及 QualityUnlockService 用什么 token
tpath = os.path.join('D:/个人github项目/PiliPlus定制版/可复用脚本', 'token_store.json')
pink_tok = json.load(open(tpath))['access_token'] if os.path.exists(tpath) else None
print('has pink_tok in token_store:', bool(pink_tok), 'has hd_key:', bool(cred.get('hd_access_key')))

ch = grpc.secure_channel('grpc.biliapi.net:443', grpc.ssl_channel_credentials())
UNITE = '/bilibili.app.playerunite.v1.Player/PlayViewUnite'

# 找出流里 segment_video / dash_video / base_url 的真实字段结构
def dump_streams(raw):
    top = parse_fields(raw)
    vi = parse_fields(top.get(1, [b''])[0])
    out_v, out_a = [], []
    for st_b in vi.get(5, []):
        st = parse_fields(st_b)
        si = parse_fields(st.get(1, [b''])[0])
        q = si.get(1, [0])[0]
        desc = as_str(si.get(3, [b''])[0] or b'')
        need_vip = bool(si.get(6, [0])[0])
        for kind_f, kind in ((2, 'dash_video'), (3, 'seg_video')):
            for blob in st.get(kind_f, []):
                d = parse_fields(blob)
                # 收集该子消息下所有 url 字符串（field 1 或嵌套）
                urls = []
                def walk(bb):
                    for ff, vv in parse_fields(bb).items():
                        for x in vv:
                            if isinstance(x, bytes):
                                ss = as_str(x)
                                if ss.startswith('http'): urls.append(ss)
                                else: walk(x)
                walk(blob)
                codec = d.get(4, [0])[0]
                out_v.append((q, desc, need_vip, kind, codec, urls))
    for ab in vi.get(6, []):
        urls = []
        def walk_a(bb):
            for ff, vv in parse_fields(bb).items():
                for x in vv:
                    if isinstance(x, bytes):
                        ss = as_str(x)
                        if ss.startswith('http'): urls.append(ss)
                        else: walk_a(x)
        walk_a(ab)
        out_a.append(urls)
    return vi.get(1, [0])[0], out_v, out_a, top

def probe(url):
    out = {}
    for tag_h, (ua, ref) in {'pinkUA_noRef': (PINK_UA, None), 'pcUA_biliRef': (PC_UA, f'https://www.bilibili.com/video/{BVID}')}.items():
        h = {'User-Agent': ua, 'Range': 'bytes=0-1023'}
        if ref: h['Referer'] = ref
        try:
            r = s.get(url, headers=h, stream=True, timeout=12)
            ch_ = r.raw.read(64)
            cr = r.headers.get('Content-Range', '')
            out_v = f'{r.status_code}(CR_total={cr.split("/")[-1] if "/" in cr else "-"})'
            out[tag_h] = out_v
            r.close()
        except Exception as e:
            out[tag_h] = f'ERR:{type(e).__name__}'
        time.sleep(0.35)
    return res or out

combos = [
    ('HDkey_qn125_fn4080_trial1', cred.get('hd_access_key'), True, 125, 4080, 1, None),
    ('PinkTok_qn125_fn4080_trial1', pink_tok, True, 125, 4080, 1, None),
    ('HDkey_qn116_fn4048_codec2_trial1', cred.get('hd_access_key'), True, 116, 4048, 1, 2),
    ('NoKey_Cookie_qn125_fn4080_trial1', None, True, 125, 4080, 1, None),
]
all_u = set()
for name, k, pink, qn, fnval, trial, codec in combos:
    hdrs = grpc_headers(k, buvid, pink=pink, wifi=1, cookie=(cookie_hdr if not k else None))
    body = build_unite_req(AID, CID, qn=qn, fnval=fnval, fourk=True, force_host=2, is_trial=bool(trial), prefer_codec=codec, bvid=BVID)
    method = ch.unary_unary(UNITE, request_serializer=lambda x: x, response_deserializer=lambda x: x)
    try:
        resp = method(body, metadata=[(kk, __import__('base64').b64decode(vv) if kk.endswith('-bin') else vv) for kk, vv in hdrs.items() if vv and kk != 'content-type'], timeout=15)
    except Exception as e:
        print(name, 'gRPC ERR', e)
        continue
    curq, vs, aus, top = dump_streams(resp)
    print(f'\n[{name}] cur_q={curq} streams={len(vs)} audio_lists={len(aus)} top_fields={sorted(top.keys())}')
    for (q, desc, nv, kind, cd, urls) in vs:
        print(f'  V q={q}({desc}) needVip={nv} kind={kind} codec={cd} url_count={len(urls)}')
        if urls:
            u = urls[0]
            fpart = u.split('/')[-1].split('?')[0]
            host = u.split('/')[2]
            if u not in all_u:
                all_u.add(u)
                pr = probe(u)
            else:
                pr = '(cached same)'
            print(f'    host={host} file={fpart} -> {json.dumps(pr, ensure_ascii=False)}')
    for urls in aus:
        if urls:
            u = urls[0]
            if u not in all_u:
                all_u.add(u)
                pr = probe(u)
            else: pr = '(same)'
            print(f'  A file={u.split("/")[-1].split("?")[0]} host={u.split("/")[2]} -> {json.dumps(pr, ensure_ascii=False)}')
    time.sleep(0.8)

# 也测 HTTP upos 域名（VideoUtils.getCdnUrl 是否替换 mcdn 为 upos）——检查 mcdn baseUrl 对应 upos 直链
r2 = s.get('https://api.bilibili.com/x/player/playurl', params={'bvid': BVID, 'cid': CID, 'qn': 80, 'fnval': 4048}, headers={'User-Agent': PC_UA, 'Referer': 'https://www.bilibili.com/'}, cookies=ck, timeout=10).json()
for v in (r2.get('data', {}).get('dash', {}).get('video') or []):
    bu = v.get('backupUrl') or v.get('backup_url') or []
    for bu_url in bu[:1]:
        print('HTTP backupUrl host:', bu_url.split('/')[2], bu_url.split('/')[-1].split('?')[0], json.dumps(probe(bu_url), ensure_ascii=False))