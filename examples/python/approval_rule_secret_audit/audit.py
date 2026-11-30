"""Find credentials stored inside remembered agent approvals, in current files and in Git history. Author: Sandeep Belgavi.

A remembered approval such as Claude Code's "Yes, and don't ask again" saves the approved command as an allow
rule. When the command carried a password as an argument or an environment assignment, the rule carries it too.
Format-based secret scanners look for token shapes (a known prefix and length); a password after PGPASSWORD= or
sshpass -p has no shape. These detectors look at the command context instead. Standard library only.
Values are never printed: findings show a short fingerprint so a person can rotate the right credential.
"""
import hashlib
import json
import re
import subprocess

SECRET_NAME = r'[A-Z0-9_]*(?:PASSWORD|PASSWD|PWD|SECRET|TOKEN|API_KEY|APIKEY|ACCESS_KEY|PRIVATE_KEY)[A-Z0-9_]*'
NOT_A_REF = r'(?![$%])'  # $VAR, ${VAR} and %VAR% are references, not values
DETECTORS = [
    ('env assignment', re.compile(r'\b(' + SECRET_NAME + r''')=(['"]?)''' + NOT_A_REF + r'''([^\s'"]{3,})\2''')),
    ('sshpass -p', re.compile(r'''\bsshpass\s+-p\s*(['"]?)''' + NOT_A_REF + r'''([^\s'"]{3,})\1''')),
    ('mysql -p', re.compile(r'''\bmysql(?:dump|admin)?\b[^|;&]*?\s-p(['"]?)''' + NOT_A_REF + r'''([^\s'"]{3,})\1''')),
    ('--password=', re.compile(r'''--password[= ](['"]?)''' + NOT_A_REF + r'''([^\s'"]{3,})\1''')),
    ('curl -u', re.compile(r'\bcurl\b[^|;&]*?\s(?:-u|--user)\s+' + r'''(['"]?)[^\s:'"]+:''' + NOT_A_REF + r'''([^\s'"@]{3,})\1''')),
    ('URL userinfo', re.compile(r'\b[a-z][a-z0-9+.-]*://[^\s/:@]+:' + NOT_A_REF + r'([^\s/@]{3,})@')),
    ('Authorization header', re.compile(r'''Authorization:\s*(?:Bearer|Basic|Token)\s+''' + NOT_A_REF + r'''([^\s'"]{8,})''')),
]
# A format-only baseline, the kind of rule a token scanner relies on. It is here to show what it misses.
FORMAT_ONLY = [re.compile(p) for p in (r'\bghp_[A-Za-z0-9]{36}\b', r'\bAKIA[0-9A-Z]{16}\b', r'\bxox[baprs]-[A-Za-z0-9-]{10,}\b', r'-----BEGIN [A-Z ]*PRIVATE KEY-----')]
RULE = re.compile(r'^(Bash|PowerShell)\((.*)\)$', re.S)


def fingerprint(value):
    return 'sha256:' + hashlib.sha256(value.encode('utf-8')).hexdigest()[:10] + f' ({len(value)} chars)'


def scan_command(command):
    """Return [(detector, fingerprint)] for every credential-looking value in one command string."""
    found = []
    for name, rx in DETECTORS:
        for m in rx.finditer(command):
            value = m.group(m.lastindex)
            found.append((name, fingerprint(value)))
    return found


def format_only(command):
    return any(rx.search(command) for rx in FORMAT_ONLY)


def rules_in(settings):
    perms = settings.get('permissions', {}) if isinstance(settings, dict) else {}
    for kind in ('allow', 'ask', 'deny'):
        for rule in perms.get(kind, []) or []:
            if isinstance(rule, str):
                m = RULE.match(rule)
                if m:
                    yield kind, m.group(2)


def scan_settings_text(text, where):
    try:
        settings = json.loads(text)
    except json.JSONDecodeError:
        return [{'where': where, 'detector': 'unparseable settings file', 'fingerprint': None, 'list': None}]
    out = []
    for kind, command in rules_in(settings):
        for det, fp in scan_command(command):
            out.append({'where': where, 'list': kind, 'detector': det, 'fingerprint': fp, 'format_only_scanner_flags_it': format_only(command)})
    return out


def scan_git_history(repo, pathspec='**/.claude/settings*.json'):
    """Scan every version of matching files in every commit reachable from any ref."""
    log = subprocess.run(['git', '-C', str(repo), 'log', '--all', '--format=%H', '--', ':(glob)' + pathspec],
                         capture_output=True, text=True, check=True).stdout.split()
    out, seen = [], set()
    for sha in log:
        files = subprocess.run(['git', '-C', str(repo), 'ls-tree', '-r', '--name-only', sha], capture_output=True, text=True, check=True).stdout.split('\n')
        for f in files:
            if re.search(r'(^|/)\.claude/settings(\.local)?\.json$', f):
                text = subprocess.run(['git', '-C', str(repo), 'show', f'{sha}:{f}'], capture_output=True, text=True).stdout
                for finding in scan_settings_text(text, f'{sha[:10]}:{f}'):
                    key = (f, finding['detector'], finding['fingerprint'])
                    if key not in seen:
                        seen.add(key)
                        out.append(finding)
    return out


def in_head(repo, findings):
    """Mark which history findings are absent from the current tree: deleting the file did not remove them."""
    head = set()
    tree = subprocess.run(['git', '-C', str(repo), 'ls-files'], capture_output=True, text=True, check=True).stdout.split('\n')
    for f in tree:
        if re.search(r'(^|/)\.claude/settings(\.local)?\.json$', f):
            text = (repo / f).read_text(encoding='utf-8') if (repo / f).exists() else ''
            head |= {x['fingerprint'] for x in scan_settings_text(text, f)}
    for x in findings:
        x['still_in_current_tree'] = x['fingerprint'] in head
    return findings
