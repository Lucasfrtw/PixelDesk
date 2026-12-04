# PixelDesk — Batch image studio

A privacy-oriented desktop utility for preparing images for websites and online stores. Convert batches to WebP, JPEG or PNG, resize without distorting images, and control compression. Processing is local and runs in a worker thread; original files are never overwritten.

## Run
Python 3.11+ with Tkinter.
```sh
python -m pip install -r requirements.txt
python app.py
python -m unittest discover -v
```

Choose images, output format, maximum dimension and quality, then select a destination folder. JPEG conversion composites transparency on white. EXIF orientation is applied and metadata is not intentionally copied.

## Scope
Independent, AI-assisted portfolio demonstration. Core conversion tests are included; Windows packaging and end-to-end GUI testing are pending.
