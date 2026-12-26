# -*- coding: utf-8 -*-
import sys, os, json, time, base64, gzip
sys.path.insert(0, r"D:\个人github项目\PiliPlus定制版\可复用脚本")
import requests
from test_quality_unlock import parse_hive, parse_fields, as_str, varint, fv, fb, fs

BVID = "BV1CXSLzdEu5"
PINK_UA = "Mozilla/5.0 BiliDroid/7.76.0 (bbcallen@gmail.com) os/android mobi_app/android build/7760700 channel/master"
PC_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.2 Safari/605.1.15"

s = requests.Session()
s.trust_env = False
cred = parse_hive()
ck = {"SESSDATA": cred["SESSDATA"], "bili_jct": cred.get("bili_jct", ""), "DedeUserID": cred.get("DedeUserID", "")}
buvid = cred.get("buvid3", "0")

vi = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID},
           headers={"User-Agent": PC_UA}, cookies=ck, timeout=15).json()
vd = vi["data"]
aid, cid = vd["aid"], vd["cid"]
print("VIEW_OK", aid, cid, flush=True)
print(f"BVID={BVID} aid={aid} cid={cid} title={vd['title']} duration={vd['duration']}s")

http_by_q = {}
http_audio = {}
for qn in (125, 80):
    r = s.get("https://api.bilibili.com/x/player/playurl",
              params={"bvid": BVID, "cid": cid, "qn": qn, "fnval": 4048, "fourk": 1, "try_look": 1},
              headers={"User-Agent": PC_UA, "Referer": f"https://www.bilibili.com/video/{BVID}"}, cookies=ck, timeout=15).json()
    d = r.get("data") or {}
    print("HTTP_DONE", qn, r.get("code"), flush=True)
    print(f"HTTP qn={qn} code={r.get('code')} quality={d.get('quality')} accept={d.get('accept_quality')}")
    dash = d.get("dash") or {}
    for v in dash.get("video") or []:
        http_by_q.setdefault(v["id"], []).append(v)
        print(f"  HTTP V q={v['id']} codec={v['codecid']} bw={v.get('bandwidth')} host={v['baseUrl'].split('/')[2]} file={v['baseUrl'].split('/')[-1].split('?')[0]}")
    for a in dash.get("audio") or []:
        http_audio[a["id"]] = a
    if d.get("durl"):
        print("  DURL!", [len(x.get("url") or "") for x in d["durl"]])
print("HTTP audio ids:", sorted(http_audio.keys()))

def parse_unite_full(raw):
    top = parse_fields(raw)
    vod = parse_fields(top.get(1, [b""])[0])
    vids = []
    for sb in vod.get(5, []):
        st = parse_fields(sb)
        si = parse_fields(st.get(1, [b""])[0])
        dv = parse_fields(st.get(2, [b""])[0])
        u = as_str(dv.get(1, [b""])[0])
        if not u: continue
        vids.append({"q": si.get(1, [0])[0], "codecid": dv.get(4, [0])[0], "bw": dv.get(3, [0])[0], "intact": si.get(8, [-1])[0], "url": u, "backups": [as_str(x) for x in dv.get(2, []) if as_str(x)]})
    auds = []
    for ab in vod.get(6, []):
        af = parse_fields(ab)
        u = as_str(af.get(2, [b""])[0])
        auds.append({"id": af.get(1, [0])[0], "url": u, "bw": af.get(4, [0])[0], "raw_keys": sorted(af.keys())})
    return vids, auds

def play_view_unite(qn, access_key):
    url = "https://app.bilibili.com/bilibili.app.playerunite.v1.Player/PlayViewUnite"
    vod = (fv(1, aid) + fv(2, cid) + fv(3, qn) + fv(4, 0) + fv(5, 4048) + fv(6, 0) + fv(7, 2) + fv(8, 1) + fv(9, 2) + fv(11, 1))
    msg = fb(1, vod) + (fs(5, BVID) if BVID else b"")
    body = b"\x00" + len(msg).to_bytes(4, "big") + msg
    meta = fs(1, access_key) + fs(2, "android") + fs(3, "phone") + fv(4, 7760700) + fs(5, "master") + fs(6, buvid) + fs(7, "android")
    dev = fv(1, 1) + fv(2, 7760700) + fs(3, buvid) + fs(4, "android") + fs(5, "android") + fs(6, "master") + fs(7, "Xiaomi") + fs(8, "2201123C") + fs(9, "13") + fs(10, "7.76.0")
    net = fv(1, 1)
    hdrs = {"content-type": "application/grpc", "authorization": f"identify_v1 {access_key}", "x-bili-metadata-bin": base64.b64encode(meta).decode(), "x-bili-device-bin": base64.b64encode(dev).decode(), "x-bili-network-bin": base64.b64encode(net).decode(), "user-agent": PINK_UA}
    print('POSTING UNITE qn', qn, flush=True)
    r = s.post(url, data=body, headers=hdrs, timeout=8)
    print('POSTED UNITE qn', qn, r.status_code, len(r.content), flush=True)
    data = r.content
    out = []
    if data and data[0] in (0, 1) and len(data) >= 5:
        off = 0
        while off + 5 <= len(data):
            ln = int.from_bytes(data[off+1:off+5], "big")
            chunk = data[off+5:off+5+ln]
            if data[off] == 1: chunk = gzip.decompress(chunk)
            out.append(chunk)
            off += 5 + ln
    if not out: out = [data]
    all_v, all_a = [], []
    for m in out:
        v, a = parse_unite_full(m)
        all_v.extend(v); all_a.extend(a)
    return r.status_code, r.headers.get("Grpc-Status"), all_v, all_a

ak = cred.get("hd_access_key")
u125 = play_view_unite(125, ak)
print(f"Unite qn=125 http={u125[0]} grpc-status={u125[1]} vids={len(u125[2])} auds={len(u125[3])}")
for v in u125[2]:
    print(f"  UNITE V q={v['q']} codec={v['codecid']} intact={v['intact']} bw={v['bw']} host={v['url'].split('/')[2]} file={v['url'].split('/')[-1].split('?')[0]}")
for a in u125[3][:4]:
    print(f"  UNITE A id={a['id']} keys={a['raw_keys']} bw={a['bw']} host={a['url'].split('/')[2] if a['url'] else None} file={a['url'].split('/')[-1].split('?')[0] if a['url'] else None}")
u116 = play_view_unite(116, ak)
print(f"Unite qn=116 http={u116[0]} grpc-status={u116[1]} vids={len(u116[2])} auds={len(u116[3])}")

def probe(url, ua, ref):
    h = {"User-Agent": ua, "Range": "bytes=0-65535"}
    if ref: h["Referer"] = ref
    try:
        r = s.get(url, headers=h, stream=True, timeout=(5, 6))
        first = next(r.iter_content(1024), b"")
        cr = r.headers.get("Content-Range", "")
        r.close()
        return f"{r.status_code}(cr={cr.split('/')[-1] if cr else '-'})"
    except Exception as e:
        return f"ERR({type(e).__name__})"

combos = [("UniteUA_NoRef", PINK_UA, None), ("UniteUA_BiliRef", PINK_UA, "https://www.bilibili.com"), ("PCUA_BiliRef", PC_UA, "https://www.bilibili.com"), ("PCUA_NoRef", PC_UA, None)]

print("=== HTTP video streams ===")
for q in sorted(http_by_q.keys(), reverse=True):
    v = http_by_q[q][0]
    print(f"HTTP q={q} file={v['baseUrl'].split('/')[-1].split('?')[0]}: " + json.dumps({n: probe(v["baseUrl"], ua, rf) for n, ua, rf in combos}, ensure_ascii=False))
    time.sleep(0.2)

print("=== Unite video streams (incl low) ===")
seen = set()
for v in u125[2] + u116[2]:
    k = (v["q"], v["codecid"])
    if k in seen: continue
    seen.add(k)
    print(f"Unite q={v['q']} codec={v['codecid']} file={v['url'].split('/')[-1].split('?')[0]}: " + json.dumps({n: probe(v["url"], ua, rf) for n, ua, rf in combos}, ensure_ascii=False))
    time.sleep(0.2)

print("=== Audio streams ===")
for iid in sorted(http_audio.keys())[:2]:
    u = http_audio[iid]["baseUrl"]
    print(f"HTTP_A id={iid} host={u.split('/')[2]}: " + json.dumps({n: probe(u, ua, rf) for n, ua, rf in combos}, ensure_ascii=False))
for a in u125[3][:2]:
    if a["url"]:
        print(f"Unite_A id={a['id']} host={a['url'].split('/')[2]}: " + json.dumps({n: probe(a["url"], ua, rf) for n, ua, rf in combos}, ensure_ascii=False))