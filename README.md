<div align="center">
    <img width="200" height="200" src="assets/images/logo/logo.png">
</div>



<div align="center">
    <h1>PiliPlus</h1>
<div align="center">

中文 | [English](README.en.md)

![GitHub repo size](https://img.shields.io/github/repo-size/bggRGjQaUbCoE/PiliPlus) 
![GitHub Repo stars](https://img.shields.io/github/stars/bggRGjQaUbCoE/PiliPlus) 
![GitHub all releases](https://img.shields.io/github/downloads/bggRGjQaUbCoE/PiliPlus/total) 
</div>
    <p>使用Flutter开发的BiliBili第三方客户端</p>
    
<img src="assets/screenshots/510shots_so.png" width="32%" alt="home" />
<img src="assets/screenshots/174shots_so.png" width="32%" alt="home" />
<img src="assets/screenshots/850shots_so.png" width="32%" alt="home" />
<br/>
<img src="assets/screenshots/main_screen.png" width="96%" alt="home" />
<br/>
</div>


<br/>

<!-- CUSTOM_FORK_DECLARATION_START -->
> **本仓库是 [PiliPlus](https://github.com/bggRGjQaUbCoE/PiliPlus) 的定制 fork（`custom` 分支），非官方发布。**
>
> **我们做了哪些修改与回馈：**
> 1. **4483 端口 CDN 播放修复与加固**：修复部分带 4483 端口的 UPOS 链接播放失败问题，规范端口到 https/443，并修复正则未匹配端口号导致误换源 403 的问题（已反馈上游：[Issue #3795](https://github.com/bggRGjQaUbCoE/PiliPlus/issues/3795)）；同时合并了社区 PR #3788 的播放线路重试逻辑，收紧 `upgcxcode` 判断避免误改 PCDN 地址。
> 2. **非大会员会员画质解锁（实验性）**：通过官方 `PlayViewUnite` 试看接口，让非大会员账号在片源本身支持的前提下使用 HDR 真彩 / 4K / 1080P60 画质（可在「设置 → 其他设置 → 解锁会员画质」开关）。实现方式参考了 BiliRoamingX 的相关思路。
> 3. **空降助手默认源更新**：默认服务器改为 `https://bsb.prts.cc` 并修复双协议握手问题。
>
> 日常持续编译与私有维护在私有仓进行，本公开 fork 主要用于向上游提交 Issue / PR、交流修复代码。版权归原项目所有，请优先支持上游官方仓库。
<!-- CUSTOM_FORK_DECLARATION_END -->

## 定制版说明（custom 分支）

本仓库是基于上游 PiliPlus `2.2.2` 的二次定制分支，最新版本 **`2.2.2+5745`**（对应 commit `1fd319405`）。

### 下载安装包

- 公开仓 Releases：https://github.com/wxz2672554287/PiliPlus/releases （tag `v2.2.2-custom.5745`）
- 私有仓 Releases：https://github.com/wxz2672554287/PiliPlus-custom/releases （tag `v2.2.2-custom.5745`）

### 核心定制功能

1. **非大会员解锁会员画质**：登录非大会员账号下解锁片源支持的 HDR 真彩（125）/ 1080P60（116）/ 4K（120）等会员画质。
2. **解锁会员画质离线下载**：下载同样支持解锁高画质，自动匹配同源音轨、使用独立请求头，并严格校验断点续传。
3. **多 CDN 下高/低画质切换修复与自动恢复**：L1 镜像候选重试 → L2 优先重拉恢复原画质 → L3 相邻非解锁画质降级。
4. **4483 端口与第三方 PCDN 修复**：保留第三方 PCDN 原始 host 与端口（如 `:4483`、`:8082`），避免误换源导致 403。
5. **空降助手优化**：默认服务器为 `bsb.prts.cc`，兼容 `h2` 与 `http/1.1` 双协议。

### 安装与覆盖升级说明

- **Windows**：直接运行安装包覆盖安装，用户数据保留。
- **Android**：使用固定签名（证书 SHA-256：`ee7f70ae8a6b9f9599199093805f20b4acf850f7128807e6f9f521dd24b653eb`，arm64 单架构），可直接覆盖旧定制版；**首次从官方原版换成本定制版需先导出数据备份，再导入恢复**（因签名证书不同需卸载原版）。
- **iOS**：IPA 为未签名包，需自行签名（自签）或使用 TrollStore 安装。

### ⚠️ 下一步计划（已知待办）

1. **CDN 切换界面的「自动测速」结果不正确**：用户实测反馈选 CDN 弹窗的自动测速数值不对（播放本身与解锁画质离线下载已手测通过）。待排查 `lib/pages/setting/widgets/select_dialog.dart` 的 `_startSpeedTest()` 与 `_handleSpeedTestError`（约 :142–250，开关为 `Pref.cdnSpeedTest` / `CDN 测速`），核对测速 URL、UA/Referer 请求头（粉版流与普通流要求不同）以及 403/超时时长统计逻辑。对应界面入口为播放器顶栏右侧 `⋮`（`IconButton(tooltip: "更多设置")`，见 `lib/pages/video/widgets/header_control.dart:1764`、`lib/pages/video/view.dart:641`）。
2. **自动化 GUI 测试点不到「更多设置」按钮的问题**：「更多设置」是播放器控制栏内的 `IconButton`（图标 `Icons.more_vert_outlined`），只有 `tooltip` 没设显式语义 label，且播放器控制栏默认几秒后隐藏导致不在无障碍树里，自动化脚本因此找不到/点不中。后续考虑给关键按钮补显式 `Semantics` 标签（不影响合并布局）或在测试中先展开控制栏再按坐标点击。

---

## 适配平台

- [x] Android
- [x] iOS
- [x] Pad
- [x] Windows
- [x] Linux

[![Packaging status](https://repology.org/badge/vertical-allrepos/piliplus.svg)](https://repology.org/project/piliplus/versions)

## refactor

- [ ] gRPC [wip]
- [x] 用户界面
- [x] 其他

## feat

- [x] 编辑动态
- [x] DLNA 投屏
- [x] 离线缓存/播放
- [x] 移动端支持点击弹幕悬停，点赞、复制、举报 by [@My-Responsitories](https://github.com/My-Responsitories)
- [x] 播放音频
- [x] 跳过番剧片头/片尾
- [x] 安卓端 `loudnorm` 适配 by [@My-Responsitories](https://github.com/My-Responsitories)
- [x] Win/Mac 支持极验、短信登录 by [@My-Responsitories](https://github.com/My-Responsitories)
- [x] 视频截取动图 by [@My-Responsitories](https://github.com/My-Responsitories)
- [x] AI 原声翻译
- [x] SuperChat
- [x] 播放课堂视频
- [x] 发起投票
- [x] 发布动态/评论支持`富文本编辑`/`表情显示`/`@用户`
- [x] 修改消息设置
- [x] 修改聊天设置
- [x] 展示折叠消息
- [x] 查看用户图文
- [x] 动态话题
- [x] 直播分区
- [x] 分享`视频`/`番剧`/`动态`/`专栏`/`直播`至消息
- [x] 创建/修改/删除关注分组
- [x] 移除粉丝
- [x] 直播弹幕发送表情
- [x] 收藏夹排序
- [x] 稍后再看 ~~`未看`~~ / `未看完` / ~~`已看完`~~ 分类
- [x] WebDAV 备份/恢复设置
- [x] 保存评论/动态
- [x] 高级弹幕 by [@My-Responsitories](https://github.com/My-Responsitories)
- [x] 取消/置顶评论
- [x] 记笔记
- [x] 多账号支持 by [@My-Responsitories](https://github.com/My-Responsitories)
- [x] 屏蔽带货动态/评论
- [x] 互动视频
- [x] 发评/动态反诈
- [x] 高能进度条
- [x] 滑动跳转预览视频缩略图
- [x] Live Photo
- [x] 复制/移动/排序收藏夹/稍后再看视频
- [x] 超分辨率
- [x] 合并弹幕
- [x] 会员彩色弹幕
- [x] 播放全部/继续播放/倒序播放
- [x] Cookie登录
- [x] 显示视频分段信息
- [x] 调节字幕大小
- [x] 调节全屏弹幕大小
- [x] 收藏夹/稍后再看多选删除
- [x] 搜索用户动态
- [x] 直播弹幕
- [x] 修改头像/用户名/签名/性别/生日
- [x] 创建/编辑/删除收藏夹
- [x] 评论楼中楼查看对话
- [x] 评论楼中楼定位点击查看的评论
- [x] 评论楼中楼按热度/时间排序
- [x] 评论点踩
- [x] 私信发图
- [x] 投币动画
- [x] 取消/追番，更新追番状态
- [x] 取消/订阅合集
- [x] SponsorBlock
- [x] 显示视频完整合集
- [x] 三连动画
- [x] 番剧三连
- [x] 带图评论
- [x] 视频TAG
- [x] 筛选搜索
- [x] 转发动态
- [x] 合集图片
- [x] 删除/置顶/撤回私信
- [x] 举报用户/评论/视频/动态
- [x] 删除/发布/置顶文本/图片动态
- [x] 其他

## opt

- [x] 专栏界面
- [x] 私信界面
- [x] 收藏面板
- [x] PIP
- [x] 视频封面
- [x] 回复界面
- [x] 系统通知
- [x] 评论显示
- [x] 亮度调节
- [x] 视频播放
- [x] 视频staff
- [x] 防止bottomsheet遮挡全屏视频
- [x] 其他

## fix

- [x] 番剧分集点赞/投币/收藏
- [x] bugs

<br/>

## 功能

- [x] 推荐视频列表(app端)
- [x] 最热视频列表
- [x] 热门直播
- [x] 番剧列表
- [x] 屏蔽黑名单内用户视频
- [x] 无痕模式（播放视为未登录）
- [x] 游客模式（推荐视为未登录）

- [x] 用户相关
  - [x] 粉丝、关注用户、拉黑用户查看
  - [x] 用户主页查看
  - [x] 关注/取关用户
  - [x] 离线缓存
  - [x] 稍后再看
  - [x] 观看记录
  - [x] 我的收藏
  - [x] 站内私信
  
- [x] 动态相关
  - [x] 全部、投稿、番剧分类查看
  - [x] 动态评论查看
  - [x] 动态评论回复功能

- [x] 视频播放相关
  - [x] 双击快进/快退
  - [x] 双击播放/暂停
  - [x] 垂直方向调节亮度/音量
  - [x] 垂直方向上滑全屏、下滑退出全屏
  - [x] 水平方向手势快进/快退
  - [x] 全屏方向设置
  - [x] 倍速选择/长按2倍速
  - [x] 硬件加速（视机型而定）
  - [x] 画质选择（高清画质未解锁）
  - [x] 音质选择（视视频而定）
  - [x] 解码格式选择（视视频而定）
  - [x] 弹幕
  - [x] 字幕
  - [x] 记忆播放
  - [x] 视频比例：高度/宽度适应、填充、包含等
     
- [x] 搜索相关
  - [x] 热搜
  - [x] 搜索历史
  - [x] 默认搜索词
  - [x] 投稿、番剧、直播间、用户搜索
  - [x] 视频搜索排序、按时长筛选
    
- [x] 视频详情页相关
  - [x] 视频选集(分p)切换
  - [x] 点赞、投币、收藏/取消收藏
  - [x] 相关视频查看
  - [x] 评论用户身份标识
  - [x] 评论(排序)查看、二楼评论查看
  - [x] 主楼、二楼评论回复功能
  - [x] 评论点赞
  - [x] 评论笔记图片查看、保存

- [x] 设置相关
  - [x] 画质、音质、解码方式预设      
  - [x] 图片质量设定
  - [x] 主题模式：亮色/暗色/跟随系统
  - [x] 震动反馈(可选)
  - [x] 高帧率
  - [x] 自动全屏
  - [x] 横屏适配
- [ ] 等等

<br/>

## 下载

可以从 [Releases](https://github.com/bggRGjQaUbCoE/PiliPlus/releases) 下载，或克隆仓库拉取代码后在本地编译。

<br/>

## 声明

此项目（PiliPlus）是个人为了兴趣而开发，仅用于学习和测试，请于下载后24小时内删除。
所用API皆从官方网站收集，不提供任何破解内容。
在此致敬原作者：[guozhigq/pilipala](https://github.com/guozhigq/pilipala)
在此致敬上游作者：[orz12/PiliPalaX](https://github.com/orz12/PiliPalaX)
本仓库做了更激进的修改，感谢原作者的开源精神。

感谢使用


<br/>

## 致谢

- [bilibili-API-collect](https://github.com/SocialSisterYi/bilibili-API-collect)
- [flutter_meedu_videoplayer](https://github.com/zezo357/flutter_meedu_videoplayer)
- [media-kit](https://github.com/media-kit/media-kit)
- [dio](https://pub.dev/packages/dio)
- 等等

<br/>
<br/>
<br/>

## Star History

<a href="https://star-history.dera.page/#bggRGjQaUbCoE/PiliPlus&Date">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://star-history.dera.page/svg?repos=bggRGjQaUbCoE/PiliPlus&type=Date&theme=dark" />
   <source media="(prefers-color-scheme: light)" srcset="https://star-history.dera.page/svg?repos=bggRGjQaUbCoE/PiliPlus&type=Date" />
   <img alt="Star History Chart" src="https://star-history.dera.page/svg?repos=bggRGjQaUbCoE/PiliPlus&type=Date" />
 </picture>
</a>
