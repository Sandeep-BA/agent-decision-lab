"""Rewrite cosign verify arguments from the deprecated flags to the 3.1.7 thresholds, with warnings.

Author: Sandeep Belgavi. Standard library only. Mappings from sigstore/cosign pull request 5230;
the warning about --use-signed-timestamps comes from the measured runs in measured_cosign_3_1_7.json.
"""
import shlex
import sys

TRUE = {'', 'true', '1', 't', 'yes'}
FALSE = {'false', '0', 'f', 'no'}


def split_flag(arg):
    if not arg.startswith('--'):
        return None, None
    name, _, value = arg[2:].partition('=')
    return name, value.lower()


def migrate(args, env=None):
    """Return (new_args, notes). notes are strings; those starting with 'CHECK' need a decision."""
    out, notes = [], []
    for arg in args:
        name, value = split_flag(arg)
        if name == 'insecure-ignore-tlog':
            if value in TRUE:
                out.append('--rekor-threshold=0')
                notes.append('insecure-ignore-tlog=true became --rekor-threshold=0 (same meaning, still insecure)')
            else:
                notes.append('insecure-ignore-tlog=false dropped (it was the default)')
            continue
        if name == 'private-infrastructure':
            if value in TRUE:
                out.append('--rekor-threshold=0')
                notes.append('private-infrastructure=true became --rekor-threshold=0')
            else:
                notes.append('private-infrastructure=false dropped')
            continue
        if name == 'use-signed-timestamps':
            if value in TRUE:
                out.append('--timestamp-threshold=1')
                notes.append('CHECK use-signed-timestamps=true became --timestamp-threshold=1, which is stricter: '
                             'it requires a signed timestamp, while the old flag only verified one if present. '
                             'Run verify on real images before switching; drop the flag instead if no timestamp is expected.')
            else:
                notes.append('use-signed-timestamps=false dropped')
            continue
        if name in ('rekor-threshold', 'timestamp-threshold'):
            n = int(value or '1')
            if n > 1:
                notes.append(f'CHECK {name}={n} is rejected for signatures not in the Sigstore bundle format')
        out.append(arg)
    for var in ('COSIGN_USE_SIGNED_TIMESTAMPS', 'COSIGN_INSECURE_IGNORE_TLOG', 'COSIGN_PRIVATE_INFRASTRUCTURE'):
        if env and var in env:
            notes.append(f'CHECK environment variable {var} is deprecated; set the threshold flag instead')
    if any(a.startswith(('--rekor-threshold', '--timestamp-threshold')) for a in out):
        notes.append('requires cosign 3.1.7 or newer: 3.1.6 fails with unknown flag')
    return out, notes


def main(argv):
    line = ' '.join(argv) if argv else ('cosign verify registry.belgavi.example/desk:1.4 --certificate-identity-regexp .* '
                                        '--certificate-oidc-issuer https://issuer.example --insecure-ignore-tlog=true --use-signed-timestamps')
    new, notes = migrate(shlex.split(line))
    print('before:', line)
    print('after: ', ' '.join(shlex.quote(a) for a in new))
    for n in notes:
        print(' -', n)


if __name__ == '__main__':
    main(sys.argv[1:])
