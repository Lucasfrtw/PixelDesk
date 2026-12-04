import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from threading import Thread, Event
from queue import Queue, Empty
from image_ops import convert

class App(tk.Tk):
    def __init__(self):
        super().__init__();self.title('PixelDesk | Batch Image Studio');self.geometry('720x560');self.minsize(580,480)
        self.configure(bg='#121722');self.paths=[];self.results=Queue();self.busy=False;self.cancel_event=Event();self.closing=False
        style=ttk.Style(self);style.theme_use('clam');style.configure('TFrame',background='#121722');style.configure('TLabel',background='#121722',foreground='#e7edf8');style.configure('TButton',padding=9);style.configure('Title.TLabel',font=('Segoe UI',24,'bold'));style.configure('Sub.TLabel',foreground='#aab8d0')
        frame=ttk.Frame(self,padding=24);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='PixelDesk',style='Title.TLabel').pack(anchor='w');ttk.Label(frame,text='Batch resize and convert images. Everything stays on your device.',style='Sub.TLabel',wraplength=620).pack(anchor='w',pady=(0,20))
        bar=ttk.Frame(frame);bar.pack(fill='x');self.add=ttk.Button(bar,text='Add images',command=self.pick);self.add.pack(side='left');self.clear=ttk.Button(bar,text='Clear',command=self.reset);self.clear.pack(side='left',padx=8)
        self.listbox=tk.Listbox(frame,bg='#1c2636',fg='#e7edf8',selectbackground='#364d72',relief='flat',height=8);self.listbox.pack(fill='both',expand=True,pady=12)
        opts=ttk.Frame(frame);opts.pack(fill='x',pady=8);self.format=tk.StringVar(value='WEBP');self.side=tk.StringVar(value='1600');self.quality=tk.StringVar(value='85')
        for label,var,values in [('Format',self.format,['WEBP','JPEG','PNG']),('Max side (px)',self.side,None),('Quality',self.quality,None)]:
            box=ttk.Frame(opts);box.pack(side='left',fill='x',expand=True,padx=(0,8));ttk.Label(box,text=label).pack(anchor='w');widget=ttk.Combobox(box,textvariable=var,values=values,state='readonly',width=12) if values else ttk.Entry(box,textvariable=var,width=12);widget.pack(fill='x')
        self.progress=ttk.Progressbar(frame,mode='determinate');self.progress.pack(fill='x',pady=5)
        self.status=tk.StringVar(value='Ready');ttk.Label(frame,textvariable=self.status,wraplength=640).pack(anchor='w',pady=10);self.run=ttk.Button(frame,text='Choose destination & convert',command=self.start);self.run.pack(fill='x');self.cancel=ttk.Button(frame,text='Cancel remaining images',command=self.cancel_event.set);self.cancel.pack(fill='x',pady=(8,0));self.cancel.state(['disabled']);self.protocol('WM_DELETE_WINDOW',self.close_window);self.after(100,self.poll)
    def pick(self):
        for name in filedialog.askopenfilenames(filetypes=[('Images','*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff'),('All files','*.*')]):
            path=Path(name)
            if path not in self.paths:self.paths.append(path);self.listbox.insert('end',path.name)
    def reset(self):self.paths.clear();self.listbox.delete(0,'end');self.progress['value']=0
    def start(self):
        if not self.paths:return messagebox.showinfo('No images','Add images first.')
        try:
            side,quality=int(self.side.get()),int(self.quality.get());fmt=self.format.get()
            if not 1<=side<=8192 or not 1<=quality<=100:raise ValueError
        except ValueError:return messagebox.showerror('Invalid settings','Use max side 1–8192 and quality 1–100.')
        dest=filedialog.askdirectory()
        if not dest:return
        self.busy=True;self.cancel_event.clear();self.cancel.state(['!disabled'])
        for w in (self.add,self.clear,self.run):w.state(['disabled'])
        paths=list(self.paths);self.status.set('Converting...');self.progress['maximum']=len(paths);self.progress['value']=0
        def worker():
            failures=[];processed=0
            for i,path in enumerate(paths,1):
                if self.cancel_event.is_set():break
                processed=i
                try:convert(path,Path(dest),fmt,side,quality)
                except Exception as exc:failures.append(f'{path.name}: {exc}')
                self.results.put(('progress',(i,f'Processed {i}/{len(paths)}')))
            self.results.put(('done',(processed-len(failures),failures,len(paths)-processed)))
        Thread(target=worker,daemon=True).start()
    def close_window(self):
        if self.busy:
            self.closing=True;self.cancel_event.set();self.status.set('Finishing current image before closing...');return
        self.destroy()
    def poll(self):
        try:
            while True:
                kind,data=self.results.get_nowait()
                if kind=='progress':
                    count,label=data;self.progress['value']=count;self.status.set(label)
                else:
                    count,failures,skipped=data;self.status.set(f'{count} converted · {len(failures)} failed · {skipped} skipped');self.busy=False;self.cancel.state(['disabled'])
                    for w in (self.add,self.clear,self.run):w.state(['!disabled'])
                    if self.closing:self.destroy();return
                    if failures:messagebox.showwarning('Conversion report','\n'.join(failures[:10]) + (f'\n…and {len(failures)-10} more' if len(failures)>10 else ''))
        except Empty:pass
        self.after(100,self.poll)

if __name__=='__main__':App().mainloop()
