from pathlib import Path
from PIL import Image, ImageOps

FORMATS={'JPEG':'.jpg','PNG':'.png','WEBP':'.webp'}

def convert(source: Path, output: Path, fmt: str='WEBP', max_side: int=1600, quality: int=85) -> Path:
    if fmt not in FORMATS or not 1 <= max_side <= 8192 or not 1 <= quality <= 100:
        raise ValueError('Invalid output settings')
    output.mkdir(parents=True,exist_ok=True)
    with Image.open(source) as original:
        if getattr(original,'n_frames',1)!=1:
            raise ValueError('Multi-frame images are not supported; select a single-frame image.')
        image=ImageOps.exif_transpose(original)
        if 'transparency' in image.info:
            image=image.convert('RGBA')
        image.thumbnail((max_side,max_side),Image.Resampling.LANCZOS)
        if fmt=='JPEG':
            rgba=image.convert('RGBA'); background=Image.new('RGB',rgba.size,'white');background.paste(rgba,mask=rgba.getchannel('A'));image=background
        elif image.mode not in ('RGB','RGBA','L'): image=image.convert('RGBA')
        sanitized=Image.new(image.mode,image.size)
        sanitized.paste(image)
        image=sanitized
        for i in range(10000):
            target=output/(source.stem+(f'-{i}' if i else '')+FORMATS[fmt])
            try: handle=target.open('xb')
            except FileExistsError: continue
            try:
                with handle: image.save(handle,format=fmt,**({'quality':quality} if fmt!='PNG' else {}))
            except Exception:
                target.unlink(missing_ok=True);raise
            return target
        raise OSError('Could not allocate output filename')
