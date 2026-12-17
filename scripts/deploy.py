"""Upload only the staged storefront. Never mirror deletions on the host."""
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import quote

# Double slash selects an absolute FTP path, independent of the login directory.
ROOT = 'ftp://web35.majordomo.ru//upakovka-vrnru_new/www/'


def publish(stage):
    user = os.environ.pop('FTP_USER')
    password = os.environ.pop('FTP_PASSWORD')
    if not user or not password or any(c in user + password for c in '\r\n'):
        raise SystemExit('Missing or invalid FTP credentials')
    credential = (user + ':' + password).replace('\\', '\\\\').replace('"', '\\"')
    config = f'user = "{credential}"\n'
    if not (stage / 'index.html').is_file():
        raise SystemExit('Missing staged index.html')
    files = [p.relative_to(stage) for p in stage.rglob('*') if p.is_file()]
    # Assets first, then pages, then the homepage.
    files.sort(key=lambda p: (p.suffix == '.html', str(p) == 'index.html', str(p)))
    args = ['curl', '--disable', '--config', '-', '--ssl-reqd', '--ftp-create-dirs',
            '--fail-early', '--silent', '--show-error', '--globoff',
            '--connect-timeout', '20', '--max-time', '120', '--retry', '2']
    for path in files:
        if (stage / path).resolve() != stage / path:
            raise SystemExit(f'Unexpected symlink: {path}')
        args.extend(['--upload-file', str(path), ROOT + quote(path.as_posix())])
    subprocess.run(args, cwd=stage, input=config.encode(), check=True)
    print(f'Published {len(files)} files to {ROOT}')


if __name__ == '__main__':
    publish(Path(sys.argv[1]).resolve())
