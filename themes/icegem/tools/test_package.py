"""跨平台复核发行包：版本、资源一致性、Xcursor 结构、别名与校验值。"""
from pathlib import Path, PurePosixPath
import hashlib
import base64
import json
import re
import struct
import tarfile
import unittest
import zipfile
from urllib.parse import unquote

ROOT=Path(__file__).resolve().parents[1]

class PackageTests(unittest.TestCase):
    """直接验证用户下载的安装包，不仅验证本地构建目录。"""
    def test_historical_windows_archives(self):
        for version, digest in {
            '4.0': '3fe514214132b23614136316c937e06039ebddc3451dca6e377a7fa169cdcf9a',
            '4.2': '34ddca9d0261e191a864e8936512dff5aec214d5a8bf4abb842c8943b46a6c92',
        }.items():
            path = ROOT / f'dist/IceGem-{version}-Color-Collection.zip'
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),digest)

    def test_windows_package(self):
        """安装包中的源文件、二进制及五色所有 CUR/ANI 与本次构建保持一致。"""
        theme = json.loads((ROOT/'theme.json').read_text(encoding='utf-8'))
        with zipfile.ZipFile(ROOT/theme['package']) as archive:
            index = archive.read('IceGem-Colors/IceGem-Colors-Preview.html').decode()
            for path in (ROOT/'variants/icegem_render').glob('*.py'):
                self.assertEqual(archive.read('IceGem-Colors/icegem_render/'+path.name),path.read_bytes())
            self.assertIsNone(archive.testzip())
            # 正式包仅保留默认安装入口，不再要求用户切到专用 32px 方案。
            self.assertFalse(any('-32px.cmd' in name or name.endswith('/TRIAL.txt') for name in archive.namelist()))
            for color in ('IceBlue','Violet','RosePink','Mint','Amber'):
                folder=ROOT/'variants'/color
                # 预览仅改变数据 URL 编码，恢复后必须与正式 HTML 完全一致。
                html=archive.read(f'IceGem-Colors/{color}/preview/IceGem-Preview.html').decode()
                restored=re.sub(r'data:image/svg\+xml,([^"]+)',
                                lambda match:'data:image/svg+xml;base64,'+base64.b64encode(unquote(match[1]).encode()).decode(),
                                html)
                self.assertEqual(restored,(folder/'preview/IceGem-Preview.html').read_text(encoding='utf-8'))
                # 安装包必须携带当前渲染源码，确保解压后能够重建已确认的展台设计。
                self.assertEqual(archive.read(f'IceGem-Colors/{color}/tools/build.py'),(folder/'tools/build.py').read_bytes())
                metadata = json.loads(archive.read(f'IceGem-Colors/{color}/theme.json'))
                self.assertEqual(metadata['version'],theme['version'])
                self.assertIn(metadata['gemstone'],index)
                self.assertIn(metadata['gemstone'],html)
                self.assertIn(f'IceGem-Colors/Install-{color}.cmd',archive.namelist())
                # 安装器必须接受当前静态资源，检查器也必须识别对应动态资源。
                installer=archive.read(f'IceGem-Colors/{color}/Install-IceGem.ps1').decode('utf-8')
                # 动态安装映射必须包含不可用状态，不能只生成 ANI 却仍安装 CUR。
                animated=re.search(r"\$animatedStates=@\(([^)]+)\)",installer).group(1)
                animated = set(re.findall(r"'([^']+)'", animated))
                self.assertIn('unavailable',animated)
                self.assertEqual(len(animated),theme['animated_states'])
                for role in animated:
                    folder_in_zip = f'IceGem-Colors/{color}/cursors/multi/'
                    blob = archive.read(folder_in_zip+f'icegem-{role}.ani')
                    first = blob.index(b'fram') + 4
                    tag,length = struct.unpack_from('<4sI',blob,first)
                    self.assertEqual(tag,b'icon')
                    static = archive.read(folder_in_zip+f'icegem-{role}.cur')
                    self.assertEqual(static,blob[first+8:first+8+length],(color,role))
                for size in ('32','48','64','multi'):
                    data=archive.read(f'IceGem-Colors/{color}/cursors/{size}/icegem-unavailable.ani')
                    self.assertEqual(data[:4],b'RIFF')
                    self.assertEqual(struct.unpack_from('<3I',data,20),(36,125,125))
                checker=archive.read(f'IceGem-Colors/{color}/Check-Link.ps1').decode('utf-8')
                expected=dict(re.findall(r"'(32|48|64|multi)'='([A-F0-9]{64})'",installer))
                for size in ('32','48','64','multi'):
                    for ext in ('cur','ani'):
                        digest=hashlib.sha256(archive.read(f'IceGem-Colors/{color}/cursors/{size}/icegem-link.{ext}')).hexdigest().upper()
                        self.assertIn(digest,checker)
                        if ext=='cur':self.assertEqual(expected[size],digest)
                for path in (folder/'cursors').rglob('*'):
                    if path.is_file():self.assertEqual(archive.read('IceGem-Colors/'+color+'/'+path.relative_to(folder).as_posix()),path.read_bytes())
            for path in (ROOT/'companion').iterdir():
                if path.is_file() and not path.name.startswith('.'):
                    self.assertEqual(archive.read('IceGem-Colors/companion/'+path.name),path.read_bytes())

    def test_linux_package(self):
        """校验五尺寸、每角色时间表、预乘 Alpha、可见热点以及所有符号链接目标。"""
        path=ROOT/'dist/IceGem-4.4-Linux.tar.gz'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),path.with_name(path.name+'.sha256').read_text().split()[0])
        with tarfile.open(path) as archive:
            metadata=json.load(archive.extractfile('IceGem-Linux/manifest.json'))
            self.assertEqual(metadata['version'],'4.4-linux.1')
            self.assertEqual(len(metadata['themes']),10)
            for color in ('IceBlue','Violet','RosePink','Mint','Amber'):
                source=archive.extractfile(f'IceGem-Linux/source/variants/{color}/tools/build.py').read()
                # Linux 固定保留 4.4 历史发行，不再与 Windows 当前源码强制同步。
                self.assertIn(b"'working': (1,)*96",source)
                # Both 4.4 archives exist, one predating the animated text pedestal.
                text_timing = ({'frames':75,'periodMs':3000} if b'def text_pedestal_svg' in source
                               else {'frames':1,'periodMs':0})
                for role in ('text','vertical-text'):
                    self.assertEqual(metadata['animation'][role],text_timing)
            files={entry.name:entry for entry in archive.getmembers()}
            for line in archive.extractfile('IceGem-Linux/SHA256SUMS').read().decode().splitlines():
                digest,name=line.split('  ',1)
                self.assertEqual(hashlib.sha256(archive.extractfile('IceGem-Linux/'+name).read()).hexdigest(),digest)
            cursor_count=0
            for name,entry in files.items():
                if entry.issym():
                    target=str(PurePosixPath(name).parent/entry.linkname)
                    self.assertIn(target,files)
                    self.assertTrue(files[target].isfile())
                if '/cursors/' not in name or not entry.isfile():continue
                role=next(role for role,aliases in metadata['aliases'].items() if aliases[0]==PurePosixPath(name).name)
                timing=metadata['animation'][role]
                frames=timing['frames'] if '-Animated/' in name else 1
                data=archive.extractfile(entry).read()
                self.assertEqual(struct.unpack_from('<4I',data),(0x72756358,16,0x10000,frames*5))
                end=16+12*frames*5
                periods={size:0 for size in metadata['sizes']}
                for index in range(frames*5):
                    kind,size,offset=struct.unpack_from('<3I',data,16+index*12)
                    self.assertEqual(offset,end)
                    h,t,n,v,w,height,hx,hy,delay=struct.unpack_from('<9I',data,offset)
                    self.assertEqual((h,t,n,v,w,height),(36,0xfffd0002,size,1,size,size))
                    self.assertTrue(0<=hx<size and 0<=hy<size)
                    pixels=data[offset+36:offset+36+size*size*4]
                    self.assertEqual(len(pixels),size*size*4)
                    self.assertGreater(pixels[(hy*size+hx)*4+3],0)
                    self.assertTrue(all(max(b,g,r)<=a for b,g,r,a in struct.iter_unpack('4B',pixels)))
                    periods[size]+=delay
                    end=offset+36+len(pixels)
                self.assertEqual(end,len(data))
                self.assertEqual(set(periods.values()),{timing['periodMs'] if frames>1 else 0})
                cursor_count+=1
            self.assertEqual(cursor_count,180)

if __name__=='__main__':
    unittest.main()
