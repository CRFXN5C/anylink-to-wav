# 第三方依赖与许可

[返回快速开始](README.md) · [版本、地址和 SHA-256](dependencies.lock.json) · [GitHub Release](https://github.com/CRFXN5C/anylink-to-wav/releases/tag/v0.3.1)

## 包含哪些文件

本项目用独立进程调用外部工具。安装器只面向 Windows x64。Python 3.10 或更新版本由用户自行安装，其他系统请按 README 手动安装所需工具。

| 依赖 | 固定版本 | 交付方式 | 许可与源码 |
| --- | --- | --- | --- |
| yt-dlp | 2026.10.21 | 发布压缩包内含未经修改的 [PyPI wheel](https://pypi.org/project/yt-dlp/2026.10.21/)；从 Git 克隆时由安装器下载 | [Unlicense](licenses/yt-dlp.txt) · [源码](https://github.com/yt-dlp/yt-dlp/tree/2026.10.21) |
| ffmpeg、ffprobe | 9.0.2 | 从 [Gyan Windows Essentials](https://github.com/GyanD/codexffmpeg/releases/tag/9.0.2) 下载同一份 ZIP | [该构建所附 GPLv3](licenses/ffmpeg.txt) · [构建信息](https://www.gyan.dev/ffmpeg/builds/) · [FFmpeg 源码](https://ffmpeg.org/releases/ffmpeg-9.0.2.tar.xz) |
| ncmctl | 0.8.1 | 从 [上游 Release](https://github.com/chaunsin/netease-cloud-music/releases/tag/v0.8.1) 下载 | [主项目 MIT](licenses/ncmctl.txt) · [源码及 Go 依赖](https://github.com/chaunsin/netease-cloud-music/blob/v0.8.1/go.mod) |
| ncmdump | 1.5.1 | 从 [上游 Release](https://github.com/taurusxin/ncmdump/releases/tag/1.5.1) 下载 | [主项目 MIT](licenses/ncmdump.txt) · [源码](https://github.com/taurusxin/ncmdump/tree/1.5.1) · [TagLib](https://taglib.org/) |

`licenses/` 中保留各上游原文，包括 ncmdump 上游版权行里的占位文字。许可证适用范围以对应组件为准。yt-dlp 的 wheel 与其独立可执行版的授权组成不同，详见[上游说明](https://pypi.org/project/yt-dlp/2026.10.21/#license)。

Windows 三份原生 ZIP 由使用者直接从发布者获取。项目未镜像这些二进制。FFmpeg 的具体许可取决于构建选项及外部库，单独的 FFmpeg 源码不包含 Gyan 构建所用全部外部库和脚本。若另行分发安装后的原生程序，请先核对每一项的授权、版权声明和对应源码要求。参见 [FFmpeg 许可说明](https://ffmpeg.org/legal.html) 和 [GPLv3 第 6 条](https://www.gnu.org/licenses/gpl-3.0.html#section6)。

## 平台适配来源

- QQ 音乐复用 [yt-dlp QQMusicIE](https://github.com/yt-dlp/yt-dlp/blob/2026.10.21/yt_dlp/extractor/qqmusic.py)，使用原有 wheel，无新增服务。
- 汽水音乐的 `soda.py` 改编自 [ucmao/media-parser 的 QSMusicParser](https://github.com/ucmao/media-parser/blob/b333adceb2ab1c5b7e9867a59772f807efc6fbbd/src/parsers/qsmusic_parser.py)，保留 [MIT 原文](licenses/media-parser.txt)。仅使用公开音频路径，增加域名、身份与试听检查。
- 酷狗音乐参考 [FMusic 公开文档](https://github.com/czqwq/FMusic/blob/master/docs/knowledge.md) 和 [music-toolkit](https://github.com/mix9581/music-toolkit) 的链接形式，按公开页面与接口响应独立实现。没有引入这两个项目的源码、服务或二进制。

## 安装与缓存

在可信且可写的本地目录中解压，打开终端，进入脚本目录。Windows 上建议使用较短的路径。

```powershell
python install_deps.py
python ncmwav.py --check --json
python ncmwav.py --check --backend ncmctl --json
```

安装会下载约 125 MB 数据，建议保留至少 500 MB 空间，另计实际音频空间。使用系统支持的 HTTPS 网络设置，GitHub 下载可能跳转至其文件分发域名。下载后逐包验证 SHA-256，按白名单提取所需文件。完成后项目内的 `.nw-tools` 应含四个 EXE 和一个 wheel。程序用隔离的 Python 直接运行 wheel，无需安装到全局环境。安装器不会登录账号、读取 Cookie 或修改 PATH。

**工具查找顺序**为用户明确指定的 `NCMWAV_*` 路径、Windows 项目内的 `.nw-tools`、系统 PATH。不要运行来自不可信工作目录的脚本。只使用本人可写的工具与缓存目录。

### 在另一台 Windows x64 电脑离线安装

1. 在联网电脑上运行一次安装器，保留 `packages` 下与锁文件同名的四份包。
2. 把这四份包放到目标电脑同版本项目的 `packages`，或通过 `--cache` 指向它们的父目录。不要复制登录目录。
3. 运行 `python install_deps.py --offline`。指定其他缓存目录时运行 `python install_deps.py --offline --cache "./my-cache"`。此步骤不会联网，在线歌曲下载仍需要网络。

### 失败、更新与回滚

- 缓存文件缺少或哈希不符时，安装停止。确认来源后将问题包移出缓存，再联网重试。不要为绕过校验修改摘要。
- 网络错误时可以按锁文件中的 HTTPS 地址手动下载到缓存目录，再离线安装。不要直接运行未经校验的文件。
- 已存在 `.nw-tools` 时安装器拒绝覆盖。升级时将旧目录改名保留，再按新版锁文件安装。回滚时移走新目录，恢复旧目录与匹配版本的脚本。
- 卸载时移走本项目的 `.nw-tools` 和 `packages` 即可。它们与 ncmctl 保存的账号会话相互独立。旧版 ncmctl 的 TLS 风险与退出登录步骤见 [README](README.md#账号与隐私)。

## 源码与历史附件

v0.3.1 的 Windows 包直接提供 anylink-to-wav 的 Python 源码、安装器、测试、依赖清单和许可证。项目原创代码采用 [GPL-3.0-only](LICENSE)。汽水适配的上游部分保留 MIT 版权声明。软件许可不授予音乐内容的使用权。

本版的 `dependency-sources.zip` 内含 FFmpeg 9.0.2 原始 tar.xz 和分离签名，以及本项目的许可、来源说明与依赖清单。FFmpeg 源码包 SHA-256 为 `8c3850283eb25fa026482078a04051e0be17347b09ef81a0849bec15a96e002e`。可按 [FFmpeg 官方验签步骤](https://ffmpeg.org/download.html#verify) 复核。其余源码直接从上游固定版本获取，包括 [ncmctl v0.8.1](https://github.com/chaunsin/netease-cloud-music/tree/v0.8.1) 和 [ncmdump 1.5.1](https://github.com/taurusxin/ncmdump/tree/1.5.1)。

### v0.2.0 和 v0.3.0 源码选集的许可补充

旧版依赖源码附件收录了部分上游文件。以下说明补充原有声明，不改变上游授权，也不将整个选集统一授权为 MIT。

- ncmctl 的 `pkg/cookie/ascii/print.go`、`pkg/cookie/jar.go` 和 `pkg/cookie/punycode.go` 保留 The Go Authors 的版权头，适用 [Go BSD 许可全文](licenses/go-bsd.txt)（[上游](https://github.com/golang/go/blob/go1.25.0/LICENSE)）。
- ncmctl 的 `api/eapi/event.go` 标注移植自 [Music163Api-Go](https://github.com/XiaoMengXinX/Music163Api-Go)，另两个 `api/eapi/musician.go` 和 `api/weapi/musician.go` 标注移植自 [api-enhanced](https://github.com/NeteaseCloudMusicApiEnhanced/api-enhanced)。仅凭文件头无法确定这些移植内容的全部权利范围。请在进一步分发之前核实原始授权。本版不再打包这些选集。
- ncmdump 的 cJSON 和 cxxopts 保留各自文件内的 MIT 声明。原生工具的链接依赖另有适用条款。
