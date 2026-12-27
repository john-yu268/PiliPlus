import 'package:PiliPlus/http/browser_ua.dart';
import 'package:PiliPlus/http/loading_state.dart';
import 'package:PiliPlus/http/video.dart';
import 'package:PiliPlus/models/common/account_type.dart';
import 'package:PiliPlus/models/common/video/base_quality.dart';
import 'package:PiliPlus/models/common/video/video_decode_type.dart';
import 'package:PiliPlus/models/common/video/video_type.dart';
import 'package:PiliPlus/models/video/play/url.dart';
import 'package:PiliPlus/models_new/download/bili_download_entry_info.dart';
import 'package:PiliPlus/models_new/download/bili_download_media_file_info.dart';
import 'package:PiliPlus/services/quality_unlock_service.dart';
import 'package:PiliPlus/utils/accounts.dart';
import 'package:PiliPlus/utils/quality_unlock_proto.dart';
import 'package:PiliPlus/utils/storage_pref.dart';
import 'package:PiliPlus/utils/video_utils.dart';
import 'package:collection/collection.dart';

abstract final class DownloadHttp {
  static const String referer = "https://www.bilibili.com/";
  static const String userAgent = "Bilibili Freedoooooom/MarkII";

  static const String unlockUserAgent = PlayViewUniteCodec.pinkUa;

  /// 按流来源给出下载请求头：
  /// - 解锁流（PlayViewUnite）：必须粉版 UA 且不带 Referer（空/省略 Referer 均 206，带 B 站 Referer 会 403）；
  /// - 普通 HTTP 流：浏览器 PC UA + B 站 Referer（实测 upos / mcdn / mountaintoys 均 206）。
  static Map<String, String> headersForStream(bool isUnlockStream) => isUnlockStream
      ? const {'user-agent': unlockUserAgent}
      : const {'user-agent': BrowserUa.pc, 'referer': referer};

  /// 根据视频轨是否来自解锁接口挑选同源音轨候选列表。
  /// 返回候选列表与音轨来源（最终请求头仍按实际选中的 [AudioItem.isUnlockStream] 生成）。
  static ({List<AudioItem> candidates, bool isUnlockAudio}) audioCandidatesFor(
    PlayUrlModel response, {
    required bool isUnlockVideo,
  }) {
    final dashAudio = response.dash?.audio ?? const <AudioItem>[];
    final backups = response.httpAudioBackups;
    final httpAudios = backups != null
        ? <AudioItem>[for (final list in backups.values) ...list]
        : dashAudio.where((a) => !a.isUnlockStream).toList();

    if (isUnlockVideo) {
      final unlockAudios = dashAudio.where((a) => a.isUnlockStream).toList();
      if (unlockAudios.isNotEmpty) {
        return (candidates: unlockAudios, isUnlockAudio: true);
      }
      if (httpAudios.isNotEmpty) {
        return (candidates: httpAudios, isUnlockAudio: false);
      }
      return (candidates: dashAudio, isUnlockAudio: false);
    }

    if (httpAudios.isNotEmpty) {
      return (candidates: httpAudios, isUnlockAudio: false);
    }
    return (candidates: dashAudio, isUnlockAudio: false);
  }

  static Future<BiliDownloadMediaInfo> getVideoUrl({
    required BiliDownloadEntryInfo entry,
    SourceInfo? source,
    PageInfo? pageData,
    EpInfo? ep,
  }) async {
    final isLogin = Accounts.get(AccountType.video).isLogin;
    final res = await VideoHttp.videoUrl(
      avid: entry.avid,
      bvid: entry.bvid,
      cid: entry.cid,
      seasonId: entry.seasonId,
      epid: ep?.episodeId,
      qn: entry.preferedVideoQuality,
      tryLook: !isLogin && Pref.p1080,
      videoType: switch (ep?.from) {
        'pugv' => VideoType.pugv,
        != null when isLogin => VideoType.pgc,
        _ => VideoType.ugc,
      },
      voiceBalance: true,
    );
    if (res case Success(:final response)) {
      final dash = response.dash;

      // segments
      if (ep != null) entry.segments = response.clipInfoList;
      // volume
      entry.volume = response.volume;

      if (dash != null) {
        // 尝试合并官方试看接口的完整高画质流（失败静默回退原 HTTP 流）
        if (Pref.enableUnlockQuality &&
            QualityUnlockService.canTryUnlock &&
            entry.avid > 0 &&
            entry.bvid.isNotEmpty) {
          try {
            await QualityUnlockService.mergeUnlockedStreams(
              response,
              aid: entry.avid,
              bvid: entry.bvid,
              cid: entry.cid,
            );
          } catch (_) {}
        }

        final (
          int targetQuality,
          FormatItem targetFormat,
          VideoDecodeFormatType targetDecode,
          VideoItem videoDash,
        ) = VideoUtils.findTargetVideo(
          dash.video!,
          entry.preferedVideoQuality,
          response.acceptQuality,
          response.supportFormats!,
          Pref.preferCodecs,
        );
        final videoUrl = VideoUtils.getCdnUrl(videoDash.playUrls);

        entry
          ..typeTag = targetQuality.toString()
          ..videoQuality = targetQuality
          ..preferedVideoQuality = targetQuality
          ..qualityPithyDescription =
              targetFormat.displayDesc ??
              VideoQuality.fromCode(targetQuality).shortDesc;

        Type2File? audioFile;
        final preferAudioQa = entry.preferedAudioQuality ?? Pref.defaultAudioQa;
        final audioCandidates = audioCandidatesFor(
          response,
          isUnlockVideo: videoDash.isUnlockStream,
        ).candidates;
        AudioItem? audioDash;
        if (audioCandidates.isNotEmpty) {
          audioDash = VideoUtils.findTargetAudio(
            audioCandidates,
            preferAudioQa,
          );

          entry
            ..preferedAudioQuality = audioDash.id
            ..audioQuality = audioDash.id
            ..audioQualityPithyDescription = audioDash.quality;

          final audioUrl = VideoUtils.getCdnUrl(
            audioDash.playUrls,
            isAudio: true,
          );
          audioFile = Type2File(
            id: audioDash.id,
            baseUrl: audioUrl,
            bandwidth: audioDash.bandWidth ?? 0,
            codecid: audioDash.codecid ?? 0,
            size: 0,
            md5: '',
            noRexcode: false,
            frameRate: audioDash.frameRate ?? '',
            width: audioDash.width ?? 1,
            height: audioDash.height ?? 1,
            dashDrmType: 0,
          );
          entry.hasDashAudio = true;
        }

        final Type2File videoFile;
        if (entry.audioOnly) {
          if (audioFile != null) {
            videoFile = audioFile;
            audioFile = null;
          } else {
            throw DownloadStatus.noAudioFile;
          }
        } else {
          videoFile = Type2File(
            id: videoDash.id,
            baseUrl: videoUrl,
            bandwidth: videoDash.bandWidth ?? 0,
            codecid: videoDash.codecid ?? 0,
            size: 0,
            md5: '',
            noRexcode: false,
            frameRate: videoDash.frameRate ?? '',
            width: videoDash.width ?? 1,
            height: videoDash.height ?? 1,
            dashDrmType: 0,
          );
        }

        // 以最终放入 video[] / audio[] 的具体流为准生成各自 headers（音画严格同源）
        final videoTrackIsUnlock = entry.audioOnly
            ? (audioDash?.isUnlockStream ?? false)
            : videoDash.isUnlockStream;
        final videoHeaders = headersForStream(videoTrackIsUnlock);
        final audioHeaders = audioDash == null
            ? null
            : headersForStream(audioDash.isUnlockStream);

        return Type2(
          duration: dash.duration!,
          video: [videoFile],
          audio: audioFile != null ? [audioFile] : null,
          referer: videoHeaders['referer'] ?? '',
          userAgent: videoHeaders['user-agent'],
          videoHeaders: videoHeaders,
          audioHeaders: audioHeaders,
        );
      } else {
        if (entry.audioOnly) {
          throw DownloadStatus.noAudioFile;
        }
        final first = response.durl!.first;
        final List<Type1Segment> segmentList = [
          Type1Segment(
            backupUrls: [],
            bytes: first.size ?? 0,
            duration: first.length ?? 0,
            md5: '',
            metaUrl: '',
            order: first.order ?? 0,
            url: VideoUtils.getCdnUrl(first.playUrls),
          ),
        ];
        final FormatItem? formatItem = response.supportFormats
            ?.firstWhereOrNull((e) => e.quality == response.quality);
        final String description =
            formatItem?.displayDesc ?? VideoQuality.clear480.shortDesc;
        final int targetVideoQa =
            formatItem?.quality ?? VideoQuality.clear480.code;

        entry
          ..mediaType = 1
          ..typeTag = targetVideoQa.toString()
          ..videoQuality = targetVideoQa
          ..preferedVideoQuality = targetVideoQa
          ..qualityPithyDescription = description;

        final List<Type1PlayerCodecConfig> playerCodecConfigList = [
          Type1PlayerCodecConfig(
            player: "IJK_PLAYER",
            useIjkMediaCodec: false,
          ),
          Type1PlayerCodecConfig(
            player: "ANDROID_PLAYER",
            useIjkMediaCodec: false,
          ),
        ];

        return Type1(
          from: pageData?.from ?? ep?.from,
          quality: entry.preferedVideoQuality,
          typeTag: entry.typeTag,
          description: description,
          playerCodecConfigList: playerCodecConfigList,
          segmentList: segmentList,
          parseTimestampMilli: 0,
          availablePeriodMilli: 0,
          isDownloaded: false,
          isResolved: true,
          timeLength: 0,
          marlinToken: '',
          videoCodecId: 0,
          videoProject: true,
          format: response.format!,
          playerError: 0,
          needVip: false,
          needLogin: false,
          intact: false,
          referer: referer,
          userAgent: userAgent,
        );
      }
    } else {
      throw res.toString();
    }
  }
}
