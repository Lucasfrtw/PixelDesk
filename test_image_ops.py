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

    def test_color_key_transparency(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'key.png'
            Image.new('RGB',(10,10),(255,0,0)).save(src,transparency=(255,0,0))
            dst=convert(src,root,'PNG',100)
            with Image.open(dst) as result:
                self.assertEqual(result.convert('RGBA').getpixel((0,0))[3],0)

    def test_multiframe_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'animation.gif'
            Image.new('RGB',(10,10),'red').save(src,save_all=True,append_images=[Image.new('RGB',(10,10),'blue')],duration=100)
            with self.assertRaisesRegex(ValueError,'Multi-frame'):
                convert(src,root,'PNG')
            self.assertFalse((root/'animation.png').exists())
