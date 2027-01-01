# LinDad Studio

把生活拍摄大纲变成单机分镜、中文审稿、自然英文旁白和发布资料。宿主允许执行本地脚本时，可以选镜、按表剪片、混音、做字幕和封面、生成 Shorts、检查成片及复盘 CSV。

## 安装

下载 `lindad-studio.zip`。在支持 Agent Skills 的客户端选择导入本地技能包，或解压后将包含 `SKILL.md` 的 `lindad-studio` 文件夹放到客户端指定的技能目录。WorkBuddy 选技能管理里的导入入口。豆包工作台使用有上传技能入口的版本。若平台限制脚本，使用 `lindad-studio-text.zip`，或把其中的 SKILL.md 作为自定义助手的指令。私有仓库下载需要访问权限。

安装后试说「用 LinDad Studio 把这段中文大纲写成 5 个手机镜头和一段 30 秒双语旁白。晚饭前去市场买菜，原想买鱼，摊主说卖完了，只好回家煎蛋。」

## 本地增强

以解压后的技能目录为例，Python 3.10+。用虚拟环境安装 `python -m pip install -r requirements.txt`，另行安装可在 PATH 中使用的 FFmpeg（含 libx264、AAC）。用 `python scripts/studio.py doctor` 查看依赖。英文封面可设置 LINDAD_FONT 指向已授权字体。翻译另需 openai-whisper 与用户目录 .cache/whisper/small.pt。剪辑时切到输出目录后，通过绝对路径运行 studio.py。中文 Windows 终端建议开启 UTF-8。文字策划直接使用所在平台的模型。

剪辑表用 UTF-8 CSV，表头 `file,start,duration`，例如 `market.mov,2,5`。字幕表为 `start,end,text`，例如 `0,3,Time for dinner.`。脚本输出到当前工作目录。`desktop` 仅启动已安装的 Mac 版。私有声音、模型、素材和剪映服务需要用户自己配置。跨平台包不分发原作者的声音及桌面环境。

## 可编辑工程

每次剪辑交付视频和 `.lindad` 工程，保留源素材。用户要求人工修改时，支持本地窗口的设备可运行 `python scripts/editor.py "工程路径"`，省略路径可以新建。选中一行即可换镜头、调入点与时长、移动顺序、调整原声或旁白音量、修改字幕。点应用修改，再保存或另存为。无窗口时用以下命令。

- `python scripts/studio.py project 镜头.csv --voice 旁白.wav --srt 英文.srt` 生成工程。旁白和字幕可省略，CSV 表头 `file,start,duration`，使用秒数。支持读取工作台选镜表。
- 按用户要求修改工程副本的 JSON。`clips` 数组顺序即镜头顺序，每行 `file` 为绝对路径，`start` 为原片入点，`duration` 为时长，`gain` 为音量百分数。`voices` 的 start 是成片时间，文件从头播放。`captions` 有 start、duration 和 text。时间单位秒。视频改长短时按需同步移动后面的旁白和字幕，核对同轨重叠和片尾越界。
- `python scripts/studio.py render 修改版.lindad` 导出新版 MP4、工程快照、原声剪辑和已添加的 WAV/SRT。字幕可开关。剪映需要另外导入独立素材。工作台工程依赖原片路径，只在用户本地保存。

独立编辑窗口还需 Tkinter 与图形桌面。轻量版提供文本剪辑表和改稿方案。
