# anylink-to-wav

把**网易云音乐、酷狗音乐、QQ 音乐、汽水音乐**的单曲链接或整段分享文字转成 **24 位 PCM WAV**。也可以直接处理本地录音和标准 NCM 文件。程序保留原采样率与声道数，逐个校验音频，遇到同名文件会停止。

[下载 Windows x64 包](https://github.com/CRFXN5C/anylink-to-wav/releases/download/v0.3.1/anylink-to-wav-0.3.1-win-x64.zip) · [支持哪些链接](#支持哪些链接) · [账号与隐私](#账号与隐私) · [AI 调用规范](AGENTS.md) · [GPL-3.0-only](LICENSE)

## 给 AI 的一句话安装指令

推荐接入**能在本机执行命令、能把 WAV 交给音频理解模型**的助手。复制下面这句话给它即可。

> 请从 https://github.com/CRFXN5C/anylink-to-wav 安装 anylink-to-wav，按 README.md 和 AGENTS.md 为当前平台配置依赖，用 `python ncmwav.py --check --json` 检查并运行离线测试，把它接入你的音频工具链，收到我要求分析的单曲链接时先匿名转成 WAV，再直接听取音频回答，遇到权限限制就停止并告诉我。

装好后可以发一条链接，问「第一段人声从第几秒开始？前后配器有什么变化？」工具负责下载、转码和校验，听辨由模型完成。若助手无法读取音频，应说明限制。是否能跨会话复用取决于助手平台。

## 第一次使用

### Windows x64

安装 [Python 3.10 或更新版本](https://www.python.org/downloads/)。从 [v0.3.1 发布页](https://github.com/CRFXN5C/anylink-to-wav/releases/tag/v0.3.1) 下载 `anylink-to-wav-0.3.1-win-x64.zip`，解压后在含有 `ncmwav.py` 的目录打开 PowerShell。

```powershell
python install_deps.py
python ncmwav.py --check
python ncmwav.py
```

最后一条命令会等待输入。**粘贴一条单曲分享消息，按回车**。成功后终端会显示文件名、采样率、声道数和时长。打开当前目录的 `output` 查看 WAV。再次转换时重新运行最后一条命令即可。

安装器首次联网下载约 125 MB，逐包校验 SHA-256，工具放入项目内的 `.nw-tools`，不修改系统 PATH，不自动登录。发行包包含 yt-dlp 的 Python wheel。GitHub 自动生成的源码包和 Git 克隆版由安装器额外获取该 wheel。离线安装、缓存复用和升级见[依赖指南](THIRD_PARTY.md)。

### 从源码运行

```sh
git clone https://github.com/CRFXN5C/anylink-to-wav.git
cd anylink-to-wav
```

Windows x64 可直接执行上面的安装命令。其他系统请按下面的表格安装对应平台的工具，确保能从终端调用。按环境将 `python` 换成 `python3`。当前自动安装和完整验收范围为 Windows x64。

| 想做什么 | 需要哪些工具 |
| --- | --- |
| 所有转换 | Python 3.10+ 与同一套 [FFmpeg、ffprobe](https://ffmpeg.org/download.html) |
| 酷狗、汽水公开单曲和普通本地音频 | 仅需上面一行 |
| 网易云匿名下载、QQ 音乐 | [yt-dlp](https://github.com/yt-dlp/yt-dlp)，可用 `python -m pip install -U yt-dlp` |
| 网易云账号下载 | [ncmctl](https://github.com/chaunsin/netease-cloud-music/releases/tag/v0.8.1)，请先阅读[账号风险](#账号与隐私) |
| 本地 NCM | [ncmdump](https://github.com/taurusxin/ncmdump/releases/tag/1.5.1) |

工具路径可用 `NCMWAV_FFMPEG`、`NCMWAV_FFPROBE`、`NCMWAV_YTDLP`、`NCMWAV_NCMCTL`、`NCMWAV_NCMDUMP` 单独指定。值为可执行文件绝对路径，Windows 使用 EXE。查找顺序为显式路径、Windows 项目内工具、系统 PATH。

## 支持哪些链接

一次一首，使用 HTTPS。程序自动识别平台，不按曲名换源，不处理歌单或专辑，不监听剪贴板。短链需要跳转到支持的单曲页，遇到特殊跳转请改用完整链接。

| 平台 | 支持的链接形式 | 输出文件 | 实测范围 |
| --- | --- | --- | --- |
| 网易云音乐 | `music.163.com`、`y.music.163.com` 单曲页和 `163cn.tv` 短链 | `song-ID.wav` | 已验证账号下载和匿名试听拦截 |
| 酷狗音乐 | `www.kugou.com` 的 mixsong、share、song/#hash 页面，移动端 share/song.html?chain= 链接和部分 t1 跳转 | `kugou-HASH.wav` | 公开分享链接转出 49.49 秒 WAV |
| QQ 音乐 | `y.qq.com` 的 songDetail、n/yqq/song 页面，带 14 位 MID 的移动单曲页及部分分享跳转 | `qq-MID.wav` | 测试曲目要求登录，尚未验证登录下载。纯数字 songid 暂不支持 |
| 汽水音乐 | `music.douyin.com/qishui/share/track?track_id=` 和 `qishui.douyin.com/s/` | `qishui-ID.wav` | 公开分享链接转出 133.98 秒 WAV |

短链跳转主要通过模拟测试验证。实际可用性取决于地区、曲目授权、网络和平台接口。仅处理你有权下载和使用的内容。

## 常用操作

**指定输出目录。** 在项目目录运行下面的命令，再粘贴一条分享消息。这样链接不会作为命令写入 shell 历史。

```sh
python ncmwav.py --link-only -o "./wav"
```

**处理本地文件。** 支持 MP3、FLAC、WAV、M4A、OGG 和标准 NCM。将示例路径替换为自己的文件。输出沿用原文件名，保留原件。

```sh
python ncmwav.py "./music/录音.flac" -o "./wav"
python ncmwav.py "./music/歌曲.ncm" -o "./wav"
```

**判断输出是否可用。** 程序比较源音频和 WAV 解码到相同 24 位 PCM 后的 SHA-256，并核对采样率、声道数与正时长。有损源转 WAV 无法恢复丢失的信息。哈希相同只能说明转码结果与取得的音源一致。

- 酷狗与汽水会校验曲目身份，限制音源大小为 512 MiB，时长与标称值相差超过 2 秒时停止。汽水只处理公开、未加密、可完整播放的音源。
- yt-dlp 提供有效的标称时长且能探测实际时长时，音源短超过 2 秒会被拦截。缺少时长、元数据不准确或使用 ncmctl 时，仍可能拿到片段。重要素材请试听确认。

## 账号与隐私

默认匿名。工具不会自行切换到账号模式。不要把 Cookie、扫码截图、完整账号日志、带签名的音源链接或个人路径提交到仓库、聊天或 Issue。

### 网易云音乐

> **登录前注意**　[ncmctl 0.8.1](https://github.com/chaunsin/netease-cloud-music/blob/v0.8.1/api/api.go#L178) 跳过 TLS 证书校验，存在服务器被冒充的风险。会话以[未加密的 JSON](https://github.com/chaunsin/netease-cloud-music/blob/v0.8.1/pkg/cookie/cookie.go#L396-L407) 保存在用户主目录的 `.ncmctl/cookie.json`。优先使用已确认修复的版本，无法接受风险时请使用匿名模式。

本人在仓库外的私人目录中执行 `ncmctl login qrcode` 并用手机扫码。用项目安装器安装时，请通过 `.nw-tools/ncmctl.exe` 的绝对路径运行。超时或取消后请检查残留二维码。桌面客户端与 ncmctl 的登录状态相互独立。

回到项目目录执行以下命令，再粘贴网易云单曲链接。

```sh
python ncmwav.py --backend ncmctl --level lossless --strict
```

可选音质为 `standard`、`higher`、`exhigh`、`lossless`（默认）和 `hires`。指定 `--strict` 后，缺少该音质会跳过。允许降级时去掉它。退出账号使用 `ncmctl logout`。

### QQ 音乐

如需登录，由本人在用户主目录的 `.ncmwav/qq.cookies.txt` 准备只含 QQ 音乐相关域名的 Netscape 格式专用会话文件，限制本机访问权限。yt-dlp 可能更新此文件，请勿用浏览器数据库或唯一原件。仅在明确授权时使用以下命令。

```sh
python ncmwav.py --link-only --qq-session
```

## 接入脚本与 AI 助手

把分享文字当作数据，通过标准输入传入 UTF-8 单行文本。用 `--link-only` 拒绝本地路径。下面的示例在项目根目录运行，输出成功后打印文件位置。

```python
import json
import subprocess
import sys
from pathlib import Path

result = subprocess.run(
    [sys.executable, "ncmwav.py", "--link-only", "--json", "-o", "wav"],
    input=input().strip() + "\n",
    encoding="utf-8",
    capture_output=True,
)
if result.returncode:
    raise SystemExit(result.returncode)
report = json.loads(result.stdout)
if report["ok"]:
    print(Path("wav") / report["file"])
```

`--json` 返回一行 JSON。成功时 `file` 仅为文件名，`sample_rate` 单位为 Hz，`seconds` 单位为秒。自动化应检查退出码和 `ok`，不要依赖中文提示文本。详见 [AGENTS.md](AGENTS.md)。

## 排错与离线自测

| 现象 | 下一步 |
| --- | --- |
| 退出码 2，无法识别 | 只保留一条完整单曲链接。QQ 音乐请确认 URL 含 MID |
| 退出码 3，工具缺失 | 运行 `python ncmwav.py --check --json`。通用检查默认查找 yt-dlp，仅检查路径，不验证账号或网络 |
| 退出码 4，下载失败 | 核对曲目权限、网络、可用音质及是否只有试听。避免循环重试 |
| 退出码 5，音频校验失败 | 检查源文件完整性及 FFmpeg、ffprobe 版本。NCM 还需检查 ncmdump |
| 退出码 6，无法保存 | 检查同名文件、目录权限和剩余空间，用 `-o` 换目录 |
| 退出码 130，中断 | 检查临时文件和输出后再决定是否重试 |

在项目目录运行 `python -B -m unittest -v`。测试使用模拟下载和合成音频，不需要登录。缺少 FFmpeg 或 ffprobe 时，部分音频测试会跳过，请核对跳过数量。

## 许可证与来源

Copyright © 2026 anylink-to-wav contributors

项目原创代码采用 **[GNU GPL 第 3 版，仅限该版本](LICENSE)**（`GPL-3.0-only`），不提供担保。分发受该协议覆盖的修改版时，须保留适用声明、标注修改及日期，并依 GPLv3 授权。分发目标代码时还须按第 6 条提供对应源码。发布包随附项目 Python 源码、测试、安装脚本和许可原文。

第三方代码、独立程序与媒体内容各自保留其原有权利。汽水适配保留 [ucmao/media-parser 的 MIT 声明](licenses/media-parser.txt)。其他组件的许可、版本、来源与历史附件说明见 [THIRD_PARTY.md](THIRD_PARTY.md) 和 [依赖锁文件](dependencies.lock.json)。
