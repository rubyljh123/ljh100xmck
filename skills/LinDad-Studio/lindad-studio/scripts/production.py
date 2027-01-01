from pathlib import Path
import csv
import cv2
import numpy as np
import re
import subprocess
import tempfile
import wave
from common import output, stamp

FF='ffmpeg'
CATEGORIES={'厨房':'cookware kitchen stove appliance pot_cooking utensil','饭菜':'food dish meat vegetable meal plate cooking','街道':'road street car vehicle city building','眼镜店':'shop eyeglasses store glasses eyewear','学习':'book desk pen paper writing','家人':'child baby adult people person'}


def ff(*args, cwd=None):
    result=subprocess.run([FF,'-nostdin','-hide_banner','-loglevel','error',*args],cwd=cwd,capture_output=True)
    if result.returncode:raise ValueError(result.stderr.decode(errors='replace')[-400:])
    return result.stdout


def length(path):
    video=cv2.VideoCapture(str(path))
    try:
        duration=video.get(cv2.CAP_PROP_FRAME_COUNT)/(video.get(cv2.CAP_PROP_FPS) or 1)
        if not video.isOpened() or not 0<duration<86400:raise ValueError('无法读取 '+path.name)
        return duration
    finally:video.release()


def sample(path,temp):
    duration=length(path)
    cap=cv2.VideoCapture(str(path));best=None
    try:
        for part in (.18,.42,.65,.82):
            cap.set(cv2.CAP_PROP_POS_MSEC,part*duration*1000)
            ok,frame=cap.read()
            if not ok:continue
            gray=cv2.cvtColor(cv2.resize(frame,(320,180)),cv2.COLOR_BGR2GRAY)
            score=np.log1p(cv2.Laplacian(gray,cv2.CV_32F).var())-abs(gray.mean()-125)/45
            if best is None or score>best[0]:best=(score,part,frame,cv2.resize(gray,(16,10)).astype(float))
    finally:cap.release()
    if best is None:raise ValueError('解码失败 '+path.name)
    score,part,frame,sig=best
    thumb=temp/'frame.jpg'
    ratio=min(1,680/max(frame.shape[:2]));cv2.imwrite(str(thumb),cv2.resize(frame,None,fx=ratio,fy=ratio))
    detector=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
    count=len(detector.detectMultiScale(cv2.imread(str(thumb),0),1.12,6)) if not detector.empty() else 0
    tags=[str(count),'people' if count else 'other']
    category=next((name for name,terms in CATEGORIES.items() if set(tags[1:]).intersection(terms.split())), '其他')
    start=max(0,min(duration-5,duration*part-2.5))
    return start,min(5,duration),category,tags,sig,score


def rough_cut(files,report):
    folder=output('智能选镜');previous=[];segments=[]
    with tempfile.TemporaryDirectory(dir=folder) as tmp,(folder/'选镜表.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        temp=Path(tmp);table=csv.writer(stream);table.writerow(['原片','起点秒','时长秒','场景推测','人脸数','识别标签','状态'])
        for i,path in enumerate(files):
            report(f'本机选镜 {i+1}/{len(files)} · {path.name}')
            try:start,duration,category,tags,sig,score=sample(path,temp)
            except ValueError as exc:
                table.writerow([path.name,'','','','','',str(exc)]);continue
            reason='采用'
            if any(np.mean(abs(other-sig))<7 for other in previous[-50:]):reason='近似重复'
            elif score<-.5 or duration<.35:reason='极暗或太短'
            row=[str(path),round(start,3),round(duration,3),category,tags[0],' '.join(tags[1:])]
            if reason!='采用':
                table.writerow(row+[reason]);continue
            clip=temp/f'{i}.mp4'
            args=['-ss',str(start),'-i',path,'-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
            audio='0:a:0'
            if 'Audio:' not in probe(path):audio='1:a:0'
            try:
                ff(*args,'-map','0:v:0','-map',audio,'-t',str(duration),'-vf','scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p','-c:v','libx264','-preset','veryfast','-c:a','aac','-ar','48000','-ac','2',clip)
            except ValueError:
                table.writerow(row+['转码失败']);continue
            previous.append(sig);segments.append(f"file '{clip.name}'");table.writerow(row+[reason])
        if not segments:raise ValueError('没有可用镜头，请查看选镜表。')
        (temp/'list.txt').write_text('\n'.join(segments))
        ff('-f','concat','-i','list.txt','-c','copy',folder/'顺序粗剪.mp4',cwd=temp)
    from timeline import PROJECT, load, save
    save(folder/PROJECT,load(folder/'选镜表.csv'))
    return folder


def probe(path):
    return subprocess.run([FF,'-hide_banner','-i',path],capture_output=True,text=True).stderr


def translate(path,report):
    import whisper
    import textwrap
    if 'Audio:' not in probe(path):raise ValueError('需要带中文原声的视频')
    model_path=Path.home()/'.cache/whisper/small.pt'
    if not model_path.is_file():raise ValueError('请配置本地 Whisper small.pt 模型。')
    model=whisper.load_model(str(model_path),device='cpu')
    duration=length(path);cues=[];previous=0
    for offset in range(0,int(np.ceil(duration)),60):
        report(f'中文原声译英 · {offset//60+1} / {int(np.ceil(duration/60))} 分钟')
        audio=ff('-ss',str(offset),'-i',path,'-t','60','-vn','-ar','16000','-ac','1','-f','f32le','-')
        data=np.frombuffer(audio,dtype='<f4').copy()
        if not data.size or np.max(abs(data))<.002:continue
        result=model.transcribe(data,language='zh',task='translate',fp16=False,temperature=0,condition_on_previous_text=False)
        for segment in result['segments']:
            start=max(previous,offset+segment['start']);end=min(duration,offset+segment['end']);text=segment['text'].strip()
            if not text or end-start<.25 or segment['no_speech_prob']>.55:continue
            cues.append(f'{len(cues)+1}\n{stamp(start)} --> {stamp(end)}\n{textwrap.fill(text,38)}\n');previous=end
    if not cues:raise ValueError('未识别到可翻译的对白。请选清晰的原声视频。')
    folder=output('现场对白');(folder/'英文翻译-待校对.srt').write_text('\n'.join(cues));return folder


def mix(path,narration,report):
    duration=length(path)
    with wave.open(str(narration)) as src:seconds=src.getnframes()/src.getframerate()
    if seconds>duration+.15:raise ValueError('旁白比画面长，请先对齐片长。')
    folder=output('混音');report('按旁白强弱自动调节原声…')
    graph='[1:a]aresample=48000,apad,asplit=2[key][voice];[0:a]aresample=48000[original];[original][key]sidechaincompress=threshold=0.025:ratio=5:attack=25:release=430[room];[room][voice]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.93:latency=1[out]'
    ff('-i',path,'-i',narration,'-filter_complex',graph,'-map','0:v:0','-map','[out]','-c:v','copy','-c:a','aac','-b:a','192k',folder/'动态混音.mov')
    return folder


def shorts(path,seconds,report):
    duration=length(path);folder=output('Shorts')
    if not seconds:seconds=[duration*k/3 for k in range(3)] if duration>=90 else [0]
    for i,start in enumerate(seconds):
        if not 0<=start<duration:raise ValueError('起点超出视频时长')
        report(f'生成竖屏片段 {i+1}/{len(seconds)}')
        graph='[0:v]split[bg][fg];[bg]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,boxblur=25:2,eq=brightness=-0.15[back];[fg]scale=720:1280:force_original_aspect_ratio=decrease[front];[back][front]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p[out]'
        ff('-ss',str(start),'-i',path,'-t','30','-filter_complex',graph,'-map','[out]','-map','0:a:0?','-c:v','libx264','-preset','veryfast','-c:a','aac',folder/f'{i+1}-{start:.1f}s.mp4')
    return folder


def check(path,report):
    duration=length(path);report('检测黑屏、画面冻结和静音…')
    result=subprocess.run([FF,'-nostdin','-hide_banner','-nostats','-i',path,'-vf','fps=6,scale=320:-2,blackdetect=d=0.6,freezedetect=d=3','-af','silencedetect=n=-45dB:d=4,volumedetect','-f','null','-'],capture_output=True,text=True,check=True)
    lines=[f'{path.name} · {duration:.2f} 秒','黑屏 ≥0.6 秒，冻结 ≥3 秒，静音 ≥4 秒。时间单位为秒，以下为复查提示。']
    if 'Audio:' not in result.stderr:lines.append('缺少音轨')
    for line in result.stderr.splitlines():
        if re.search('black_start|freeze_(start|end)|silence_(start|end)|max_volume|mean_volume',line):
            lines.append(line.split('] ')[-1].replace('lavfi.freezedetect.freeze_','画面冻结_').replace('black_','黑屏_').replace('silence_','静音_').replace('start','开始').replace('end','结束').replace('duration','持续').replace('max_volume','峰值').replace('mean_volume','平均音量'))
    folder=output('成片检查');(folder/'检查结果.txt').write_text('\n'.join(lines));return folder


