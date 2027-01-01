# LinDad Studio

把生活拍摄大纲变成单机分镜、中文审稿、自然英文旁白和发布资料。宿主允许执行本地脚本时，可以选镜、按表剪片、混音、做字幕和封面、生成 Shorts、检查成片及复盘 CSV。

## 安装

下载 `lindad-studio.zip`。在支持 Agent Skills 的客户端选择导入本地技能包，或解压后将包含 `SKILL.md` 的 `lindad-studio` 文件夹放到客户端指定的技能目录。WorkBuddy 选技能管理里的导入入口。豆包工作台使用有上传技能入口的版本。若平台限制脚本，使用 `lindad-studio-text.zip`，或把其中的 SKILL.md 作为自定义助手的指令。私有仓库下载需要访问权限。

安装后试说「用 LinDad Studio 把这段中文大纲写成 5 个手机镜头和一段 30 秒双语旁白。晚饭前去市场买菜，原想买鱼，摊主说卖完了，只好回家煎蛋。」

## 本地增强

以解压后的技能目录为例，Python 3.10+。用虚拟环境安装 `python -m pip install -r requirements.txt`，另行安装可在 PATH 中使用的 FFmpeg（含 libx264、AAC）。用 `python scripts/studio.py doctor` 查看依赖。英文封面可设置 LINDAD_FONT 指向已授权字体。翻译另需 openai-whisper 与用户目录 .cache/whisper/small.pt。剪辑时切到输出目录后，通过绝对路径运行 studio.py。中文 Windows 终端建议开启 UTF-8。文字策划直接使用所在平台的模型。

剪辑表用 UTF-8 CSV，表头 `file,start,duration`，例如 `market.mov,2,5`。字幕表为 `start,end,text`，例如 `0,3,Time for dinner.`。脚本输出到当前工作目录。`desktop` 仅启动已安装的 Mac 版。私有声音、模型、素材和剪映服务需要用户自己配置。跨平台包不分发原作者的声音及桌面环境。
