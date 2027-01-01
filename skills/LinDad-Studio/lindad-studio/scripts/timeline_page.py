from pathlib import Path
from copy import deepcopy
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import cv2
from PIL import Image, ImageTk
from common import stamp
ROOT=Path.cwd()
from production import length
from timeline import project, clip, voice, load, save, span, subtitles, render_project


class TimelinePage(ttk.Frame):
    def __init__(self,book,run,report,status):
        super().__init__(book,padding=10)
        self.run,self.report,self.status=run,report,status
        self.data=project([]);self.path=None;self.undo=[];self.dirty=False
        self.columnconfigure(0,weight=1);self.rowconfigure(2,weight=1)
        tools=ttk.Frame(self);tools.grid(row=0,columnspan=2,sticky='w')
        for text,fn in [('新建',self.new),('打开工程 / CSV',self.open),('加视频',self.add),('加旁白 WAV',self.audio),('导入 SRT',self.srt),('保存',self.store),('另存为',lambda:self.store(True)),('导出新版',self.export)]:
            ttk.Button(tools,text=text,command=lambda f=fn:self.safe(f),width=len(text)+2).pack(side='left',padx=1)
        self.summary=tk.StringVar();ttk.Label(self,textvariable=self.summary).grid(row=1,columnspan=2,sticky='w',pady=7)
        frame=ttk.Frame(self);frame.grid(row=2,column=0,sticky='nsew')
        self.table=ttk.Treeview(frame,columns=('type','time','duration','vol','name'),show='headings',selectmode='browse')
        for col,label,w in zip(self.table['columns'],['轨道','成片起点','时长秒','音量','原片 / 字幕'],[52,86,58,50,225]):
            self.table.heading(col,text=label);self.table.column(col,width=w)
        scroll=ttk.Scrollbar(frame,command=self.table.yview);scroll.pack(side='right',fill='y')
        self.table.configure(yscrollcommand=scroll.set);self.table.pack(fill='both',expand=True)
        self.table.bind('<<TreeviewSelect>>',self.inspect)
        right=ttk.Frame(self,padding=(12,0));right.grid(row=2,column=1,sticky='n')
        self.frame=ttk.Label(right,text='选中一行查看对应画面');self.frame.pack()
        self.fields=[];self.labels=[]
        for name in ['原片入点（秒）','时长（秒）','音量 %']:
            row=ttk.Frame(right);row.pack(fill='x',pady=3)
            label=ttk.Label(row,text=name);label.pack(side='left');self.labels.append(label)
            entry=ttk.Entry(row,width=13);entry.pack(side='right');self.fields.append(entry)
        self.words=tk.Text(right,height=3,width=36,wrap='word',font=('Helvetica',14));self.words.pack(pady=4)
        controls=ttk.Frame(right);controls.pack()
        for i,(text,fn) in enumerate([('应用修改',self.apply),('替换素材',self.replace),('镜头前移',lambda:self.move(-1)),('镜头后移',lambda:self.move(1)),('移除此段',self.remove),('撤销',self.back)]):
            ttk.Button(controls,text=text,command=lambda f=fn:self.safe(f)).grid(row=i//2,column=i%2)
        ttk.Label(self,text='改完数值请点「应用修改」。镜头按顺序拼接，旁白和字幕按成片秒数定位。导出前请核对同步。').grid(row=3,columnspan=2,sticky='w',pady=6)
        self.draw()

    def safe(self,action):
        try:action()
        except Exception as exc:messagebox.showerror('工程操作失败',str(exc))

    def leave(self):
        if not self.dirty:return True
        choice=messagebox.askyesnocancel('保存工程','保存当前工程的修改吗？')
        return choice is False or (choice is True and self.store())

    def new(self):
        if self.leave():self.reset(project([]),None)

    def reset(self,data,path):
        self.data=data;self.path=path;self.undo.clear();self.dirty=False;self.draw()

    def open(self):
        name=filedialog.askopenfilename(initialdir=ROOT,filetypes=[('LinDad 工程或选镜表','*.lindad *.csv')])
        if name and self.leave():
            path=Path(name);self.reset(load(path),path if path.suffix=='.lindad' else None)

    def store(self,as_new=False):
        if as_new or not self.path:
            name=filedialog.asksaveasfilename(initialdir=ROOT,defaultextension='.lindad',initialfile='我的剪辑.lindad')
            if not name:return False
            path=Path(name)
        else:path=self.path
        save(path,self.data);self.path=path;self.dirty=False;self.draw();self.status.set('已保存 · '+str(path));return True

    def mark(self):
        self.undo.append(deepcopy(self.data));self.undo=self.undo[-25:];self.dirty=True

    def back(self):
        if self.undo:self.data=self.undo.pop();self.dirty=True;self.draw()

    def add(self):
        files=filedialog.askopenfilenames(initialdir=Path.home()/'Desktop',filetypes=[('视频','*.mp4 *.MP4 *.mov *.MOV *.m4v')])
        if files:
            rows=[clip(f,0,length(Path(f))) for f in files]
            self.mark();self.data['clips'].extend(rows);self.draw()

    def audio(self):
        path=filedialog.askopenfilename(initialdir=ROOT,filetypes=[('旁白','*.wav')])
        if path:
            start=max((v['start']+v['duration'] for v in self.data['voices']),default=0)
            row=voice(path,start);self.mark();self.data['voices'].append(row);self.draw()

    def srt(self):
        path=filedialog.askopenfilename(initialdir=ROOT,title='导入并替换字幕轨',filetypes=[('字幕','*.srt')])
        if path:
            rows=subtitles(Path(path));self.mark();self.data['captions']=rows;self.draw()

    def draw(self,focus=None):
        self.table.delete(*self.table.get_children());self.items={};self.times=[]
        cursor=0;rows=[]
        for kind,label in [('clips','视频'),('voices','旁白'),('captions','字幕')]:
            for i,row in enumerate(self.data[kind]):
                at=row['start']
                if kind=='clips':
                    at=cursor;self.times.append((cursor,row));cursor+=max(1,round(row['duration']*30))/30
                key=f'{kind}-{i}';self.items[key]=(kind,i,at)
                rows.append((at,key,(label,stamp(at)[3:],round(row['duration'],3),str(row['gain'])+'%' if 'gain' in row else '',row.get('text','').replace('\n',' ') or Path(row['file']).name)))
        for _,key,values in sorted(rows):self.table.insert('','end',iid=key,values=values)
        if rows:
            key=focus if focus in self.items else min(rows)[1];self.table.selection_set(key);self.table.see(key)
        else:self.frame.configure(image='',text='添加视频或打开工程')
        self.summary.set(('● ' if self.dirty else '')+(self.path.name if self.path else '新工程')+f'   ·   {stamp(span(self.data))}   ·   视频 {len(self.times)}   旁白 {len(self.data["voices"])}   字幕 {len(self.data["captions"])}')

    def selected(self):
        if not self.table.selection():raise ValueError('请先选择一行')
        return self.items[self.table.selection()[0]]

    def inspect(self,event=None):
        if not self.table.selection():return
        kind,i,at=self.selected();row=self.data[kind][i]
        self.labels[0].configure(text='原片入点（秒）' if kind=='clips' else '成片起点（秒）')
        for entry,key in zip(self.fields,['start','duration','gain']):
            entry.configure(state='normal');entry.delete(0,'end');entry.insert(0,str(row.get(key,'')))
            if key not in row:entry.configure(state='disabled')
        self.words.configure(state='normal');self.words.delete('1.0','end');self.words.insert('1.0',row.get('text',''))
        if kind!='captions':self.words.configure(state='disabled')
        self.frame.configure(image='',text='该位置暂无可用画面')
        for start,item in reversed(self.times):
            if start<=at<start+item['duration'] and Path(item['file']).exists():
                cap=cv2.VideoCapture(item['file']);cap.set(0,1000*(item['start']+at-start));ok,img=cap.read();cap.release()
                if ok:
                    image=Image.fromarray(cv2.cvtColor(img,cv2.COLOR_BGR2RGB));image.thumbnail((310,170))
                    self.frame.image=ImageTk.PhotoImage(image);self.frame.configure(image=self.frame.image,text='')
                break

    def apply(self):
        from timeline import seconds
        kind,i,_=self.selected();row=self.data[kind][i].copy()
        for field,key in zip(self.fields,['start','duration','gain']):
            if key in row:row[key]=seconds(field.get())
        if not .033<=row['duration']<=86400 or row['start']>=86400 or row.get('gain',0)>300:raise ValueError('请核对时长、起点和音量（0–300%）')
        if kind=='captions':
            row['text']=self.words.get('1.0','end-1c').strip()
            if not row['text']:raise ValueError('请输入字幕')
        if kind=='voices' and row['duration']>voice(row['file'])['duration']+.001:raise ValueError('时长超过原始音频')
        self.mark();self.data[kind][i]=row;self.draw(f'{kind}-{i}')

    def move(self,step):
        kind,i,_=self.selected();rows=self.data[kind]
        if kind!='clips':raise ValueError('旁白和字幕请直接改成片起点')
        if 0<=i+step<len(rows):
            self.mark();rows.insert(i+step,rows.pop(i));self.draw(f'{kind}-{i+step}')

    def remove(self):
        kind,i,_=self.selected();self.mark();self.data[kind].pop(i);self.draw(f'{kind}-{i}')

    def replace(self):
        kind,i,_=self.selected();old=self.data[kind][i]
        if kind=='captions':raise ValueError('修改文字后点击应用修改')
        name=filedialog.askopenfilename(initialdir=Path.home()/'Desktop',filetypes=[('素材','*.wav' if kind=='voices' else '*.mp4 *.mov *.MP4 *.MOV')])
        if not name:return
        row=voice(name,old['start']) if kind=='voices' else clip(name,0,min(old['duration'],length(Path(name))))
        row['gain']=old['gain'];self.mark();self.data[kind][i]=row;self.draw(f'{kind}-{i}')

    def export(self):
        if (self.dirty or not self.path) and not self.store():return
        snapshot=deepcopy(self.data)
        self.run(lambda:render_project(snapshot,self.report),'生成新的 1080p 视频…')
