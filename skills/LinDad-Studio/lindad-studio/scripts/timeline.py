"""Non-destructive LinDad timeline. Times are seconds, gains are percentages."""
import csv
import json
import math
from pathlib import Path
import re
import tempfile
import wave

from production import ff, length, probe
from common import output, stamp

PROJECT = '可编辑工程.lindad'


def clip(path, start, duration, gain=100):
    return dict(file=str(Path(path).resolve()), start=float(start), duration=float(duration), gain=gain)


def project(clips):
    return dict(version=1, clips=clips, voices=[], captions=[])


def save(path, data):
    text=json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as f:
        f.write(text)
    Path(f.name).replace(path)


def seconds(text):
    parts=text.strip().replace(',','.').split(':')
    if len(parts)>3:raise ValueError('时间可用秒数或时:分:秒')
    value=0
    for field in parts:value=value*60+float(field)
    if not math.isfinite(value) or value<0:raise ValueError('时间必须为非负数')
    return round(value,6)


def subtitles(path):
    rows=[]
    for block in re.split(r'\n\s*\n',path.read_text(encoding='utf-8-sig').strip()):
        lines=block.splitlines()
        if len(lines)<3:raise ValueError('请检查 SRT 格式')
        a,b=map(seconds,lines[1].split('-->'))
        if b<=a:raise ValueError('字幕结束时间必须晚于开始时间')
        rows.append(dict(start=a,duration=round(b-a,6),text='\n'.join(lines[2:])))
    return rows


def load(path):
    if path.suffix.lower()=='.csv':
        with path.open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.DictReader(f))
        clips=[]
        for r in rows:
            if 'file' in r:clips.append(clip(path.parent/r['file'],r['start'],r['duration']))
            elif '成片秒' in r:clips.append(clip(path.parent/r['源文件'],r['源起点'],r['长度']))
            elif '状态' in r:
                if r['状态']=='采用':clips.append(clip(path.parent/r['原片'],r['起点秒'],r['时长秒']))
            else:clips.append(clip(path.parent/r['素材'],r['取景秒'],min(4,float(r['时长秒']))))
        if not clips:raise ValueError('表格中没有可编辑镜头')
        return project(clips)
    data=json.loads(path.read_text(encoding='utf-8'))
    if data.get('version')!=1:raise ValueError('不支持的工程版本')
    for key in ('clips','voices','captions'):
        for row in data[key]:
            if not (0<=row['start']<86400 and 0<row['duration']<=86400):raise ValueError('工程时间异常')
            if key=='captions':str(row['text'])
            elif not (0<=row['gain']<=300 and Path(row['file']).is_absolute()):raise ValueError('请检查素材路径和音量')
    return data


def voice(path,start=0):
    with wave.open(str(path)) as f:duration=f.getnframes()/f.getframerate()
    return clip(path,start,duration)


def span(data):
    return sum(max(1,round(c['duration']*30)) for c in data['clips'])/30


def validate(data):
    duration=span(data)
    if not duration:raise ValueError('先添加视频镜头')
    for key,label in [('voices','旁白'),('captions','字幕')]:
        end=0
        for row in sorted(data[key],key=lambda x:x['start']):
            if row['start']<end-.001:raise ValueError(f'{label}在 {row["start"]:.2f} 秒出现重叠，请调整起点。')
            end=row['start']+row['duration']
        if end>duration+.04:raise ValueError(f'{label}超出画面 {end-duration:.2f} 秒，请调整轨道。')
    for row in data['clips']+data['voices']:
        if not Path(row['file']).is_file():raise ValueError('找不到原片，请接入硬盘或替换素材：'+row['file'])


def write_voice(rows,duration,path):
    rate=24000
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,rate,0,'NONE','NONE'))
        for row in sorted(rows,key=lambda r:r['start']):
            gap=round(row['start']*rate)-out.getnframes()
            if gap>0:out.writeframes(bytes(2*gap))
            data=ff('-i',row['file'],'-t',str(row['duration']),'-af',f"volume={row['gain']/100}",'-ac','1','-ar',str(rate),'-f','s16le','-')
            out.writeframes(data)
        out.writeframes(bytes(2*max(0,round(rate*duration)-out.getnframes())))


def render_project(data, report=print):
    validate(data)
    folder=output('工程导出');save(folder/PROJECT,data)
    duration=span(data)
    subs=sorted(data['captions'],key=lambda r:r['start'])
    if subs:
        blocks=[f"{i}\n{stamp(r['start'])} --> {stamp(r['start']+r['duration'])}\n{r['text']}\n" for i,r in enumerate(subs,1)]
        (folder/'英文字幕.srt').write_text('\n'.join(blocks),encoding='utf-8')
    with tempfile.TemporaryDirectory(dir=folder) as work:
        work=Path(work);manifest=[];cache={}
        for i,row in enumerate(data['clips']):
            path=Path(row['file']);report(f"镜头 {i+1}/{len(data['clips'])} · {path.name}")
            if path not in cache:cache[path]=(length(path),'Audio:' in probe(path))
            full,has_audio=cache[path]
            if row['start']+row['duration']>full+.06:raise ValueError(f'第 {i+1} 个镜头超出原片长度 {full:.2f} 秒')
            name=f'{i:05}.mov';frames=max(1,round(row['duration']*30))
            ff('-ss',str(row['start']),'-i',path,'-f','lavfi','-i','anullsrc=r=48000:cl=stereo',
               '-map','0:v:0','-map','0:a:0' if has_audio else '1:a:0','-map_metadata','-1','-t',str(frames/30),
               '-vf','scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,tpad=stop_mode=clone:stop_duration=0.15,format=yuv420p',
               '-af',f"volume={row['gain']/100},apad",'-c:v','libx264','-preset','veryfast','-crf','19','-c:a','pcm_s16le','-ar','48000','-ac','2',name,cwd=work)
            manifest.append(f"file '{name}'")
        (work/'cuts.txt').write_text('\n'.join(manifest))
        ff('-f','concat','-i','cuts.txt','-c:v','copy','-c:a','aac','-b:a','192k',folder/'原声剪辑.mp4',cwd=work)
        args=['-i',folder/'原声剪辑.mp4'];options=['-map','0:v:0']
        if data['voices']:
            report('混合独立旁白与原声…')
            write_voice(data['voices'],duration,folder/'旁白.wav')
            args+=['-i',folder/'旁白.wav']
            graph='[1:a]aresample=48000,apad,asplit=2[key][vo];[0:a][key]sidechaincompress=threshold=0.025:ratio=5:attack=25:release=430[room];[room][vo]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.93:latency=1[out]'
            options+=['-filter_complex',graph,'-map','[out]','-c:a','aac','-b:a','192k']
        else:options+=['-map','0:a:0','-c:a','copy']
        if subs:
            args+=['-i',folder/'英文字幕.srt'];options+=['-map','2:s' if data['voices'] else '1:s','-c:s','mov_text','-disposition:s:0','default']
        ff(*args,*options,'-c:v','copy','-movflags','+faststart',work/'out.mp4')
        if abs(length(work/'out.mp4')-duration)>.15:raise ValueError('导出时长与时间线不一致，请检查素材。')
        (work/'out.mp4').replace(folder/'成片.mp4')
    return folder
