"""Back up the café database and fast-forward a Git installation."""
import sqlite3
import subprocess
from contextlib import closing
from datetime import datetime, timezone

from server import ROOT, database_path


def git(*args):
    return subprocess.run(
        ['git', *args], cwd=ROOT, check=True, text=True, stdout=subprocess.PIPE
    ).stdout.strip()


def backup(database):
    directory = ROOT / 'backups'
    directory.mkdir(mode=0o700, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    destination = directory / f'cafe-{stamp}.sqlite3'
    with closing(sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)) as source:
        with closing(sqlite3.connect(destination)) as target:
            source.backup(target)
            if target.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
                raise RuntimeError('The database backup did not pass its integrity check.')
    return destination


def main():
    if git('status', '--porcelain'):
        raise RuntimeError('Commit or move local source changes before updating.')
    database = database_path()
    if database.exists():
        print(f'Backed up café data to {backup(database)}', flush=True)
    print(git('pull', '--ff-only'))
    print('Restart Counter to use the updated version.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, sqlite3.Error, subprocess.CalledProcessError) as error:
        raise SystemExit(f'Update stopped: {error}')
