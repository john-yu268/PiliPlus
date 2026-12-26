import sys, json, time, socket
socket.setdefaulttimeout(6)
# 复用 repro_low_qa_bug.py 前半段网络请求
src = open(r"D:/个人github项目/PiliPlus定制版/可复用脚本/repro_low_qa_bug.py", encoding="utf-8").read()
head = src.split('print("=== HTTP video streams ===")')[0]
exec(head)
from urllib.parse import urlsplit, urlunsplit

def cdn_convert(url):
    # 复刻 VideoUtils.getCdnUrl 在 backupUrl 模式下的行为
    sp = urlsplit(url)
    if "os=mcdn" in sp.query:
        # _mCdnTfRegex 会命中带 IP 或 mcdn.bilivideo 的 /v1/resource，命中则走 proxy-tf-all-ws 包装？
        # 看 getCdnUrl 代码：mcdnTf 只有 _mCdnTfRegex 匹配才设置
        return url, "raw_mcdn"
    if sp.path.startswith("/upgcxcode/"):
        return url, "upgcxcode_first_check_later"
    return url, "other"

# 准确复刻 Dart getCdnUrl 逻辑
def dart_get_cdn_url(urls, is_audio=False):
    default_cdn = "upos-sz-mirrorali.bilivideo.com"  # 测试 ali，同时测 backupUrl
    mcdn_tf, mcdn_upgcx = None, None
    last = urls[0] if urls else ""
    import re
    mirror_re = re.compile(r"^https?://(?:upos-\w+-(?!302)\w+|(?:upos|proxy)-tf-[^/]+)\.(?:bilivideo|akamaized)\.(?:com|net)(?::\d{1,5})?/upgcxcode")
    mcdn_tf_re = re.compile(r"^https?://(?:(?:(?:\d{1,3}\.){3}\d{1,3}|[^/]+\.mcdn\.bilivideo\.(?:com|cn|net))(?::\d{1,5})?/v\d/resource)")
    for url in urls:
        last = url
        if mirror_re.search(url):
            sp = urlsplit(url)
            q = sp.query
            if "os=mcdn" in q:
                mcdn_upgcx = url
            else:
                # defaultCDNService == backupUrl -> return _normalizePort(url)
                return url.replace(":4483", "")
        if mcdn_tf_re.search(url):
            mcdn_tf = url
            continue
        if urlsplit(url).path.startswith("/upgcxcode/"):
            mcdn_upgcx = url
            continue
    if mcdn_upgcx is not None:
        sp = urlsplit(mcdn_upgcx)
        return f"https://{default_cdn}{sp.path}?{sp.query}", "replaced_host"
    return last, "last"

combos = [("UniteUA_NoRef", PINK_UA, None), ("PCUA_BiliRef", PC_UA, "https://www.bilibili.com"), ("PCUA_NoRef", PC_UA, None)]

print("=== 1. HTTP 原 URL vs getCdnUrl 转换后 URL ===", flush=True)
for q in sorted(http_by_q.keys(), reverse=True):
    for v in http_by_q[q]:
        u = v["baseUrl"]
        cu, mode = dart_get_cdn_url([u], False)
        print(f"HTTP V q={q} codec={v['codecid']} mode={mode} conv_host={urlsplit(cu).netloc} conv_path={urlsplit(cu).path[-25:]} raw={urlsplit(u).path[-25:]}", flush=True)
        print("  raw_url probes: " + json.dumps({n: probe(u, ua, rf) for n, ua, rf in combos}, ensure_ascii=False), flush=True)
        if cu != u:
            print("  cdn_url probes: " + json.dumps({n: probe(cu, ua, rf) for n, ua, rf in combos}, ensure_ascii=False), flush=True)

print("=== 2. Unite 视频流原 URL vs getCdnUrl 转换后 ===", flush=True)
seen = set()
for v in u125[2] + u116[2]:
    k = (v["q"], v["codecid"])
    if k in seen: continue
    seen.add(k)
    u = v["url"]
    cu, mode = dart_get_cdn_url([u] + v["backups"], False)
    print(f"Unite V q={v["q"]} codec={v["codecid"]} mode={mode} conv_host={urlsplit(cu).netloc} raw_host={urlsplit(u).netloc}", flush=True)
    print("  raw_url probes: " + json.dumps({n: probe(u, ua, rf) for n, ua, rf in combos}, ensure_ascii=False), flush=True)
    if cu != u:
        print("  cdn_url probes: " + json.dumps({n: probe(cu, ua, rf) for n, ua, rf in combos}, ensure_ascii=False), flush=True)

print("=== 3. 音轨对比 ===", flush=True)
for iid in sorted(http_audio.keys()):
    u = http_audio[iid]["baseUrl"]
    cu, _ = dart_get_cdn_url([u], True)
    print(f"HTTP_A id={iid} conv={cu != u} conv_host={urlsplit(cu).netloc}", flush=True)
    print("  raw: " + json.dumps({n: probe(u, ua, rf) for n, ua, rf in combos}, ensure_ascii=False), flush=True)
    if cu != u:
        print("  conv: " + json.dumps({n: probe(cu, ua, rf) for n, ua, rf in combos}, ensure_ascii=False), flush=True)
for a in u125[3]:
    u = a["url"]
    if not u: continue
    cu, _ = dart_get_cdn_url([u], True)
    print(f"Unite_A id={a["id"]} conv={cu != u} raw_host={urlsplit(u).netloc} conv_host={urlsplit(cu).netloc}", flush=True)
    print("  raw: " + json.dumps({n: probe(u, ua, rf) for n, ua, rf in combos}, ensure_ascii=False), flush=True)
    if cu != u:
        print("  conv: " + json.dumps({n: probe(cu, ua, rf) for n, ua, rf in combos}, ensure_ascii=False), flush=True)
