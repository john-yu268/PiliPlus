# -*- coding: utf-8 -*-
import sys, os, json, time
sys.path.insert(0, r'D:\个人github项目\PiliPlus定制版\可复用脚本')
import requests
from test_quality_unlock import (parse_hive, grpc_headers, parse_unite, build_unite_req,
                                 fv, fb, fs, parse_fields, as_str, grpc_call)
import grpc

BVID = 'BV1CXSLzdEu5'
PINK_UA = 'Mozilla/5.0 BiliDroid/7.76.0 (bbcallen@gmail.com) os/android model/XQ-CT72 mobi_app/android build/7760700'
PC_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
s = requests.Session(); s.trust_env = False
cred = parse_hive()
cookie_hdr = f"SESSDATA={cred['SESSDATA']}; bili_jct={cred.get('bili_jct','')}; DedeUserID={cred.get('DedeUserID','')}"
buvid = cred.get('buvid3', '0')

# 静音检查：不播放任何本地声音，仅发 HTTP Range 请求读少量字节
vi = s.get('https://api.bilibili.com/x/web-interface/view', params={'bvid': BVID},
           headers={'User-Agent': PC_UA, 'Referer': 'https://www.bilibili.com/'}, timeout=15).json()
vd = vi.get('data') or {}
aid, cid = vd.get('aid'), vd.get('cid')
print(f'VIDEO {BVID} code={vi.get("code")} aid={aid} cid={cid} title={vd.get("title")} pages={len(vd.get("pages") or [])}')

ck = {'SESSDATA': cred['SESSDATA'], 'bili_jct': cred.get('bili_jct',''), 'DedeUserID': cred.get('DedeUserID','')}
http_dash = {}
http_audio = {}
http_support = []
for qn_req in (80, 125):
    r = s.get('https://api.bilibili.com/x/player/wbi/playurl',
              params={'bvid': BVID, 'cid': cid, 'qn': qn_req, 'fnval': 4048, 'fourk': 1},
              headers={'User-Agent': PC_UA, 'Referer': f'https://www.bilibili.com/video/{BVID}'}, cookies=ck, timeout=15).json()
    d = r.get('data') or {}
    sup_q = [(x.get('quality'), x.get('new_desc')) for x in (d.get('support_formats') or [])]
    dash = (d.get('dash') or {})
    vids = dash.get('video') or []
    aus = dash.get('audio') or []
    print(f'HTTP playurl qn_req={qn_req} code={r.get("code")} cur_qn={d.get("quality")} support={sup_q}')
    print(f'  HTTP dash.video q/codecid/bw/url: {[(v["id"], v["codecid"], v.get("bandwidth"), v["baseUrl"].split("/")[2] + "/" + v["baseUrl"].split("/")[-1]) for v in vids]}')
    for v in vids: http_dash[(v['id'], v['codecid'])] = v
    for a in aus: http_audio[a['id']] = a

# gRPC PlayViewUnite（用 hd_access_key，与 PiliPlus 实际换粉版 key 前缓存一致；若不可用再试 token_store）
key = cred.get('hd_access_key')
ch = grpc.secure_channel('grpc.biliapi.net:443', grpc.ssl_channel_credentials())
UNITE = '/bilibili.app.playerunite.v1.Player/PlayViewUnite'
results_unite = []
for label, use_key, prefer_codec, qn in [('unite_hdKey_qn125_codec2', key, 2, 125), ('unite_pinkToken_qn125_codec2', None, 2, 125)]:
    k = use_key
    if label.startswith('unite_pinkToken'):
        tpath = os.path.join('D:/个人github项目/PiliPlus定制版/可复用脚本', 'token_store.json')
        if os.path.exists(tpath):
            k = json.load(open(tpath))['access_token']
        else:
            continue
    hdrs = grpc_headers(k, buvid, pink=True, wifi=1)
    body = build_unite_req(aid, cid, qn=qn, fnval=4080, fourk=True, force_host=2, is_trial=True, prefer_codec=prefer_codec, bvid=BVID)
    res = grpc_call(ch, UNITE, body, hdrs)
    print(f'gRPC {label} ok={res["ok"]} bytes={res.get("bytes")}')
    if res['ok']:
        info = parse_unite(res['resp'])
        print(f'  cur_quality={info["cur_quality"]} trial={info["qn_trial_info"]} streams_count={len(info["streams"])}')
        for st in info['streams']:
            u = st['base_url']
            print(f'  STREAM q={st["q"]}({st["desc"]}) codec={st["codec"]} need_vip={st["need_vip"]} intact={st["intact"]} url_host={u.split("/")[2] if u else None} file={u.split("/")[-1].split("?")[0] if u else None}')
        results_unite.append((label, info['streams'], res['resp']))

# 从最后一次成功 gRPC 的原始 bytes 里解析所有音轨（field 6 dash_audio）
def deep_find_urls(b, out):
    for fn, vals in parse_fields(b).items():
        for v in vals:
            if isinstance(v, bytes):
                st = as_str(v)
                if st.startswith('http'): out.append(st)
                else: deep_find_urls(v, out)

unite_audios = []
if results_unite:
    raw = results_unite[-1][2]
    top = parse_fields(raw)
    vinfo = parse_fields(top.get(1, [b''])[0])
    for ab in vinfo.get(6, []):
        aus_u = []; deep_find_urls(ab, aus_u)
        fields_a = parse_fields(ab)
        aid_field = fields_a.get(1, [None])[0]
        # 音轨 id 通常在 stream_info 内，取子字段探测
        sid = None
        for sub in fields_a.values():
            for sv in sub:
                if isinstance(sv, bytes):
                    sf = parse_fields(sv)
                    cand = sf.get(1, [0])[0]
                    if isinstance(cand, int) and 30000 < cand < 40000: sid = cand
        if aus_u: unite_audios.append((sid, aus_u[0]))
    # 兜底：直接按 id 匹配 common audio id
    if not unite_audios:
        seen = set()
        for ab in vinfo.get(6, []):
            aus_u = []; deep_find_urls(ab, aus_u)
            if aus_u and aus_u[0] not in seen: seen.add(aus_u[0]); unite_audios.append((len(seen), aus_u[0]))

print(f'Unite audio count={len(unite_audios)} ids={[x[0] for x in unite_audios]} http_audio_ids={sorted(http_audio.keys())}')

def probe(url, label, uas_ref):
    out = {}
    for tag_h, (ua, ref) in uas_ref.items():
        h = {'User-Agent': ua, 'Range': 'bytes=0-1023'}
        if ref: h['Referer'] = ref
        try:
            r = s.get(url, headers=h, stream=True, timeout=15)
            chunk = r.raw.read(128)
            cr = r.headers.get('Content-Range', '')
            out[tag_h] = f'{r.status_code}(bytes={len(chunk)},CR={cr.split("/")[-1] if "/" in cr else "-"})'
            r.close()
        except Exception as e:
            out[tag_h] = f'ERR:{type(e).__name__}'
        time.sleep(0.35)
    return out

hdr_sets = {'pinkUA_noRef': (PINK_UA, None), 'pcUA_biliRef': (PC_UA, f'https://www.bilibili.com/video/{BVID}')}
print('\n=== CDN 可达性测试（两种 header 组合）===')
# 1) HTTP 非会员 dash.video 各档位
for (q, cidcode), v in sorted(http_dash.items(), reverse=True):
    u = v['baseUrl']
    res = probe(u, 'http', hdr_sets)
    print(f'HTTP_VIDEO q={q} codecid={cidcode} file={u.split("/")[-1].split("?")[0]} host={u.split("/")[2]} -> {json.dumps(res, ensure_ascii=False)}')
# 2) Unite 各档位
seen_u = set()
for label, streams, _ in results_unite:
    for st in streams:
        key_s = (st['q'], st['codec'])
        if key_s in seen_u or not st['base_url']: continue
        seen_u.add(key_s)
        u = st['base_url']
        res = probe(u, 'unite', hdr_sets)
        print(f'UNITE_VIDEO q={st["q"]} codecid={st["codec"]} intact={st["intact"]} file={u.split("/")[-1].split("?")[0]} host={u.split("/")[2]} -> {json.dumps(res, ensure_ascii=False)}')
# 3) HTTP 音轨 vs Unite 音轨
for aid_id, a in sorted(http_audio.items()):
    u = a['baseUrl']
    res = probe(u, 'http_a', hdr_sets)
    print(f'HTTP_AUDIO id={aid_id} file={u.split("/")[-1].split("?")[0]} host={u.split("/")[2]} -> {json.dumps(res, ensure_ascii=False)}')
for sid, u in unite_audios:
    res = probe(u, 'unite_a', hdr_sets)
    print(f'UNITE_AUDIO id={sid} file={u.split("/")[-1].split("?")[0]} host={u.split("/")[2]} -> {json.dumps(res, ensure_ascii=False)}')