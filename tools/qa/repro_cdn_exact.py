import sys, json, time, re, faulthandler
from urllib.parse import urlsplit
faulthandler.dump_traceback_later(70, exit=True)
sys.path.insert(0, r"D:\个人github项目\PiliPlus定制版\可复用脚本")
import requests
from test_quality_unlock import parse_hive, parse_fields, as_str, fv, fb, fs
import base64, gzip

BVID = "BV1CXSLzdEu5"
PINK_UA = "Mozilla/5.0 BiliDroid/7.76.0 (bbcallen@gmail.com) os/android mobi_app/android build/7760700 channel/master"
PC_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.2 Safari/605.1.15"
s = requests.Session(); s.trust_env = False
cred = parse_hive()
ck = {"SESSDATA": cred["SESSDATA"], "bili_jct": cred.get("bili_jct",""), "DedeUserID": cred.get("DedeUserID","")}
buvid = cred.get("buvid3", "0")
vi = s.get("https://api.bilibili.com/x/web-interface/view", params={"bvid": BVID}, headers={"User-Agent": PC_UA}, timeout=8).json()
aid, cid = vi["data"]["aid"], vi["data"]["cid"]

# HTTP playurl（不加 Cookie 与加 Cookie 各测一次对比）
http_vids = {}
http_auds = {}
for use_ck in (True, False):
    r = s.get("https://api.bilibili.com/x/player/playurl", params={"bvid": BVID, "cid": cid, "qn": 125, "fnval": 4048, "fourk": 1, "try_look": 1},
              headers={"User-Agent": PC_UA, "Referer": f"https://www.bilibili.com/video/{BVID}"}, cookies=ck if use_ck else None, timeout=8).json()
    d = r.get("data") or {}
    dash = d.get("dash") or {}
    print(f"HTTP use_ck={use_ck} code={r.get('code')} q={d.get('quality')} vids={len(dash.get('video') or [])} durl={len(d.get('durl') or [])}", flush=True)
    if use_ck:
        for v in dash.get("video") or []:
            http_vids.setdefault((v["id"], v["codecid"]), v)
        for a in dash.get("audio") or []:
            http_auds[a["id"]] = a

for k in sorted(http_vids.keys(), reverse=True):
    v = http_vids[k]
    u = v["baseUrl"]
    bu = (v.get("backupUrl") or v.get("backup_url") or [""])[0]
    sp = urlsplit(u)
    print(f"HTTP_V {k} base_host={sp.netloc} base_path={sp.path[:35]}... base_os={dict(x.split('=',1) for x in sp.query.split('&') if '=' in x).get('os')}", flush=True)
    print(f"   backup0_host={urlsplit(bu).netloc} backups={len(v.get('backupUrl') or v.get('backup_url') or [])}", flush=True)

def norm_port(url):
    sp = urlsplit(url)
    if sp.port == 4483:
        return url.replace(":4483", "", 1)
    return url

def dart_get_cdn_url(urls, cdn_mode, is_audio=False):
    # 精确复刻 lib/utils/video_utils.dart
    mirror_re = re.compile(r"^https?://(?:upos-\w+-(?!302)\w+|(?:upos|proxy)-tf-[^/]+)\.(?:bilivideo|akamaized)\.(?:com|net)(?::\d{1,5})?/upgcxcode")
    mcdn_tf_re = re.compile(r"^https?://(?:(?:(?:\d{1,3}\.){3}\d{1,3}|[^/]+\.mcdn\.bilivideo\.(?:com|cn|net))(?:\:\d{1,5})?/v\d/resource)")
    if cdn_mode == "baseUrl":
        return norm_port(urls[0])
    cdn_host = {"ali": "upos-sz-mirrorali.bilivideo.com", "backupUrl": None}[cdn_mode]
    mcdn_tf, mcdn_upgcx, last = None, None, (urls[0] if urls else "")
    for url in urls:
        last = url
        if mirror_re.search(url):
            from urllib.parse import parse_qs
            q = parse_qs(urlsplit(url).query)
            if q.get("os", [""])[0] == "mcdn":
                mcdn_upgcx = url
            else:
                if cdn_mode == "backupUrl" or (is_audio and False):
                    return norm_port(url)
                return norm_port(url.replace(urlsplit(url).netloc, f"{cdn_host}:443" if False else cdn_host).replace("https://" + urlsplit(url).netloc, "https://" + cdn_host))
        if mcdn_tf_re.search(url):
            mcdn_tf = url
            continue
        if urlsplit(url).path.startswith("/upgcxcode/"):
            mcdn_upgcx = url
            continue
    if mcdn_upgcx is None:
        if mcdn_tf is None:
            return norm_port(last)
        return "https://proxy-tf-all-ws.bilivideo.com?url=" + mcdn_tf
    sp = urlsplit(mcdn_upgcx)
    host = cdn_host or "upos-sz-mirrorali.bilivideo.com"  # defaultCDNService.host ?? CDNService.ali.host
    return norm_port(f"https://{host}{sp.path}" + (f"?{sp.query}" if sp.query else ""))

def probe(url, ua, ref):
    h = {"User-Agent": ua, "Range": "bytes=0-65535"}
    if ref: h["Referer"] = ref
    t0 = time.time()
    try:
        r = s.get(url, headers=h, stream=True, timeout=(4, 5))
        cr = r.headers.get("Content-Range", "")
        chunk = next(r.iter_content(256), b"")
        r.close()
        return f"{r.status_code}/cr_end={cr.split('/')[-1] if cr else '-'}"
    except Exception as e:
        return f"ERR:{type(e).__name__}"

headers_to_test = [("PinkUA_NoRef", PINK_UA, None), ("PCUA_BiliRef", PC_UA, "https://www.bilibili.com")]

print("\n=== HTTP 低画质在不同 CDN 模式下的 URL 与可达性 ===", flush=True)
for k in [(80, 7), (80, 12), (64, 7), (64, 12)]:
    if k not in http_vids: continue
    v = http_vids[k]
    urls = [v["baseUrl"]] + (v.get("backupUrl") or [])
    for mode in ("baseUrl", "backupUrl", "ali"):
        cu = dart_get_cdn_url(urls, mode)
        # updatePlayer 只把 videoUrl 传给 CdnRetry 的第一项，videoMirrors 是 firstVideo.playUrls（原始未转换）
        res = {n: probe(cu, ua, rf) for n, ua, rf in headers_to_test}
        print(f"HTTP {k} [{mode}] url_host={urlsplit(cu).netloc} path_has_v1={"/v1/" in urlsplit(cu).path} -> {json.dumps(res, ensure_ascii=False)}", flush=True)

# PlayViewUnite
url_u = "https://app.bilibili.com/bilibili.app.playerunite.v1.Player/PlayViewUnite"
def unite(qn):
    ak = cred.get("hd_access_key")
    vod = fv(1,aid)+fv(2,cid)+fv(3,qn)+fv(4,0)+fv(5,4048)+fv(6,0)+fv(7,2)+fv(8,1)+fv(9,2)+fv(11,1)
    msg = fb(1, vod) + fs(5, BVID)
    body = b"\x00" + len(msg).to_bytes(4, "big") + msg
    meta = fs(1,ak)+fs(2,"android")+fs(3,"phone")+fv(4,7760700)+fs(5,"master")+fs(6,buvid)+fs(7,"android")
    dev = fv(1,1)+fv(2,7760700)+fs(3,buvid)+fs(4,"android")+fs(5,"android")+fs(6,"master")+fs(7,"Xiaomi")+fs(8,"2201123C")+fs(9,"13")+fs(10,"7.76.0")
    hdrs = {"content-type":"application/grpc","authorization":f"identify_v1 {ak}","x-bili-metadata-bin":base64.b64encode(meta).decode(),"x-bili-device-bin":base64.b64encode(dev).decode(),"x-bili-network-bin":base64.b64encode(fv(1,1)).decode(),"user-agent":PINK_UA}
    r = s.post(url_u, data=body, headers=hdrs, timeout=8)
    raw = r.content[5:]
    top = parse_fields(raw); vodm = parse_fields(top.get(1,[b""])[0])
    vs = []
    for sb in vodm.get(5, []):
        st = parse_fields(sb); si = parse_fields(st.get(1,[b""])[0]); dv = parse_fields(st.get(2,[b""])[0])
        bu = as_str(dv.get(1,[b""])[0])
        if bu: vs.append({"q": si.get(1,[0])[0], "codecid": dv.get(4,[0])[0], "baseUrl": bu, "backupUrl": [as_str(x) for x in dv.get(2,[])]})
    aus = []
    for ab in vodm.get(6, []):
        af = parse_fields(ab)
        aus.append({"id": af.get(1,[0])[0], "baseUrl": as_str(af.get(2,[b""])[0]), "backupUrl": [as_str(x) for x in af.get(3,[])]})
    return vs, aus

u125_v, u125_a = unite(125)
u116_v, _ = unite(116)
print(f"\n=== Unite 流（q125 n={len(u125_v)}, q116 n={len(u116_v)}）在不同 CDN 模式下 ===", flush=True)
for label, vlist in [("q125_resp", u125_v), ("q116_resp", u116_v)]:
    for v in vlist:
        urls = [v["baseUrl"]] + v["backupUrl"]
        row = {}
        for mode in ("baseUrl", "backupUrl", "ali"):
            cu = dart_get_cdn_url(urls, mode)
            row[mode] = (urlsplit(cu).netloc, {n: probe(cu, ua, rf) for n, ua, rf in headers_to_test})
        print(f"Unite[{label}] q={v["q"]} codec={v["codecid"]} raw={urlsplit(v["baseUrl"]).netloc} :: " + json.dumps(row, ensure_ascii=False), flush=True)

print("\n=== 音轨在 HTTP vs Unite、不同 CDN 模式下的可达性 ===", flush=True)
for iid, a in list(http_auds.items())[:1] + list(http_auds.items())[:1]:
    urls = [a["baseUrl"]] + (a.get("backupUrl") or [])
    for mode in ("baseUrl", "backupUrl", "ali"):
        cu = dart_get_cdn_url(urls, mode, True)
        print(f"HTTP_A id={iid} [{mode}] host={urlsplit(cu).netloc} -> " + json.dumps({n: probe(cu, ua, rf) for n, ua, rf in headers_to_test}, ensure_ascii=False), flush=True)
for a in u125_a[:2]:
    urls = [a["baseUrl"]] + a["backupUrl"]
    for mode in ("baseUrl", "backupUrl", "ali"):
        cu = dart_get_cdn_url(urls, mode, True)
        print(f"Unite_A id={a["id"]} [{mode}] host={urlsplit(cu).netloc} -> " + json.dumps({n: probe(cu, ua, rf) for n, ua, rf in headers_to_test}, ensure_ascii=False), flush=True)
