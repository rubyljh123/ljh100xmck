"""LinDad Studio portable command line. Run inside an output directory."""
import argparse
import csv
import importlib.util
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from common import output, review, stamp


def doctor():
    print('Python',sys.version.split()[0], 'FFmpeg',shutil.which('ffmpeg') or '缺少')
    for name in ('numpy','cv2','PIL','whisper'):
        print(name,'可用' if importlib.util.find_spec(name) else '未安装')
    print('Whisper small.pt', (Path.home()/'.cache/whisper/small.pt').exists())


def read_table(path):
    with path.open(encoding='utf-8-sig',newline='') as src:
        rows=list(csv.DictReader(src))
    if not rows:raise ValueError('空表')
    return rows


def captions(path):
    cues=[]
    previous=0
    for row in read_table(path):
        start,end=float(row['start']),float(row['end'])
        text=row['text'].strip()
        if not (math.isfinite(end) and previous<=start<end and text and stamp(start)!=stamp(end)):
            raise ValueError(f'第 {len(cues)+1} 条字幕时间或文字错误')
        cues.append(f'{len(cues)+1}\n{stamp(start)} --> {stamp(end)}\n{text}\n')
        previous=end
    target=output('字幕')/'captions.srt'
    target.write_text('\n'.join(cues),encoding='utf-8')
    return target


def main():
    parser=argparse.ArgumentParser(description='LinDad Studio · 本地视频制作')
    tools=parser.add_subparsers(dest='cmd',required=True)
    tools.add_parser('doctor',help='检查本机环境')
    for key in ('project','render','desktop','captions','review','rough','edit','mix','check','translate','shorts','cover'):
        command=tools.add_parser(key)
        command.add_argument('path',type=Path)
        if key=='project':
            command.add_argument('--voice',type=Path)
            command.add_argument('--srt',type=Path)
        if key=='mix':command.add_argument('wav',type=Path)
        if key=='shorts':command.add_argument('seconds',type=float,nargs='+')
        if key=='cover':command.add_argument('titles',nargs=3)
    args=parser.parse_args()
    if args.cmd=='doctor':return doctor()
    path=args.path.resolve(strict=True)
    if args.cmd=='desktop':
        launcher=path/'启动 LinDad Studio.command'
        if sys.platform!='darwin' or not launcher.is_file():raise ValueError('需要已经安装的 Mac 工作台')
        subprocess.Popen(['open',launcher])
        return path
    if args.cmd=='captions':return captions(path)
    if args.cmd=='review':return review(path)
    if args.cmd=='cover':
        from covers import make_covers
        return make_covers(path,args.titles)
    if not shutil.which('ffmpeg'):raise ValueError('请先配置 FFmpeg')
    if args.cmd in ('project','edit','render'):
        from timeline import PROJECT, load, render_project, save, voice, subtitles
        data=load(path)
        if args.cmd=='project':
            if args.voice:data['voices']=[voice(args.voice)]
            if args.srt:data['captions']=subtitles(args.srt)
            folder=output('可编辑工程')
            save(folder/PROJECT,data)
            return folder
        folder=render_project(data)
        if args.cmd=='edit':(folder/'成片.mp4').rename(folder/'video.mp4')
        return folder
    import production
    if args.cmd=='rough':
        files=sorted(p for p in path.iterdir() if p.is_file() and p.suffix.lower() in ('.mov','.mp4','.m4v') and not p.name.startswith('.'))
        if not files:raise ValueError('素材目录中没有影片')
        return production.rough_cut(files,print)
    if args.cmd=='mix':return production.mix(path,args.wav.resolve(strict=True),print)
    if args.cmd=='shorts':return production.shorts(path,args.seconds,print)
    if args.cmd=='check':return production.check(path,print)
    if args.cmd=='translate':return production.translate(path,print)


if __name__=='__main__':
    try:
        result=main()
        if result:print(result)
    except (OSError,ValueError,KeyError,ImportError,subprocess.CalledProcessError) as exc:
        sys.exit(f'LinDad Studio · {exc}')
