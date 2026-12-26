import 'package:PiliPlus/plugin/pl_player/models/cdn_retry.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  const url =
      'https://upos-sz-mirrorali.bilivideo.com:4483/upgcxcode/1?x=a%2bb';
  const alt = 'https://upos-sz-mirrorcos.bilivideo.com/upgcxcode/2';
  test('retry port 443 without re-encoding or mixing tracks', () {
    final r = CdnRetry(url, alt, [url, alt], [alt, url]);
    expect(
      r.advance(
        'tcp: Connection to tcp://upos-sz-mirrorali.bilivideo.com:4483 failed',
      ),
      isTrue,
    );
    expect(r.video, url.replaceFirst(':4483', ''));
    expect(r.audio, alt);
    expect(r.advance(''), isTrue);
    expect(r.video, alt);
    expect(r.advance(''), isFalse);
  });
  test(
    'no substitution on signed third-party hosts, live relays or local media',
    () {
      for (final source in [
        'https://example.com:4483/upgcxcode/1',
        'file:///x',
        'https://foo.mcdn.bilivideo.cn:4483/v1/resource/a',
      ]) {
        final retry = CdnRetry(source, null, [alt], []);
        expect(retry.advance(''), isTrue);
        expect(retry.video, source);
        expect(retry.advance(''), isFalse);
      }
    },
  );
  test('audio and video can fail on the same authority', () {
    final r = CdnRetry(url, url, [], []);
    expect(r.advance(''), isTrue);
    expect(r.video, r.audio);
    expect(r.advance(''), isFalse);
  });

  test('mcdn/mountaintoys 换源后失败时可回退到同路径原始备用 URL', () {
    const origPath =
        '/v1/resource/upgcxcode/30/02/44791170230.m4s?os=mcdn&sign=abc';
    const mcdnUrl =
        'https://xy58.mcdn.bilivideo.cn:8082$origPath';
    const pcdnMirror =
        'https://b-baaa45.edge.mountaintoys.cn/upgcxcode/30/02/44791170230.m4s?os=mcdn&sign=abc';
    // CdnRetry 只接受同 path 的原始 mirrors（避免不同文件混用），且最多尝试候选数/2次
    final r = CdnRetry(mcdnUrl, null, [mcdnUrl, pcdnMirror], const []);
    expect(r.advance('HTTP error 403'), isTrue);
    // HTTP 403 不含 tcp:// 时 matches() 放行（target==null），同文件名的备用地址可切换
    expect(r.video, pcdnMirror);

    const origUpgcx =
        'https://b-baaa45.edge.mountaintoys.cn:4483/upgcxcode/30/02/44791170230.m4s?os=mcdn&sign=abc';
    const altUpgcx =
        'https://b-baaa99.edge.mountaintoys.cn:4483/upgcxcode/30/02/44791170230.m4s?os=mcdn&sign=abc';
    final r2 = CdnRetry(origUpgcx, null, [origUpgcx, altUpgcx], const []);
    expect(r2.advance(''), isTrue);
    expect(r2.video, altUpgcx);
    // 不会改到 upos 域名上
    expect(r2.video.contains('upos-'), isFalse);
  });
}
