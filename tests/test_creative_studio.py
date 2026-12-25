from pathlib import Path
import struct
import tempfile
import unittest
from tools import creative_studio as cs, asset_3d

class CreativeStudioTests(unittest.TestCase):
    def test_variants(self):
        for preset in cs.PRESETS:
            for theme in cs.THEMES:
                for lang in cs.TEXT:
                    with self.subTest(preset=preset,theme=theme,lang=lang):
                        a=cs.payloads(preset,theme,lang)
                        self.assertEqual(a,cs.payloads(preset,theme,lang))
                        page=a['preview.html'].decode('utf-8')
                        self.assertIn('lang="'+lang+'"',page)
                        self.assertIn("default-src 'none'",page)
                        self.assertNotIn('<script',page)
                        self.assertNotIn('https://',page)
                        self.assertIn('<h1>',page)
                        self.assertIn('Apache License',a['LICENSE.txt'].decode('utf-8'))
    def test_motion_controls(self):
        page=cs.motion_page('mint','en').decode()
        for value in ('type="checkbox"','for="play"','animation-play-state:paused','animation-play-state:running','prefers-reduced-motion:reduce'):
            self.assertIn(value,page)

    def test_geometry(self):
        for size in (1,2,3,4):
            for theme in cs.THEMES:
                raw=cs.cube(theme,size)
                doc,body=asset_3d.parse(raw)
                self.assertTrue(asset_3d.inspect(raw)['subset_passed'])
                xyz=list(struct.iter_unpack('<3f',body[:288]))
                normals=list(struct.iter_unpack('<3f',body[288:576]))
                idx=struct.unpack('<36H',body[576:])
                self.assertEqual(len(set(xyz)),8)
                self.assertEqual(set(normals),{(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)})
                self.assertEqual(max(max(v) for v in xyz),size/2)
                self.assertEqual(min(min(v) for v in xyz),-size/2)
                for a,b,c in zip(idx[::3],idx[1::3],idx[2::3]):
                    u=[xyz[b][i]-xyz[a][i] for i in range(3)]
                    v=[xyz[c][i]-xyz[a][i] for i in range(3)]
                    cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
                    self.assertGreater(sum(x*y for x,y in zip(cross,normals[a])),0)
                    self.assertEqual(normals[a],normals[b])
                    self.assertEqual(normals[b],normals[c])


    def test_build_verify_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            for preset in cs.PRESETS:
                dest=Path(td)/preset
                report=cs.build(dest,preset,'amber','ru')
                self.assertEqual(report['recipe'],cs.PRESETS[preset])
                self.assertTrue(cs.verify(dest)['verified'])
                before={p.name:p.read_bytes() for p in dest.iterdir()}
                with self.assertRaises(FileExistsError):
                    cs.build(dest,preset)
                self.assertEqual(before,{p.name:p.read_bytes() for p in dest.iterdir()})
                extra=dest/'extra.txt'
                extra.write_bytes(b'fixture')
                with self.assertRaises(ValueError):
                    cs.verify(dest)
                extra.unlink()
                with (dest/'preview.html').open('ab') as f:
                    f.write(b'changed')
                with self.assertRaises(ValueError):
                    cs.verify(dest)

    def test_manifest_strict(self):
        with tempfile.TemporaryDirectory() as td:
            dest=Path(td)/'sample'
            cs.build(dest,'editorial-grid')
            p=dest/'manifest.json'
            p.write_bytes(p.read_bytes()+b' ')
            with self.assertRaises(ValueError):
                cs.verify(dest)

    def test_invalid_settings(self):
        for args in (('missing','mint','en',1),('cube-glb','other','en',1),
                     ('cube-glb','mint','xx',1),('cube-glb','mint','en',True),
                     ('cube-glb','mint','en',0),('cube-glb','mint','en',5),
                     ('editorial-grid','mint','en',2)):
            with self.subTest(args=args),self.assertRaises(ValueError):
                cs.payloads(*args)


if __name__=='__main__':
    unittest.main()
