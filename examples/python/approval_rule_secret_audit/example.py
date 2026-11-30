"""Scan the fixture settings file, then a throwaway Git repository where the file was committed and later deleted. Author: Sandeep Belgavi."""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
import audit

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / 'fixtures' / '.claude' / 'settings.local.json'


def git(repo, *args):
    subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Example', '-c', 'user.email=example@example.invalid', *args], check=True, capture_output=True)


def history_demo():
    repo = Path(tempfile.mkdtemp(prefix='approval-audit-'))
    try:
        git(repo, 'init', '-q')
        (repo / '.claude').mkdir()
        shutil.copy(FIXTURE, repo / '.claude' / 'settings.local.json')
        (repo / 'README.md').write_text('shop tools\n', encoding='utf-8')
        # -f: a global excludes file may ignore this path (Claude Code adds one when it creates the file);
        # forcing it reproduces a file that was committed by hand anyway.
        git(repo, 'add', '-f', 'README.md', '.claude/settings.local.json')
        git(repo, 'commit', '-q', '-m', 'add tools')
        git(repo, 'rm', '-q', '.claude/settings.local.json')
        (repo / '.gitignore').write_text('.claude/settings.local.json\n', encoding='utf-8')
        git(repo, 'add', '.gitignore')
        git(repo, 'commit', '-q', '-m', 'stop tracking local settings')
        found = audit.in_head(repo, audit.scan_git_history(repo))
        return {'findings_in_history': len(found), 'still_in_current_tree': sum(f['still_in_current_tree'] for f in found)}
    finally:
        shutil.rmtree(repo, ignore_errors=True)


if __name__ == '__main__':
    current = audit.scan_settings_text(FIXTURE.read_text(encoding='utf-8'), FIXTURE.relative_to(HERE).as_posix())
    out = {
        'findings': [{k: f[k] for k in ('list', 'detector', 'fingerprint')} for f in current],
        'format_only_scanner_flags': sum(f['format_only_scanner_flags_it'] for f in current),
        'reference_not_flagged': not audit.scan_command('PGPASSWORD=$PGPASSWORD psql -h db.example.internal'),
        'history': history_demo(),
    }
    print(json.dumps(out, indent=2))
