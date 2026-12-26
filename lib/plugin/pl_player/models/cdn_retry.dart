/// Keep the original query bytes and only use mirrors supplied for this track.
class CdnRetry {
  static final _mirror = RegExp(
    r'^https://upos-[a-z0-9-]+\.bilivideo\.com(?::4483)?/upgcxcode/',
  );

  static String standardPort(String url) =>
      _mirror.firstMatch(url)?[0]?.contains(':4483/') == true
          ? url.replaceFirst(':4483/upgcxcode/', '/upgcxcode/')
          : url;

  /// 为可安全重连的 HTTP(S) 网络流生成候选列表：
  /// - UPOS 流：在 upos 镜像（含 videoMirrors 原签名地址）间切换；
  /// - 非 UPOS（mcdn / mountaintoys 等第三方 PCDN）流：仅在原 host 与接口下发的
  ///   原始 mirror URL 之间回退（把 [url] 当前播放地址保留为首选，再尝试未经过换 host
  ///   的原始 [urls]），绝不把第三方签名 URL 硬改成其它 host。
  static Iterable<String> _alternates(String url, Iterable<String> urls) sync* {
    final seen = <String>{};
    if (_mirror.hasMatch(url)) {
      for (final candidate in [url, ...urls]) {
        if (!_mirror.hasMatch(candidate)) continue;
        final mirror = standardPort(candidate);
        if (seen.add(mirror)) yield mirror;
      }
      return;
    }
    final uri = Uri.tryParse(url);
    if (uri == null || (uri.scheme != 'http' && uri.scheme != 'https')) return;
    seen.add(url);
    for (final candidate in urls) {
      final cu = Uri.tryParse(candidate);
      if (cu == null || (cu.scheme != 'http' && cu.scheme != 'https')) continue;
      // 接受同文件名或同完整路径的备用地址（mcdn 的 /v1/resource/upgcxcode/ 与
      // 普通 upos/mountaintoys 的 /upgcxcode/ 前缀不同但文件名一致），避免跨档位/跨音轨混用
      final samePath = cu.path == uri.path;
      final sameFile = uri.pathSegments.isNotEmpty &&
          cu.pathSegments.isNotEmpty &&
          cu.pathSegments.last == uri.pathSegments.last;
      if (!samePath && !sameFile) continue;
      if (seen.add(candidate)) yield candidate;
    }
  }

  CdnRetry(
    this.video,
    this.audio,
    Iterable<String> videos,
    Iterable<String> audios,
  ) : _videos = _alternates(video, videos).iterator,
      _audios = _alternates(audio ?? '', audios).iterator;

  String video;
  String? audio;
  final Iterator<String> _videos, _audios;
  int _attempts = 0;

  String? _authority(String url) {
    final uri = Uri.tryParse(url);
    if (uri == null) return null;
    return '${uri.host}:${uri.port}';
  }

  bool advance(String error) {
    if (_attempts >= 2) return false;
    final target = RegExp(r'tcp://([^/ ]+)').firstMatch(error)?.group(1);
    bool matches(String? url) =>
        target == null || (url != null && _authority(url) == target);
    final changeVideo = matches(video) && _videos.moveNext();
    final changeAudio = matches(audio) && _audios.moveNext();
    // Preserve a single ordinary reconnect on networks with no other mirrors.
    if (!changeVideo && !changeAudio) return _attempts++ == 0;
    if (changeVideo) video = _videos.current;
    if (changeAudio) audio = _audios.current;
    _attempts++;
    return true;
  }
}
