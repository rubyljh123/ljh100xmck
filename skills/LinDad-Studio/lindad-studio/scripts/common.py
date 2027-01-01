from pathlib import Path
import time,csv
def stamp(seconds):
    minutes,ms=divmod(round(seconds*1000),60000)
    return f'{minutes//60:02}:{minutes%60:02}:{ms//1000:02},{ms%1000:03}'

def output(label):
    path=Path.cwd()/f'{label}-{time.strftime("%m%d-%H%M%S")}-{time.time_ns()%10000}'
    path.mkdir(parents=True)
    return path

def review(path):
    with path.open(encoding='utf-8-sig',newline='') as file:
        reader=csv.DictReader(file)
        fields=reader.fieldnames or []
        def column(*names):
            return next((key for key in fields if key.strip().lower() in names),None)
        title=column('视频标题','video title','标题','影片標題')
        views=column('观看次数','views','观看量','觀看次數')
        ctr=column('impressions click-through rate (%)','展示点击率 (%)','展示点击率（%）','展示点击率','曝光點閱率 (%)')
        retention=column('average percentage viewed (%)','平均观看百分比 (%)','平均观看百分比（%）','平均观看百分比')
        if not title or not views:raise ValueError('请选择 YouTube Studio 按视频导出的表格数据 CSV，需有视频标题和观看次数。')
        rows=[r for r in reader if r.get(title) and r[title].lower() not in ('total','合计','总计')]
    def number(value):
        try:return float(value.replace(',','').strip(' %'))
        except (ValueError,AttributeError):return -1
    if not rows:raise ValueError('CSV 里没有单条视频数据。')
    lines=['# 频道复盘 · '+path.name]
    for name,key in [('播放量',views),('展示点击率（%）',ctr),('平均观看百分比（%）',retention)]:
        if not key:continue
        lines.append('## '+name)
        for r in sorted(rows,key=lambda r:number(r.get(key)),reverse=True)[:5]:
            if number(r.get(key))>=0:lines.append(f'- {r[key]} · {r[title]}')
    folder=output('频道复盘');(folder/'复盘.md').write_text('\n\n'.join(lines));return folder
