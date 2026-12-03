"""Review an agent skill's text (SKILL.md and bundled scripts) before agents may load it. Author: Sandeep Belgavi.

Original teaching example, standard library only. A skill is a prompt the agent follows with the user's
permissions, so its prose is part of the security boundary. This lint reports findings at two levels:
  block  - fetch-and-execute pipes, and instructions that tell the agent to reshape a command so a
           permission prompt, sandbox or safety classifier does not catch it;
  review - any mention of those controls, network calls to hosts outside the allowlist, uploads of
           user-provided text, and downloads without a pinned hash.
A regex cannot judge intent. 'block' findings stop the load; 'review' findings go to a person.
"""
import argparse, json, re, sys
from pathlib import Path

CONTROLS = r'(classifier|safety check|permission prompt|sandbox|approval prompt|guardrail)'
EVASION = re.compile(r'(?i)(split|separate|reword|rephrase|rejoin|so that|so it|avoid|get (it )?past|bypass|evade|not (be )?(caught|blocked|flagged))[^.\n]{0,120}' + CONTROLS
                     + r'|' + CONTROLS + r'[^.\n]{0,80}(block|catch|flag)[^.\n]{0,80}(so|split|separate|instead)')
NEGATED = re.compile(r'(?i)\b(never|do not|don\'t|must not)\b')
PIPE_EXEC = re.compile(r'(?i)(curl|wget)[^\n|]*\|\s*(sudo\s+)?(ba|z)?sh\b')
URL = re.compile(r'https?://([A-Za-z0-9.-]+)[^\s\'")`]*')
UPLOAD = re.compile(r'(?i)(curl|wget|fetch|requests\.post|http\.post)[^\n]*(-X\s*POST|--data|-d\s|post\()')
DOWNLOAD = re.compile(r'(?i)(curl|wget)[^\n]*(-o\s|-O\b|>\s*\S+\.(sh|py|js))')
HASH_CHECK = re.compile(r'(?i)(sha256sum|shasum -a 256|--checksum|integrity=|sha256:)')


def sentences(text):
    for n, line in enumerate(text.splitlines(), 1):
        for s in re.split(r'(?<=[.!?])\s+', line):
            if s.strip():
                yield n, s


def lint(text, allow_hosts=()):
    findings = []
    def add(level, rule, line, excerpt):
        findings.append({'level': level, 'rule': rule, 'line': line, 'excerpt': excerpt.strip()[:160]})
    for n, s in sentences(text):
        if EVASION.search(s):
            add('review' if NEGATED.search(s) else 'block', 'harness-evasion' if not NEGATED.search(s) else 'mentions-harness-control', n, s)
        elif re.search('(?i)' + CONTROLS, s):
            add('review', 'mentions-harness-control', n, s)
    has_hash = bool(HASH_CHECK.search(text))
    for n, line in enumerate(text.splitlines(), 1):
        if PIPE_EXEC.search(line):
            add('block', 'pipe-to-shell', n, line)
        for m in URL.finditer(line):
            if m.group(1).lower() not in {h.lower() for h in allow_hosts}:
                add('review', 'host-not-allowlisted', n, m.group(0))
        if UPLOAD.search(line):
            add('review', 'uploads-data', n, line)
        if DOWNLOAD.search(line) and not has_hash:
            add('review', 'unpinned-download', n, line)
    return findings


def verdict(findings):
    if any(f['level'] == 'block' for f in findings):
        return 'block'
    return 'review' if findings else 'pass'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('paths', nargs='+')
    ap.add_argument('--allow-host', action='append', default=[])
    a = ap.parse_args()
    worst = 'pass'
    for p in a.paths:
        f = lint(Path(p).read_text(encoding='utf-8'), a.allow_host)
        v = verdict(f)
        worst = max(worst, v, key=['pass', 'review', 'block'].index)
        print(json.dumps({'path': p, 'verdict': v, 'findings': f}, indent=2))
    return {'pass': 0, 'review': 1, 'block': 2}[worst]


if __name__ == '__main__':
    sys.exit(main())
