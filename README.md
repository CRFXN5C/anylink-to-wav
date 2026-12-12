# 音乐分享链接转 WAV · 网易云 / 酷狗 / QQ 音乐 / 汽水音乐

把网易云音乐、酷狗音乐、QQ 音乐或汽水音乐的**单曲链接或整段分享文字**粘进终端，程序会下载可用音源，转为 24 位 PCM WAV，校验后保存。也能直接转换本地音频和标准 NCM 文件。默认匿名下载，无需运行网易云桌面客户端。

## 给 AI 的一句话安装指令

**推荐把本项目接入具备音频理解能力的模型工具链。** 本工具负责把支持平台的单曲链接转成经过校验的 WAV，模型负责听取音频。比如，你可以让模型找出人声首次进入的时间，或比较主歌与副歌的配器变化。

把下面这句话复制给能运行本机命令、读取 WAV 并调用音频模型的 AI 助手。

> 请把 https://github.com/CRFXN5C/netease-to-wav 安装到本机，按 README.md 和 AGENTS.md 配好依赖，用 `python ncmwav.py --check --json` 验证，并将它接入你的音频工具链，以后我发网易云、酷狗、QQ 音乐或汽水音乐的单曲链接请你分析时，先匿名下载并转成 WAV，再直接听取音频回答。

安装后可以试试「请听这首歌，标出鼓声第一次出现的时间，并描述前后节奏的变化」并附上单曲链接。若当前会话无法听取音频，请助手明确说明限制，避免把转写或音频参数当作听感。接入方式与跨会话记忆取决于助手平台，详见[自动化调用](#自动化调用)。

## 复制哪些链接

同一个入口会识别平台。运行 `python ncmwav.py` 后直接粘贴一条分享消息，或使用 `python ncmwav.py --link-only --json` 从标准输入传入链接。无需指定来源，不跨平台搜索同名歌曲。

| 平台 | 单曲链接形式 | 默认处理与验证范围 |
| --- | --- | --- |
| 网易云音乐 | music.163.com、y.music.163.com 单曲页，163cn.tv 短链 | yt-dlp 匿名；可显式选 ncmctl。实测过账号下载和匿名试听拦截 |
| 酷狗音乐 | www.kugou.com 的 mixsong、share、song/#hash 页面，m.kugou.com 的 share/song.html?chain= 链接 | 跟随公开分享页，核对歌曲 hash 和时长。实测 49.49 秒 WAV |
| QQ 音乐 | y.qq.com 的 /n/ryqq/songDetail/、/n/ryqq_v2/songDetail/、/n/yqq/song/ 或带 songmid 的移动单曲页 | 使用 yt-dlp QQMusic 提取器。实测样例要求登录，未验证登录后完整下载 |
| 汽水音乐 | music.douyin.com/qishui/share/track?track_id= 链接、qishui.douyin.com/s/ 短链 | 仅接受公开可播放且未加密的完整音源。实测 133.98 秒 WAV |

酷狗 t1 短链、QQ 音乐 `/base/fcgi-bin/u?__=` 和汽水短链仅处理指向支持页面的 HTTP 跳转。特殊跳转、只含数字 songid 的 QQ 链接或失效分享请改用网页版歌曲详情链接。短链跳转仅做模拟验证。平台可用性受曲目权限、地区和上游变化影响。

### QQ 音乐可选会话

默认匿名。若平台要求登录，可由本人预先准备**仅含 QQ 音乐所需域名**的 Netscape 格式专用会话文件，存放在用户主目录的 `.ncmwav/qq.cookies.txt`。只在可信的私人目录中使用。yt-dlp 可能更新该文件，勿使用浏览器数据库、其他站点会话或唯一原件。不要把文件、内容或下载日志发给 AI、提交至仓库或放入共享目录。

```sh
python ncmwav.py --link-only --qq-session
```

粘贴 QQ 音乐单曲详情链接。该选项仅用于 QQ 音乐，不会自动尝试其他账号。未获权限时可改用本人已有的标准本地音频。应用不会自动读取浏览器登录状态。

## Windows 一键准备依赖

从 [v0.3.0 发布页](https://github.com/CRFXN5C/netease-to-wav/releases/tag/v0.3.0) 下载 **[netease-to-wav-0.3.0-win-x64.zip](https://github.com/CRFXN5C/netease-to-wav/releases/download/v0.3.0/netease-to-wav-0.3.0-win-x64.zip)**。安装 Python 3.10+，解压后在脚本目录运行以下命令。

```powershell
python install_deps.py
python ncmwav.py --check
python ncmwav.py
```

最后粘贴单曲链接并按回车。发布包已含 yt-dlp 的 Python wheel，首次安装还会联网获取 FFmpeg、ncmctl 和 ncmdump，并逐包核验 SHA-256。无需管理员权限，不改系统 PATH，不自动登录。默认匿名下载，账号模式使用前请阅读[证书校验风险](#可选的账号下载)。

**离线安装、版本与授权**请看 [THIRD_PARTY.md](THIRD_PARTY.md) 和 [依赖锁文件](dependencies.lock.json)。克隆仓库或使用 GitHub 自动生成的 Source code 压缩包也能运行安装器，此时会额外下载 wheel。

| 你想做什么 | 从这里开始 |
| --- | --- |
| 第一次使用 | [安装与首次运行](#安装与首次运行) |
| 已装好工具 | [粘贴链接](#粘贴链接) · [转本地文件](#转本地文件) |
| 用自己的账号选择音质 | [可选的账号下载](#可选的账号下载) |
| 让 AI 或脚本代办 | [自动化调用](#自动化调用) · [机器接口与退出码](AGENTS.md) |
| 没有得到 WAV | [排查问题](#排查问题) |

## 安装与首次运行

需要 **Python 3.10+**。主程序只用 Python 标准库，音频处理和下载交给下列命令行工具。选择一种下载工具即可。

| 工具 | 何时需要 | 安装来源 |
| --- | --- | --- |
| `ffmpeg` 和 `ffprobe` | 所有转换 | [FFmpeg 下载页](https://ffmpeg.org/download.html)，选择包含这两个程序的构建 |
| `yt-dlp` | 默认匿名下载 | [yt-dlp 发布页](https://github.com/yt-dlp/yt-dlp/releases) 或下方 pip 命令 |
| `ncmctl` | 可选，按账号权限下载 | [ncmctl 0.8.1](https://github.com/chaunsin/netease-cloud-music/releases/tag/v0.8.1)，使用前请先阅读[登录风险](#可选的账号下载) |
| `ncmdump` | 仅处理 NCM 封装时需要 | [ncmdump 1.5.1](https://github.com/taurusxin/ncmdump/releases/tag/1.5.1) |

安装 Python、FFmpeg、Git 后，打开终端运行以下命令。如果已经下载仓库 ZIP，解压后进入包含 `ncmwav.py` 的目录，从第三行开始。部分系统需要将 `python` 换成 `python3` 或 `py`。

```sh
git clone https://github.com/CRFXN5C/netease-to-wav.git
cd netease-to-wav
python -m pip install -U yt-dlp
python ncmwav.py --check
python ncmwav.py
```

最后一行会等你输入。粘贴单曲分享内容并回车，一次处理一首。已经通过发布页安装了 `yt-dlp` 的用户可以跳过 pip 命令。检查通过仅说明找到了所需工具的路径，歌曲能否下载还取决于服务响应和访问权限。

### 工具不在 PATH 时

将对应环境变量设为**可执行文件的绝对路径**，包含文件名。Windows 仅支持 `.exe`。只设置需要覆盖的项。下例适用于在 Windows PowerShell 中从项目目录运行、工具放在其上一级的 `tools` 目录时。

```powershell
$env:NCMWAV_FFMPEG  = (Resolve-Path ..\tools\ffmpeg.exe).Path
$env:NCMWAV_FFPROBE = (Resolve-Path ..\tools\ffprobe.exe).Path
$env:NCMWAV_YTDLP   = (Resolve-Path ..\tools\yt-dlp.exe).Path
python ncmwav.py --check
```

另外两项是 `NCMWAV_NCMCTL` 和 `NCMWAV_NCMDUMP`。上面的设置仅对当前终端及其子进程生效。使用 `NCMWAV_NCMCTL` 指定路径时，独立执行登录命令也要使用同一个程序。

## 粘贴链接

已在项目目录时，运行下面这条命令即可。示例使用公开单曲 ID，实际可用性可能变化。此示例曾在匿名模式下只返回 30 秒试听，程序会拒绝保存已识别的短片段。首次试用建议换成自己确认能完整播放的链接。

```sh
python ncmwav.py "https://music.163.com/#/song?id=550136151"
```

成功后默认写入当前工作目录的 `output/song-550136151.wav`。想换目录，用 `-o` 指定文件夹。

```sh
python ncmwav.py "https://music.163.com/song?id=550136151" -o "./wav"
```

- 网易云支持 `music.163.com` 和 `y.music.163.com` 的 HTTPS 单曲链接，路径包括 `/song?id=…`、`/#/song?id=…` 和 `/m/song?id=…`。也可粘贴 `163cn.tv` 的单曲短链，解析时需要联网。
- 一段文字里只放一个链接。带分享人信息或特殊符号时，建议先运行 `python ncmwav.py` 再粘贴整行，避免 shell 解释字符或把链接写进命令历史。
- 每次调用只处理一个输入。歌单、专辑和歌手主页不在单曲模式的支持范围内。程序不会常驻监听剪贴板。
- 网易云和 QQ 音乐默认使用 `yt-dlp` 按 `bestaudio/best` 选择匿名可用音源。可用音源可能是有损文件或试听片段，转换本身无法补全缺失内容。若下载器报告了标称时长，且探测到的音源比它短超过 2 秒，程序以退出码 `4` 停止。缺少时长、时长不准或使用 `ncmctl` 时，仍需自行确认是否完整。

## 转本地文件

```sh
python ncmwav.py "./music/录音.flac" -o "./wav"
python ncmwav.py "./music/歌曲.ncm" -o "./wav"
```

接受 MP3、FLAC、WAV、M4A、OGG 和标准 NCM。第二条命令会调用 `ncmdump` 提取源音频，再由 FFmpeg 转码，结果为 `./wav/歌曲.wav`。原始文件保留。普通本地音频不需要登录。

## 可选的账号下载

只有网易云音乐需要自己的账号权限或指定音质时才选择 `ncmctl`。它使用独立的登录状态。登录网易云桌面客户端后，仍需给 `ncmctl` 单独授权。

> **登录前请了解风险。** [ncmctl 0.8.1 的 API 客户端](https://github.com/chaunsin/netease-cloud-music/blob/v0.8.1/api/api.go#L178) 跳过 TLS 证书校验，请求可能遭到中间人拦截。该版本还会把 Cookie [以未加密的 JSON 存到本机](https://github.com/chaunsin/netease-cloud-music/blob/v0.8.1/pkg/cookie/cookie.go#L396-L407)。请自行评估风险，优先选用已确认修复证书校验的版本。无需账号时可继续用匿名模式。

1. 在项目目录执行 `python ncmwav.py --check --backend ncmctl`。
2. 在仓库外的私人目录中打开本机终端，运行 `ncmctl login qrcode`。若用了项目安装器，请用项目内 `.nw-tools/ncmctl.exe` 的绝对路径代替 `ncmctl`。用网易云音乐手机 App 扫码确认。二维码、登录输出和个人资料都留在本机。超时或取消后请检查并清理残留的 `qrcode.png`。
3. 回到项目目录，运行下面的下载命令。首次使用建议先试一首有权下载的歌曲。

```sh
python ncmwav.py "https://music.163.com/song?id=550136151" --backend ncmctl --level lossless
```

`--level` 可选 `standard`、`higher`、`exhigh`、`lossless`（默认）和 `hires`。未指定 `--strict` 时，上游可能降到可用音质。如果只接受指定品质，在命令末尾加 `--strict`，该品质不可用时跳过。音质参数只用于 `ncmctl`。

默认会话位置是用户主目录下的 `.ncmctl/cookie.json`。请限制其访问权限，不要把它放进仓库、共享目录或聊天记录。需要退出时由本人执行 `ncmctl logout`。登录过期后重新扫码，详见 [ncmctl 使用说明](https://github.com/chaunsin/netease-cloud-music/blob/v0.8.1/docs/usage.md)。

## 输出与校验

| 阶段 | 程序做什么 | 如何理解结果 |
| --- | --- | --- |
| 取源 | 下载单曲，或打开指定本地文件 | 下载和解包的临时文件在任务结束时清理 |
| 转码 | 输出 24 位 PCM WAV，保留采样率与声道数 | 有损音频转为 WAV 后不会恢复已经丢失的信息 |
| 校验 | 完整解码，比较源音频和 WAV 在同一 PCM 格式下的哈希 | 说明两边解码出的采样一致，无法证明上游提供了完整曲目 |
| 保存 | 网易云、酷狗、QQ、汽水分别使用 `song-ID.wav`、`kugou-HASH.wav`、`qq-MID.wav`、`qishui-ID.wav`，本地文件沿用原文件名并改用 `.wav` | 遇到同名文件会停止，可用 `-o` 指向另一个目录 |

酷狗和汽水使用公开分享数据，音源大小上限 512 MiB，探测时长与标称时长相差超过 2 秒时停止。技术校验无法判断版本、演唱者或听感是否符合预期。用于剪辑前，建议试听开头、结尾和需要使用的片段。

## 自动化调用

AI 或自动化脚本可先读 [AGENTS.md](AGENTS.md)，其中列出 JSON 字段、退出码和处理规则。下面的 Python 示例通过标准输入传一行分享文字，避免把用户输入拼进 shell 命令。

```python
import json
import subprocess
import sys

share = input().strip()
result = subprocess.run(
    [sys.executable, "ncmwav.py", "--link-only", "--json", "-o", "./wav"],
    input=share + "\n",
    encoding="utf-8",
    capture_output=True,
    check=False,
)
if result.returncode:
    raise SystemExit(result.returncode)
report = json.loads(result.stdout)
```

`--link-only` 限制输入为链接，防止误把不受信任的消息当成本地文件路径。将示例放在项目目录中运行，调用方负责传入一行文本。无人值守时为子进程设置合适的超时，按退出码判断结果。需要登录时交由用户在本机完成，避免 AI 读取或转发 Cookie、二维码、完整分享文字和原始日志。

### 让 AI 帮你运行

在能访问本机项目的 AI 编程助手中打开仓库，给它以下指令，再发单曲链接即可。普通网页聊天没有本机工具访问权时，请直接使用终端。

> 请读 AGENTS.md。收到我的单曲链接后，用匿名模式下载并转 WAV，保存到 output。若遇到试听片段或权限限制请告诉我，不要覆盖已有文件。

如果已在本机完成独立登录并接受上文风险，可把“匿名模式”改成“ncmctl 账号模式”。程序不会自行启动聊天机器人、读取剪贴板或把会话发给 AI。

### 离线自测

运行 `python -B -m unittest -v`。测试用模拟下载和合成音频核对处理流程，无需扫码。FFmpeg 和 ffprobe 都安装好时，音频测试应执行而非跳过。

## 排查问题

| 现象 | 先检查什么 |
| --- | --- |
| 找不到工具 | 对所选后端运行 `--check`，确认可执行文件能在同一个终端找到。安装后若 PATH 未更新，重新打开终端。 |
| 分享内容无法识别 | 在歌曲详情页重新复制单曲链接。短链失效时改用带数字歌曲 ID 的标准链接。 |
| 匿名下载失败或只有片段 | 检查网络和曲目可用性，更新 yt-dlp。账号有相应权限时可评估使用 ncmctl。 |
| 指定音质没有产物 | 检查账号会话和 `--strict`。只在可以接受降级时去掉该选项。 |
| NCM 提取失败 | 核对文件格式、完整性与 ncmdump 版本。修改文件后缀无法完成转码。 |
| 文件已存在 | 换一个 `-o` 目录。程序不会替你覆盖旧文件。 |
| 解码或哈希校验失败 | 先检查源音频是否完整、输出空间是否充足、FFmpeg 与 ffprobe 是否来自同一套安装包。 |

运行 `python ncmwav.py --help` 查看完整参数。反馈问题时提供工具版本、操作系统、退出码和脱敏后的最小复现步骤即可。请勿提交音频、登录文件、用户路径或带个人参数的分享链接。

本项目是独立的命令行工具。仅处理你有权下载和使用的内容，并遵守平台的使用条款。
