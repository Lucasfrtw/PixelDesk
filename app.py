import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from threading import Thread, Event
from queue import Queue, Empty
from PIL import Image, ImageOps, ImageTk
from image_ops import convert

BG = '#141918'
PANEL = '#202825'
LINE = '#394640'
TEXT = '#eef3ef'
MUTED = '#a4b5ac'
ACCENT = '#9bcbb5'
PRESETS = {'Web assets': ('WEBP', 1600, 85), 'Product photos': ('JPEG', 2000, 92), 'Lossless PNG': ('PNG', 2400, 100)}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('PixelDesk | Batch Image Studio')
        self.geometry('840x650')
        self.minsize(700, 570)
        self.configure(bg=BG)
        self.paths = []
        self.results = Queue()
        self.cancel_event = Event()
        self.busy = self.closing = False
        self.preview_image = None
        self.style_widgets()
        self.build()
        self.protocol('WM_DELETE_WINDOW', self.close_window)
        self.after(100, self.poll)

    def style_widgets(self):
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('.', font=('Segoe UI', 10), background=BG, foreground=TEXT)
        style.configure('TFrame', background=BG)
        style.configure('Panel.TFrame', background=PANEL)
        style.configure('TLabel', background=BG, foreground=TEXT)
        style.configure('Panel.TLabel', background=PANEL, foreground=MUTED)
        style.configure('Title.TLabel', font=('Segoe UI', 25, 'bold'))
        style.configure('Sub.TLabel', foreground=MUTED)
        style.configure('TButton', background=PANEL, foreground=TEXT, bordercolor=LINE, padding=(12, 8))
        style.map('TButton', background=[('active', LINE)], foreground=[('disabled', MUTED)])
        style.configure('Primary.TButton', background=ACCENT, foreground='#17382b', font=('Segoe UI', 10, 'bold'))
        style.map('Primary.TButton', background=[('disabled', LINE), ('active', '#b3d8c7')], foreground=[('disabled', MUTED)])
        for name in ('TEntry', 'TCombobox'):
            style.configure(name, fieldbackground=PANEL, foreground=TEXT, background=PANEL, bordercolor=LINE, insertcolor=TEXT, padding=7)
        style.map('TCombobox', fieldbackground=[('readonly', PANEL)], foreground=[('readonly', TEXT)])
        self.option_add('*TCombobox*Listbox.background', PANEL)
        self.option_add('*TCombobox*Listbox.foreground', TEXT)
        self.option_add('*TCombobox*Listbox.selectBackground', LINE)
        style.configure('Horizontal.TProgressbar', background=ACCENT, troughcolor=PANEL, bordercolor=PANEL, lightcolor=ACCENT, darkcolor=ACCENT, thickness=8)

    def build(self):
        frame = ttk.Frame(self, padding=24)
        frame.pack(fill='both', expand=True)
        ttk.Label(frame, text='PixelDesk', style='Title.TLabel').pack(anchor='w')
        ttk.Label(frame, text='Batch image conversion · Local processing', style='Sub.TLabel').pack(anchor='w', pady=(0, 20))
        bar = ttk.Frame(frame)
        bar.pack(fill='x')
        self.add = ttk.Button(bar, text='Add images', command=self.pick)
        self.remove = ttk.Button(bar, text='Remove selected', command=self.remove_selected)
        self.clear = ttk.Button(bar, text='Clear', command=self.reset)
        for button in (self.add, self.remove, self.clear):
            button.pack(side='left', padx=(0, 8))
        self.count = tk.StringVar(value='0 images')
        ttk.Label(bar, textvariable=self.count, style='Sub.TLabel').pack(side='right')
        workspace = ttk.Frame(frame)
        workspace.pack(fill='both', expand=True, pady=14)
        workspace.columnconfigure(0, weight=3)
        workspace.columnconfigure(1, weight=2)
        workspace.rowconfigure(0, weight=1)
        files = ttk.Frame(workspace, style='Panel.TFrame', padding=10)
        files.grid(row=0, column=0, sticky='nsew', padx=(0, 12))
        ttk.Label(files, text='INPUT FILES', style='Panel.TLabel').pack(anchor='w', pady=(0, 8))
        scrollbar = ttk.Scrollbar(files)
        scrollbar.pack(side='right', fill='y')
        self.listbox = tk.Listbox(files, bg=PANEL, fg=TEXT, selectbackground=LINE, selectforeground=TEXT, relief='flat', highlightthickness=0, activestyle='none', selectmode='extended', yscrollcommand=scrollbar.set, font=('Segoe UI', 10))
        self.listbox.pack(fill='both', expand=True)
        scrollbar.configure(command=self.listbox.yview)
        self.listbox.bind('<<ListboxSelect>>', self.show_preview)
        preview = ttk.Frame(workspace, style='Panel.TFrame', padding=12)
        preview.grid(row=0, column=1, sticky='nsew')
        ttk.Label(preview, text='PREVIEW', style='Panel.TLabel').pack(anchor='w')
        self.preview = ttk.Label(preview, text='Select an image', style='Panel.TLabel', anchor='center')
        self.preview.pack(fill='both', expand=True)
        self.details = ttk.Label(preview, text='', style='Panel.TLabel', wraplength=230)
        self.details.pack(anchor='w')
        opts = ttk.Frame(frame)
        opts.pack(fill='x', pady=(0, 14))
        self.preset = tk.StringVar(value='Web assets')
        self.format = tk.StringVar(value='WEBP')
        self.side = tk.StringVar(value='1600')
        self.quality = tk.StringVar(value='85')
        fields = [('Preset', self.preset, list(PRESETS)), ('Format', self.format, ['WEBP', 'JPEG', 'PNG']), ('Max side (px)', self.side, None), ('Quality', self.quality, None)]
        self.settings = []
        for label, var, values in fields:
            box = ttk.Frame(opts)
            box.pack(side='left', fill='x', expand=True, padx=(0, 8))
            ttk.Label(box, text=label).pack(anchor='w', pady=(0, 5))
            widget = ttk.Combobox(box, textvariable=var, values=values, state='readonly', width=13) if values else ttk.Entry(box, textvariable=var, width=8)
            widget.pack(fill='x')
            self.settings.append(widget)
            if var is self.preset:
                widget.bind('<<ComboboxSelected>>', self.apply_preset)
        self.progress = ttk.Progressbar(frame, mode='determinate')
        self.progress.pack(fill='x', pady=(2, 8))
        self.status = tk.StringVar(value='Ready to convert')
        ttk.Label(frame, textvariable=self.status, style='Sub.TLabel', wraplength=650).pack(anchor='w', pady=(0, 10))
        actions = ttk.Frame(frame)
        actions.pack(fill='x')
        self.run = ttk.Button(actions, text='Choose destination & convert', command=self.start, style='Primary.TButton')
        self.run.pack(side='left', fill='x', expand=True)
        self.cancel = ttk.Button(actions, text='Cancel batch', command=self.cancel_event.set)
        self.cancel.pack(side='left', padx=(10, 0))
        self.cancel.state(['disabled'])

    def apply_preset(self, event=None):
        fmt, side, quality = PRESETS[self.preset.get()]
        self.format.set(fmt)
        self.side.set(str(side))
        self.quality.set(str(quality))

    def refresh_list(self):
        self.listbox.delete(0, 'end')
        for path in self.paths:
            self.listbox.insert('end', path.name)
        self.count.set(f'{len(self.paths)} image' + ('s' if len(self.paths) != 1 else ''))
        self.show_preview()

    def pick(self):
        for name in filedialog.askopenfilenames(filetypes=[('Images', '*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff'), ('All files', '*.*')]):
            path = Path(name)
            if path not in self.paths:
                self.paths.append(path)
        self.refresh_list()
        if self.paths:
            self.listbox.selection_set(0)
            self.show_preview()

    def remove_selected(self):
        for index in reversed(self.listbox.curselection()):
            del self.paths[index]
        self.refresh_list()

    def reset(self):
        self.paths.clear()
        self.refresh_list()
        self.progress['value'] = 0

    def show_preview(self, event=None):
        selection = self.listbox.curselection()
        if not selection:
            self.preview_image = None
            self.preview.configure(image='', text='Select an image')
            self.details.configure(text='')
            return
        try:
            path = self.paths[selection[0]]
            with Image.open(path) as source:
                image = ImageOps.exif_transpose(source)
                width, height = image.size
                image.thumbnail((240, 180), Image.Resampling.LANCZOS)
                self.preview_image = ImageTk.PhotoImage(image.convert('RGBA'))
            self.preview.configure(image=self.preview_image, text='')
            self.details.configure(text=f'{path.name}\n{width} × {height} px')
        except (OSError, ValueError, Image.DecompressionBombError):
            self.preview_image = None
            self.preview.configure(image='', text='Preview unavailable')
            self.details.configure(text='')

    def set_busy(self, value):
        self.busy = value
        for widget in (self.add, self.remove, self.clear, self.run, *self.settings):
            widget.state(['disabled'] if value else ['!disabled'])
        self.cancel.state(['!disabled'] if value else ['disabled'])

    def start(self):
        if not self.paths:
            return messagebox.showinfo('No images', 'Add images first.')
        try:
            side, quality = int(self.side.get()), int(self.quality.get())
            fmt = self.format.get()
            if not 1 <= side <= 8192 or not 1 <= quality <= 100:
                raise ValueError
        except ValueError:
            return messagebox.showerror('Invalid settings', 'Use max side 1–8192 and quality 1–100.')
        dest = filedialog.askdirectory()
        if not dest:
            return
        self.cancel_event.clear()
        self.set_busy(True)
        paths = list(self.paths)
        self.status.set('Converting…')
        self.progress['maximum'] = len(paths)
        self.progress['value'] = 0

        def worker():
            failures = []
            processed = 0
            for i, path in enumerate(paths, 1):
                if self.cancel_event.is_set():
                    break
                processed = i
                try:
                    convert(path, Path(dest), fmt, side, quality)
                except Exception as exc:
                    failures.append(f'{path.name}: {exc}')
                self.results.put(('progress', (i, f'Processed {i}/{len(paths)}')))
            self.results.put(('done', (processed-len(failures), failures, len(paths)-processed)))
        Thread(target=worker, daemon=True).start()

    def close_window(self):
        if self.busy:
            self.closing = True
            self.cancel_event.set()
            self.status.set('Finishing current image before closing…')
            return
        self.destroy()

    def poll(self):
        try:
            while True:
                kind, data = self.results.get_nowait()
                if kind == 'progress':
                    count, label = data
                    self.progress['value'] = count
                    self.status.set(label)
                else:
                    count, failures, skipped = data
                    self.status.set(f'{count} converted · {len(failures)} failed · {skipped} skipped')
                    self.set_busy(False)
                    if self.closing:
                        self.destroy()
                        return
                    if failures:
                        messagebox.showwarning('Conversion report', '\n'.join(failures[:10]))
        except Empty:
            pass
        self.after(100, self.poll)


if __name__ == '__main__':
    App().mainloop()
