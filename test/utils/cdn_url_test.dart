import 'package:PiliPlus/models/common/video/cdn_type.dart';
import 'package:PiliPlus/utils/video_utils.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  const cosov =
      'https://upos-sz-mirrorcosov.bilivideo.com/upgcxcode/01/video.m4s'
      '?os=cosovbv&upsig=cosov-signature';
  const akamai =
      'https://upos-hz-mirrorakam.akamaized.net/upgcxcode/01/video.m4s'
      '?os=akam&upsig=akamai-signature&hdnts=exp%3D123~hmac%3Dabc&x=one%2btwo';
  const mcdn = 'https://example.mcdn.bilivideo.cn:4483/v1/resource/video.m4s';
  const cosov4483 =
      'https://upos-sz-mirrorcosov.bilivideo.com:4483/upgcxcode/01/video.m4s'
      '?os=cosovbv&upsig=cosov-signature';

  setUp(() {
    VideoUtils.cdnService = CDNService.akamai;
    VideoUtils.disableAudioCDN = false;
  });

  test('Akamai selects its signed backup without changing any bytes', () {
    expect(VideoUtils.getCdnUrl([cosov, akamai]), akamai);
  });

  test('Akamai keeps a signed primary URL', () {
    expect(VideoUtils.getCdnUrl([akamai, cosov]), akamai);
  });

  test('Akamai finds its backup after a relay URL', () {
    expect(VideoUtils.getCdnUrl([mcdn, cosov, akamai]), akamai);
  });

  test('missing Akamai backup preserves the original primary URL', () {
    expect(VideoUtils.getCdnUrl([cosov]), cosov);
    expect(VideoUtils.getCdnUrl([mcdn, cosov]), mcdn);
  });

  test('Akamai selects the signed audio backup too', () {
    expect(VideoUtils.getCdnUrl([cosov, akamai], isAudio: true), akamai);
  });

  test('disabled audio CDN still keeps the original audio mirror', () {
    VideoUtils.disableAudioCDN = true;
    expect(VideoUtils.getCdnUrl([cosov, akamai], isAudio: true), cosov);
    expect(VideoUtils.getCdnUrl([cosov, akamai]), akamai);
  });

  test('base and backup selection retain their existing behavior', () {
    expect(
      VideoUtils.getCdnUrl([
        mcdn,
        cosov,
        akamai,
      ], defaultCDNService: CDNService.baseUrl),
      Uri.parse(mcdn).replace(port: 443).toString(),
    );
    expect(
      VideoUtils.getCdnUrl([
        mcdn,
        cosov,
        akamai,
      ], defaultCDNService: CDNService.backupUrl),
      cosov,
    );
  });

  test('other configured mirrors retain their existing behavior', () {
    expect(
      VideoUtils.getCdnUrl([cosov, akamai], defaultCDNService: CDNService.ali),
      Uri.parse(cosov).replace(host: CDNService.ali.host).toString(),
    );
  });

  test('Akamai hostname must match exactly', () {
    const lookalike =
        'https://upos-hz-mirrorakam.akamaized.net.example.com/video.m4s';
    expect(VideoUtils.getCdnUrl([cosov, lookalike, akamai]), akamai);
    expect(VideoUtils.getCdnUrl([cosov, lookalike]), cosov);
  });

  test('普通 upos 带 :4483 换 ali host 后端口为 443', () {
    const origin =
        'https://upos-sz-mirrorcos.bilivideo.com:4483/upgcxcode/01/video.m4s'
        '?os=cosbv&upsig=sig';
    final result = VideoUtils.getCdnUrl([origin], defaultCDNService: CDNService.ali);
    expect(result, Uri.parse(origin).replace(host: CDNService.ali.host, port: 443).toString());
    expect(Uri.parse(result).port, 443);
  });

  test('os=mcdn 的 upos-...:4483 兜底换源后端口为 443', () {
    const origin =
        'https://upos-sz-mirrorali.bilivideo.com:4483/upgcxcode/01/audio.m4s'
        '?os=mcdn&upsig=sig&mcdnid=123';
    final result = VideoUtils.getCdnUrl([origin], defaultCDNService: CDNService.coso1);
    expect(Uri.parse(result).host, CDNService.coso1.host);
    expect(Uri.parse(result).port, 443);
  });

  test('baseUrl 和 backupUrl 直返分支也会将 4483 规范化为 443', () {
    expect(
      VideoUtils.getCdnUrl([cosov4483], defaultCDNService: CDNService.baseUrl),
      Uri.parse(cosov4483).replace(port: 443).toString(),
    );
    expect(
      VideoUtils.getCdnUrl([cosov4483], defaultCDNService: CDNService.backupUrl),
      Uri.parse(cosov4483).replace(port: 443).toString(),
    );
  });

  test('mcdn :8082 等其他非 4483 端口保持原样不被重置', () {
    const mcdn8082 = 'https://xy116.mcdn.bilivideo.cn:8082/upgcxcode/01/video.m4s?x=1';
    // 非 _mirrorRegex 的 host 走 contains('/upgcxcode/') 分支，替换 host 时本身指定 443
    expect(
      VideoUtils.getCdnUrl([mcdn8082], defaultCDNService: CDNService.ali),
      Uri.parse(mcdn8082).replace(host: CDNService.ali.host, port: 443).toString(),
    );
    // baseUrl 直接返回且不修改 8082
    expect(
      VideoUtils.getCdnUrl([mcdn8082], defaultCDNService: CDNService.baseUrl),
      mcdn8082,
    );
  });

  test('/v1/resource/upgcxcode/ 地址不被错误替换 host 到 UPOS', () {
    const v1TypeB =
        'https://nqys06l.edge.mountaintoys.cn:8082/v1/resource/upgcxcode/96/03/a.m4s'
        '?uparams=e%2Ctrid&sign=abc&upsig=def';
    final result = VideoUtils.getCdnUrl([v1TypeB], defaultCDNService: CDNService.ali);
    expect(result, v1TypeB);
    expect(Uri.parse(result).host, 'nqys06l.edge.mountaintoys.cn');
  });

  test('akamai 原签名地址不被改端口或改 host', () {
    expect(
      VideoUtils.getCdnUrl([cosov, akamai], defaultCDNService: CDNService.akamai),
      akamai,
    );
    // 即便在 baseUrl / backupUrl 等未走 akamai 特判的分支命中 akamai 原始镜像匹配，
    // akamai 自身的签名地址在非 4483 端口下也不会被 _normalizePort 改动（除更换 host 外）
    final akamai4483 = akamai.replaceFirst('.net/', '.net:4483/');
    expect(
      VideoUtils.getCdnUrl([akamai4483], defaultCDNService: CDNService.akamai),
      akamai4483,
    );
  });
}
