from pathlib import Path
from io import BytesIO
from datetime import datetime
import math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance

from common import output
import os


def find_font(chinese=False):
    candidates=[os.getenv('LINDAD_FONT'), '/System/Library/Fonts/PingFang.ttc' if chinese else '/System/Library/Fonts/Supplemental/Arial Black.ttf', 'C:/Windows/Fonts/msyh.ttc' if chinese else 'C:/Windows/Fonts/arialbd.ttf','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc' if chinese else '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']
    for font in candidates:
        if font and Path(font).is_file():return font
    raise ValueError('请设置 LINDAD_FONT 为支持标题字符的字体路径')

SIZE = (1920,1080)


def frames(path, moment, report):
    if path.suffix.lower() in {'.jpg','.jpeg','.png','.webp'}:
        with Image.open(path) as im:
            yield None, ImageOps.exif_transpose(im).convert('RGB')
        return
    video = cv2.VideoCapture(str(path))
    try:
        duration = video.get(cv2.CAP_PROP_FRAME_COUNT) / (video.get(cv2.CAP_PROP_FPS) or 1)
        if not video.isOpened() or not math.isfinite(duration) or duration <= 0:
            raise ValueError('无法读取视频，请使用本地 MP4 或 MOV。')
        if moment is not None and not 0 <= moment < duration:
            raise ValueError(f'时间点必须在视频内，片长 {duration:.1f} 秒。')
        times = [moment] if moment is not None else np.linspace(.04, .96, min(30,max(3,int(duration*2)))) * duration
        for i,t in enumerate(times,1):
            report(f'选取画面  {i} / {len(times)}')
            video.set(cv2.CAP_PROP_POS_MSEC,float(t)*1000)
            ok,frame = video.read()
            if ok:
                yield t, Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
    finally:
        video.release()


def rank(im, detector):
    rgb = np.asarray(im.resize((480,270)))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    edges = cv2.Laplacian(gray,cv2.CV_32F)
    faces = detector.detectMultiScale(gray,1.15,6,minSize=(40,40)) if not detector.empty() else []
    busy = [np.abs(edges[:, :215]).mean(),np.abs(edges[:, -215:]).mean()]
    for x,y,w,h in faces:
        busy[int(x+w/2>240)] += 200
    color = cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV)[:,:,1].mean()
    score = math.log1p(edges.var()) + color/90 + min(gray.std(),60)/38 - abs(gray.mean()-130)/48
    score += min(len(faces),1)*.55 - 2*np.mean((gray<12)|(gray>245))
    signature = cv2.resize(gray,(24,14)).astype(float)
    return score, int(np.argmin(busy)), signature


def poster(im, title, side, style):
    pic = ImageEnhance.Color(im).enhance(1.09)
    w,h = SIZE
    x = np.linspace(0,1,w)[None,:]
    y = np.linspace(0,1,h)[:,None]
    if side:x=1-x
    shade = np.clip((.70-x)*1.28,0,.85)+.18*y**4
    if style==2:shade = np.clip((y-.32)*1.6,0,.89)+.12*(1-x)
    mask = Image.fromarray((np.minimum(.93,shade)*255).astype('uint8'))
    pic = Image.composite(Image.new('RGB',SIZE,(6,17,20)),pic,mask)
    d = ImageDraw.Draw(pic)
    lines=[s.strip() for s in title.split('/') if s.strip()]
    if not 1<=len(lines)<=2:raise ValueError('每个标题写一到两行，用 / 分隔。')
    align_right=bool(side and style!=2)
    limit = 1290 if style==2 else 970
    fonts=[]
    for line in lines:
        font_path = find_font(any('\u4e00'<=c<='\u9fff' for c in line))
        font = ImageFont.truetype(font_path,180)
        size = min(210 if style!=2 else 150,int(180*limit/max(1,d.textlength(line,font=font))))
        if size<60:raise ValueError('标题过长，请缩短文字或用 / 分成两行。')
        fonts.append(font.font_variant(size=size))
    heights = [d.textbbox((0,0),s,font=f,anchor='lt')[3] for s,f in zip(lines,fonts)]
    height = sum(heights)+22*(len(lines)-1)
    top = h-125-height if style==2 else (h-height)//2
    accent = ['#ffda58','#a5f2cf','#ffda58'][style]
    margin=94
    start=w-margin-130 if align_right else margin
    d.rounded_rectangle((start,top-52,start+130,top-39),6,fill=accent)
    for i,(s,f,hh) in enumerate(zip(lines,fonts,heights)):
        tx=w-margin if align_right else margin
        anchor='rt' if align_right else 'lt'
        d.text((tx,top+6),s,font=f,anchor=anchor,fill='#07191c',stroke_width=4,stroke_fill='#07191c')
        d.text((tx,top),s,font=f,anchor=anchor,fill=accent if i==len(lines)-1 else 'white',stroke_width=2,stroke_fill='#132124')
        top+=hh+22
    return pic


def make_covers(path,titles,moment=None,report=print,root=None):
    detector=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
    candidates=[]
    for t,frame in frames(path,moment,report):
        im=ImageOps.fit(frame,SIZE,method=Image.Resampling.LANCZOS)
        score,side,sig=rank(im,detector)
        # Keep only the best frame from each visually similar group.
        match=next((j for j,item in enumerate(candidates) if np.mean(abs(item[2]-sig))<23),None)
        if match is not None:
            if candidates[match][0]>=score:continue
            candidates.pop(match)
        candidates.append((score,side,sig,t,im))
        candidates.sort(key=lambda a:a[0],reverse=True)
        del candidates[7:]
    if not candidates:raise ValueError('没有读到可用画面，请换个时间点或图片。')
    files={};notes=[path.name]
    for i,title in enumerate(titles):
        _,side,_,t,im=candidates[i%len(candidates)]
        pic=poster(im,title,side,i)
        name='ABC'[i]
        for quality in (94,89,82,74,65):
            data=BytesIO();pic.save(data,'JPEG',quality=quality,optimize=True)
            if data.tell()<2_000_000:break
        files[name+'.jpg']=data.getvalue()
        where=f'{t:.2f} 秒' if t is not None else '指定图片'
        notes.append(f'{name}  {where}  {title}')
    folder=Path.cwd()/('封面-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    folder.mkdir(parents=True)
    for name,data in files.items():(folder/name).write_bytes(data)
    (folder/'取帧记录.txt').write_text('\n'.join(notes))
    return folder
