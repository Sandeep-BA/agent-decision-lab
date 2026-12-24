"""Run cosign verify with the old and new threshold flags and record exit codes and key messages.

Author: Sandeep Belgavi. Usage: python run_verify.py PATH_TO_COSIGN [IMAGE] > measured_cosign.json
It needs network access to the registry and to the public Sigstore services. The default image is a
public release image whose signature has no signed timestamp, which is the case where the flags differ.
"""
import json
import os
import re
import subprocess
import sys

IMAGE = 'ghcr.io/berriai/litellm:v1.108.35'
IDENTITY = 'https://github.com/BerriAI/project-releaser/.github/workflows/release.yml@refs/heads/main'
ISSUER = 'https://token.actions.githubusercontent.com'
VARIANTS = [
    ('default', [], {}),
    ('--timestamp-threshold=1', ['--timestamp-threshold=1'], {}),
    ('--rekor-threshold=0', ['--rekor-threshold=0'], {}),
    ('--rekor-threshold=2', ['--rekor-threshold=2'], {}),
    ('--insecure-ignore-tlog=true', ['--insecure-ignore-tlog=true'], {}),
    ('--use-signed-timestamps=true', ['--use-signed-timestamps=true'], {}),
    ('both thresholds 0', ['--rekor-threshold=0', '--timestamp-threshold=0'], {}),
    ('COSIGN_USE_SIGNED_TIMESTAMPS=true', [], {'COSIGN_USE_SIGNED_TIMESTAMPS': 'true'}),
]
KEEP = re.compile(r'(threshold|deprecat|replace|verified|signed timestamp|expired|unsupported|WARNING|Error)', re.I)


def run(cosign, image, extra, env):
    cmd = [cosign, 'verify', image, '--certificate-identity', IDENTITY, '--certificate-oidc-issuer', ISSUER, *extra]
    p = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, **env}, timeout=300)
    lines = [l.strip() for l in p.stderr.splitlines() if KEEP.search(l)]
    return {'rc': p.returncode, 'messages': [l[:240] for l in lines][:6]}


def main(argv):
    cosign = argv[0]
    image = argv[1] if len(argv) > 1 else IMAGE
    version = subprocess.run([cosign, 'version'], capture_output=True, text=True).stdout
    v = re.search(r'GitVersion:\s*(\S+)', version)
    out = {'cosign': v.group(1) if v else version[:40], 'image': image, 'runs': {}}
    for label, extra, env in VARIANTS:
        out['runs'][label] = run(cosign, image, extra, env)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
