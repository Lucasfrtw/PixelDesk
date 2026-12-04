import tempfile
import unittest
from pathlib import Path
from PIL import Image
from image_ops import convert

class Tests(unittest.TestCase):
    def test_resize_alpha_collision(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);src=base/'original.png';Image.new('RGBA',(800,400),(255,0,0,0)).save(src)
            a=convert(src,base,'JPEG',200);b=convert(src,base,'JPEG',200)
            self.assertNotEqual(a,b)
            with Image.open(a) as result:self.assertEqual(result.size,(200,100));self.assertEqual(result.mode,'RGB')
            self.assertTrue(src.exists())
    def test_invalid_settings(self):
        with self.assertRaises(ValueError):convert(Path('nope'),Path('output'),'GIF')
    def test_png_no_upscale(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'image.png';Image.new('RGBA',(20,10)).save(src);dst=convert(src,root,'PNG',100)
            with Image.open(dst) as result:self.assertEqual(result.size,(20,10));self.assertEqual(result.mode,'RGBA')

    def test_metadata_removed(self):
        with tempfile.TemporaryDirectory() as d:
            from PIL.PngImagePlugin import PngInfo
            root=Path(d);src=root/'private.png';meta=PngInfo();meta.add_text('Comment','private value')
            Image.new('RGB',(10,10)).save(src,pnginfo=meta)
            dst=convert(src,root,'PNG',100)
            with Image.open(dst) as result:self.assertNotIn('Comment',result.info)
