#!/usr/bin/env python3
"""Build translated pure-QML .plasmoid and Debian packages without CMake."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run([str(a) for a in args],check=True)


def single_line(value):
    if not isinstance(value,str) or not value.strip() or '\n' in value or '\r' in value:
        raise ValueError('Package control fields must be nonempty single lines')
    return value


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT)
    parser.add_argument('--output',type=Path,default=ROOT/'dist')
    parser.add_argument('--tag')
    parser.add_argument('--format',choices=['all','plasmoid','deb'],default='all')
    args=parser.parse_args()
    source=args.source.resolve()
    meta=json.loads((source/'package/metadata.json').read_text())['KPlugin']
    config=json.loads((source/'packaging/release.json').read_text())
    version=meta['Version']
    name=config['package']
    if not re.fullmatch(r'[0-9]+\.[0-9]+(?:\.[0-9]+)?',version):
        parser.error('metadata version must be X.Y or X.Y.Z')
    if args.tag and args.tag != 'v'+version:
        parser.error(f'tag {args.tag!r} does not match metadata version {version}')
    if not re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*',name):
        parser.error('invalid RPM/Debian package name')
    if re.search(r'^\s*add_subdirectory\(plugin\)',(source/'package/CMakeLists.txt').read_text(),re.M):
        parser.error('This builder supports pure QML only; package the compiled plugin separately')
    for tool in ['msgfmt']+(['dpkg-deb'] if args.format!='plasmoid' else []):
        if not shutil.which(tool): parser.error(f'missing build tool: {tool}; use the CI Dockerfile')
    run('python3',ROOT/'scripts/validate-metadata.py',source/'package/metadata.json')
    plugin=meta['Id']
    with tempfile.TemporaryDirectory(prefix='plasmoid-release-') as tmp:
        work=Path(tmp)
        payload=work/'applet'
        payload.mkdir()
        shutil.copy2(source/'package/metadata.json',payload)
        shutil.copytree(source/'package/contents',payload/'contents')
        for file in ['LICENSE','NOTICE.md']: shutil.copy2(source/file,payload)
        shutil.copytree(source/'LICENSES',payload/'LICENSES')
        for po in sorted((source/'translate').glob('*/*.po')):
            catalog=payload/'contents/locale'/po.parent.name/'LC_MESSAGES'/f'plasma_applet_{plugin}.mo'
            catalog.parent.mkdir(parents=True,exist_ok=True)
            run('msgfmt','--check','--check-format','-o',catalog,po)
        artifacts=[]
        if args.format!='deb':
            archive=work/f'{name}-{version}.plasmoid'
            with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
                for path in sorted(payload.rglob('*')):
                    if path.is_file(): z.write(path,path.relative_to(payload))
            artifacts.append(archive)
        if args.format!='plasmoid':
            debroot=work/'deb'
            share=debroot/'usr/share'
            shutil.copytree(payload,share/'plasma/plasmoids'/plugin)
            shutil.copytree(payload/'contents/locale',share/'locale')
            docs=share/'doc'/name
            docs.mkdir(parents=True)
            shutil.copy2(source/'README.md',docs)
            author=meta['Authors'][0]
            fields={'Package':name,'Version':version+'-1','Architecture':'all','Section':'kde','Priority':'optional',
                    'Maintainer':f"{author['Name']} <{author['Email']}>",'Homepage':meta['Website'],
                    'Depends':', '.join(config['debian_dependencies']),'Description':meta['Description']}
            control=''.join(key+': '+single_line(value)+'\n' for key,value in fields.items())
            (debroot/'DEBIAN').mkdir()
            (debroot/'DEBIAN/control').write_text(control)
            deb=work/f'{name}_{version}-1_all.deb'
            run('dpkg-deb','--root-owner-group','--build',debroot,deb)
            artifacts.append(deb)
        output=args.output.resolve()
        output.mkdir(parents=True,exist_ok=True)
        for artifact in artifacts: shutil.copy2(artifact,output/artifact.name)
        (output/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(a.read_bytes()).hexdigest()}  {a.name}\n' for a in artifacts))
    print(f'Packages written to {output}')


if __name__=='__main__': main()
