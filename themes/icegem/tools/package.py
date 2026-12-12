"""Package IceGem for Windows and optionally Linux."""
from pathlib import Path
import argparse
import base64
import hashlib
import importlib.util
import io
import json
import re
import tarfile
import zipfile
from urllib.parse import quote

ROOT=Path(__file__).resolve().parents[1]
THEME=json.loads((ROOT/'theme.json').read_text(encoding='utf-8'))
VERSION=THEME['version']
COLORS=THEME['variants']
SHARED=ROOT/'variants/icegem_render'


def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def package(windows_only=True):
    """打包当前构建资源与安装器，保持历史发行包不变并生成新校验清单。"""
    dist=ROOT/'dist'
    dist.mkdir(exist_ok=True)
    windows=dist/f'IceGem-{VERSION}-Color-Collection.zip'
    staged=windows.with_suffix('.tmp.zip')
    with zipfile.ZipFile(staged,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
        for path in sorted(SHARED.glob('*.py')):
            archive.write(path, 'IceGem-Colors/icegem_render/'+path.name)
        links=[]
        for color in COLORS:
            folder=ROOT/'variants'/color
            info=json.loads((folder/'theme.json').read_text(encoding='utf-8'))
            if info['theme']!=color or info['version']!=VERSION:
                raise ValueError(f'Mismatched theme metadata for {color}')
            links.append(f'<a href="{color}/preview/IceGem-Preview.html">'
                         f'<img src="{color}/preview/icegem-normal-64.png" alt="">'
                         f'<b>{info["gemstone"]}</b><small>{color}</small></a>')
            for path in sorted(folder.rglob('*')):
                if not path.is_file() or '__pycache__' in path.parts or 'animation' in path.parts:
                    continue
                entry='IceGem-Colors/'+color+'/'+path.relative_to(folder).as_posix()
                if path.name=='IceGem-Preview.html':
                    # SVG 内容不变，仅将 Base64 改成 URL 编码，便于 ZIP 复用相同文本片段。
                    html=re.sub(r'data:image/svg\+xml;base64,([A-Za-z0-9+/=]+)',
                                lambda match:'data:image/svg+xml,'+quote(base64.b64decode(match[1]).decode(),safe='/= :;(),.-_'),
                                path.read_text(encoding='utf-8'))
                    archive.writestr(entry,html)
                else:
                    archive.write(path,entry)
            launcher=f'@echo off\r\npushd "%~dp0{color}"\r\ncall Install.cmd %*\r\npopd\r\n'
            archive.writestr(f'IceGem-Colors/Install-{color}.cmd',launcher)
        for path in sorted((ROOT/'companion').iterdir()):
            if path.is_file() and not path.name.startswith('.'):
                archive.write(path,'IceGem-Colors/companion/'+path.name)
        archive.writestr('IceGem-Colors/Start-Companion.cmd','@echo off\r\ncall "%~dp0companion\\Start.cmd"\r\n')
        # 分色页面直接预览对应安装资源，减少重复内嵌帧与不一致的动画时间表。
        archive.writestr('IceGem-Colors/IceGem-Colors-Preview.html',f'''<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>IceGem {VERSION}</title><style>
body{{margin:12vh auto;padding:0 6vw;max-width:960px;font:16px system-ui;background:#101b2b;color:#eef6ff}}
main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin:48px 0}}
a{{display:grid;justify-items:center;padding:24px 0;gap:10px;color:inherit;text-decoration:none}}
a:hover,a:focus-visible{{background:#22314a}}small,p{{color:#b4c5da}}
</style><h1>IceGem {VERSION}</h1><p>选择一颗宝石，预览全部 18 种指针。</p>
<main>{''.join(links)}</main><p>双击对应的 Install-配色名.cmd 安装。例如，海蓝宝使用 Install-IceBlue.cmd。</p></html>''')
        archive.writestr('IceGem-Colors/README.txt',f'IceGem {VERSION}\nInstall: Install-<Color>.cmd\nOptional interaction: Start-Companion.cmd\nCompanion does not change the cursor theme or start automatically at login.\n')
    with zipfile.ZipFile(staged) as archive:
        assert archive.testzip() is None
        assert 'IceGem-Colors/companion/IceGem-Companion.exe' in archive.namelist()
    staged.replace(windows)
    print(f'Windows {VERSION} packaged',flush=True)
    if windows_only:
        return

    linux=load_module('icegem_linux',ROOT/'linux/build.py')
    metadata={'version':f'{VERSION}-linux.1','sizes':linux.SIZES,'themes':[],'aliases':linux.ALIASES,'animation':{}}
    # payload 只存常规文件；别名独立保存为 tar 符号链接，不需要宿主的 symlink 权限。
    payload={name:(ROOT/'linux'/name).read_bytes() for name in ('Install.sh','install.py','README.md','build.py','requirements-build.txt','validate.py')}
    for path in sorted(SHARED.glob('*.py')):
        payload['source/variants/icegem_render/'+path.name]=path.read_bytes()
    aliases={}
    for color in COLORS:
        path=ROOT/'variants'/color/'tools/build.py'
        renderer=load_module(color,path)
        payload[f'source/variants/{color}/tools/build.py']=path.read_bytes()
        for name,names in linux.ALIASES.items():
            rates=renderer.ANIMATIONS.get(name,(0,))
            count=len(rates)
            metadata['animation'][name]={'frames':count,'periodMs':round(sum(rates)*1000/60)}
            images=[(n,linux.hotspot(renderer,name,n),round(sum(rates[:f+1])*1000/60)-round(sum(rates[:f])*1000/60),renderer.render(renderer.geometry(name,f),n)) for n in linux.SIZES for f in range(count)]
            for mode in ('Animated','Static'):
                theme=f'IceGem-{color}-{mode}'
                prefix=f'themes/{theme}'
                selected=images if mode=='Animated' else [(n,h,0,im) for n,h,_,im in images[::count]]
                payload[f'{prefix}/cursors/{names[0]}']=linux.encode(selected)
                for alias in names[1:]:
                    aliases[f'{prefix}/cursors/{alias}']=names[0]
                if name=='normal':
                    metadata['themes'].append(theme)
                    payload[prefix+'/index.theme']=f'[Icon Theme]\nName=IceGem {color} {mode}\nComment=Crystal motion\nInherits=Adwaita\n'.encode()
                    payload[prefix+'/.icegem-linux']=b'IceGem-Linux-v1\n'
        print(color+' Xcursor encoded',flush=True)
    payload['manifest.json']=(json.dumps(metadata,indent=2)+'\n').encode()
    (ROOT/'linux/manifest.json').write_bytes(payload['manifest.json'])
    payload['SHA256SUMS']=(''.join(hashlib.sha256(data).hexdigest()+'  '+name+'\n' for name,data in sorted(payload.items()))).encode()
    target=dist/f'IceGem-{VERSION}-Linux.tar.gz'
    staged=target.with_suffix('.tmp.gz')
    with tarfile.open(staged,'w:gz') as archive:
        for name,data in sorted(payload.items()):
            entry=tarfile.TarInfo('IceGem-Linux/'+name)
            entry.size=len(data);entry.mode=0o755 if name=='Install.sh' else 0o644
            archive.addfile(entry,io.BytesIO(data))
        for name,destination in sorted(aliases.items()):
            entry=tarfile.TarInfo('IceGem-Linux/'+name)
            entry.type=tarfile.SYMTYPE;entry.linkname=destination;entry.mode=0o777
            archive.addfile(entry)
    staged.replace(target)
    target.with_name(target.name+'.sha256').write_text(hashlib.sha256(target.read_bytes()).hexdigest()+'  '+target.name+'\n',encoding='utf-8')
    print(f'Linux {VERSION} packaged with SHA256',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--windows-only',action='store_true',help='Only repack Windows resources and companion')
    # Linux 不再跟随日常发行，仅显式要求时才重新编码 Xcursor。
    parser.add_argument('--with-linux',action='store_true',help='显式同时生成 Linux 包；默认仅 Windows')
    args=parser.parse_args()
    if args.windows_only and args.with_linux:parser.error('平台选项不能同时使用')
    package(windows_only=not args.with_linux)
