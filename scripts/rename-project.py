#!/usr/bin/env python3
"""Initialize a template checkout with literal, non-shell replacements."""
import html
import json
from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
import sys

from project_identity import valid_slug

ROOT = Path(__file__).resolve().parents[1]
OLD_ID = 'myplasmoid'
OLD_DOMAIN = 'de.agundur.myplasmoid'
OLD_URL = 'https://github.com/Agundur-KDE/KDE-Plasma-Plasmoid-template'


def main():
    metadata_path = ROOT/'package/metadata.json'
    metadata = json.loads(metadata_path.read_text())
    if metadata['KPlugin']['Id'] != OLD_DOMAIN:
        raise ValueError('This checkout is already initialized; refusing a second rename')
    ident = input('Project ID (lowercase, digits, optional hyphens): ').strip()
    name = input('Display name: ').strip()
    description = input('Description (one line): ').strip()
    author = input('Author name: ').strip()
    email = input('Author email: ').strip()
    organization = input('GitHub user/org: ').strip()
    repository = input(f'GitHub repository name [{ident}]: ').strip() or ident
    if not valid_slug(ident):
        raise ValueError('Invalid ID: use lowercase letters/digits and internal hyphens')
    if not re.fullmatch(r'[A-Za-z0-9_-]+', organization):
        raise ValueError('Invalid GitHub user/org')
    if not re.fullmatch(r'[A-Za-z0-9_.-]+', repository) or repository in {'.', '..'}:
        raise ValueError('Invalid repository name')
    if not all((name, description, author, email)):
        raise ValueError('Name, description and author fields must not be empty')
    if not re.fullmatch(r'[^<>]+', author) or not re.fullmatch(r'[^@<>\s]+@[^@<>\s]+', email):
        raise ValueError('Author name and email must form a valid OBS changelog author')
    domain = f'de.agundur.{ident}'
    url = f'https://github.com/{organization}/{repository}'
    print(f'{OLD_DOMAIN} -> {domain}; repository: {url}')
    if input('Continue? [y/N] ').strip().lower() != 'y':
        return
    paths = subprocess.check_output(['git','ls-files','-z'], cwd=ROOT).decode().split('\0')
    skip = {'rename.sh','scripts/rename-project.py','tests/test_template.py','package/metadata.json'}
    replacements = [(OLD_URL,url), ('KDE-Plasma-Plasmoid-template',repository),
                    ('myplasmoidplugin',ident.replace('-','_')+'plugin'),
                    (OLD_DOMAIN,domain), (OLD_ID,ident), ('KDE-Template',name)]
    for relative in paths:
        path = ROOT/relative
        if relative in skip or not relative or path.suffix not in {'.txt','.json','.qml','.h','.cpp','.xml','.md','.sh','.po','.pot','.py','.yml','.yaml','.spec','.in'}:
            continue
        text = path.read_text()
        for old,new in replacements:
            text = text.replace(old,new)
        if relative == 'README.md':
            text = text.replace('KDE Plasma 6 Plasmoid Template',html.escape(name))
        if relative == 'package/plugin/CMakeLists.txt':
            # Package IDs allow hyphens; QML import URI segments do not.
            text = re.sub(r'URI\s+\S+', 'URI de.agundur.'+ident.replace('-','_'), text)
        path.write_text(text)
    plugin = metadata['KPlugin']
    plugin.update(Id=domain, Name=name, Description=description,
                  Authors=[{'Name':author,'Email':email}], Website=url, BugReportUrl=url+'/issues')
    metadata_path.write_text(json.dumps(metadata,indent=4)+'\n')
    timestamp = datetime.now(timezone.utc).strftime('%a %b %d %H:%M:%S UTC %Y')
    (ROOT / 'packaging/widget.changes').write_text(
        f'-------------------------------------------------------------------\n{timestamp} - {author} <{email}>\n\n'
        f'- Initial RPM packaging for {ident}.\n'
    )
    for po in (ROOT/'translate').glob(f'*/plasma_applet_{OLD_DOMAIN}.po'):
        po.rename(po.with_name(f'plasma_applet_{domain}.po'))
    print('Done. Set origin to your repository, then preview with plasmoidviewer -a package/.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, EOFError) as error:
        print(f'ERROR: {error}',file=sys.stderr)
        sys.exit(1)
