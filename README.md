# PixelDesk

![PixelDesk — project workflow](assets/overview.svg)

Prepare product photos, web assets and image collections without uploading them to an external service.

## Features

- Batch conversion to WebP, JPEG and PNG
- Aspect-ratio-preserving resize, EXIF orientation correction and quality controls
- Image preview with original dimensions, conversion presets and selected-file removal
- Background processing, progress, cancellation between images and error summary
- Collision-safe filenames; original files are never overwritten
- Rebuilds pixel buffers before saving to avoid carrying source metadata

## Run on Windows

Python 3.11+ with Tkinter.

```powershell
python -m pip install -r requirements.txt
python app.py
```

Choose images, output settings and a destination. For transparency in JPEG output, the application composites on white. Cancellation finishes the active image and skips the remaining batch.

Multi-frame images are rejected rather than silently discarding frames. Color-key transparency is preserved in PNG and WebP.

## Test

```sh
python -m unittest discover -v
```

Core conversion tests cover resizing, alpha, output collisions, invalid settings and PNG metadata removal. Desktop packaging and Windows GUI validation are not yet verified. Independent portfolio project.

## Windows executable

The Windows desktop build workflow packages the application using PyInstaller. Download the build artifact from a successful workflow run under the Actions tab. The executable is unsigned; packaging does not establish that it has been tested on an end-user Windows desktop.
