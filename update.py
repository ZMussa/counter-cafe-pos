"""Back up the café database and fast-forward a Git installation."""
import argparse
import os
import sqlite3
import subprocess
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from server import ROOT, database_path


def git(*args):
    return subprocess.run(
        ['git', *args], cwd=ROOT, check=True, text=True, stdout=subprocess.PIPE
    ).stdout.strip()


def backup(database):
    directory = Path(os.environ.get('CAFE_BACKUPS', ROOT / 'backups')).expanduser()
    directory.mkdir(mode=0o700, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    destination = directory / f'cafe-{stamp}.sqlite3'
    destination.touch(mode=0o600,exist_ok=False)
    with closing(sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)) as source:
        with closing(sqlite3.connect(destination)) as target:
            source.backup(target)
            if target.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
                raise RuntimeError('The database backup did not pass its integrity check.')
    return destination


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--backup-only',action='store_true',help='Copy the database without changing the app')
    args = parser.parse_args()
    if not args.backup_only and git('status','--porcelain'):
        raise RuntimeError('Commit or move local source changes before updating.')
    database = database_path()
    if database.exists():
        print(f'Backed up café data to {backup(database)}', flush=True)
    elif args.backup_only:
        raise RuntimeError('No café database found.')
    if args.backup_only:
        return
    print(git('pull', '--ff-only'))
    print('Restart Counter to use the updated version.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, sqlite3.Error, subprocess.CalledProcessError) as error:
        raise SystemExit(f'Update stopped: {error}')
