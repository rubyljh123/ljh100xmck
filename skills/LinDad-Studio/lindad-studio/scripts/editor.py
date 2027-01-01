"""Optional Tk editor for the portable skill."""
from pathlib import Path
import queue
import sys
import threading
import tkinter as tk
from tkinter import messagebox
from timeline import load
from timeline_page import TimelinePage


def main(path=None):
    app=tk.Tk()
    app.title('LinDad Studio · 可编辑工程')
    app.geometry('1140x690')
    events=queue.Queue()
    status=tk.StringVar(value='选择视频或打开已保存工程')
    busy=False

    def report(text):
        events.put(('note',text))

    def run(job,label):
        nonlocal busy
        if busy:return
        busy=True
        status.set(label)
        def work():
            try:events.put(('done',job()))
            except Exception as exc:events.put(('error',str(exc)))
        threading.Thread(target=work,daemon=True).start()

    def poll():
        nonlocal busy
        while not events.empty():
            kind,value=events.get()
            if kind=='note':status.set(value)
            else:
                busy=False
                if kind=='error':messagebox.showerror('导出失败',value)
                status.set(str(value))
        app.after(150,poll)

    page=TimelinePage(app,run,report,status)
    page.pack(fill='both',expand=True)
    tk.Label(app,textvariable=status).pack()
    if path:page.reset(load(path),path if path.suffix=='.lindad' else None)
    def close():
        if busy:messagebox.showinfo('正在导出','请等待导出完成。')
        elif page.leave():app.destroy()
    app.protocol('WM_DELETE_WINDOW',close)
    poll()
    app.mainloop()


if __name__=='__main__':main(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None)
