"""Classify RSA signing keys by how much of the signed block their callers choose. Author: Sandeep Belgavi.

Reads a key inventory (synthetic here; export your own from your HSM tooling) and, for each RSA key
with signing enabled, looks at the mechanisms it allows and at what its callers pass. Classes follow
Figure 5 of the Google DeepMind working paper "Modular Roots from a Restricted Oracle" (6 November
2026), for a modulus of n bytes:
  raw_oracle          CKM_RSA_X_509, or no CKA_ALLOWED_MECHANISMS at all (any mechanism the token
                      supports, raw RSA included): the caller chooses the whole block
  format_no_obstacle  CKM_RSA_PKCS with caller data of more than about half the block (65 of 128
                      bytes at 1024 bits): the paper shows the format no longer restricts the attack
  digest_at_threshold CKM_RSA_PKCS with a caller-supplied 64-byte digest at 1024 bits
  digest_affine       CKM_RSA_PKCS with a shorter caller-supplied digest (32 bytes): a harder,
                      asymptotic-only result
  hash_inside         CKM_SHA256_RSA_PKCS and similar: the device hashes, the caller chooses no byte
Caller bytes for CKM_RSA_PKCS are a property of who can reach the key: with direct access (the default
here) a caller chooses up to n - 11 bytes. Separately, any RSA signing key under 2048 bits is flagged for retirement: NIST SP 800-131A Rev. 2
does not approve it for generating signatures. The paper's results are about 1024-bit keys; at 2048
bits they are asymptotic estimates only.
"""
import math

HASH_INSIDE = {'CKM_SHA256_RSA_PKCS', 'CKM_SHA384_RSA_PKCS', 'CKM_SHA512_RSA_PKCS',
               'CKM_SHA256_RSA_PKCS_PSS', 'CKM_SHA384_RSA_PKCS_PSS', 'CKM_SHA512_RSA_PKCS_PSS'}
RANK = ['raw_oracle', 'format_no_obstacle', 'digest_at_threshold', 'digest_affine', 'hash_inside', 'not_signing']


def threshold_bytes(modulus_bits):
    """Smallest caller-chosen length l (bytes) with 8l >= log2(N)/2 + 2.1, the paper's Theorem 4.1 bound."""
    return math.ceil((modulus_bits / 2 + 2.1) / 8)


def classify_mechanism(mech, modulus_bits, caller_bytes):
    n = modulus_bits // 8
    if mech == 'CKM_RSA_X_509':
        return 'raw_oracle', n
    if mech in HASH_INSIDE:
        return 'hash_inside', 0
    if mech == 'CKM_RSA_PKCS':
        chosen = min(caller_bytes if caller_bytes is not None else n - 11, n - 11)
        if chosen >= threshold_bytes(modulus_bits):
            return 'format_no_obstacle', chosen
        if chosen * 8 >= modulus_bits // 2:
            return 'digest_at_threshold', chosen
        return 'digest_affine', chosen
    return 'not_signing', 0


def audit(key):
    if key['type'] != 'RSA' or not key.get('sign', False):
        return {'label': key['label'], 'class': 'not_signing', 'actions': []}
    bits = key['modulus_bits']
    allowed = key.get('allowed_mechanisms')
    mechs = allowed if allowed is not None else ['CKM_RSA_X_509', 'CKM_RSA_PKCS', 'CKM_SHA256_RSA_PKCS']
    # The token cannot check that CKM_RSA_PKCS input is a DigestInfo. If anyone can call the key directly,
    # they choose up to n - 11 bytes whatever the usual application sends.
    direct = key.get('direct_access', True)
    per = {m: classify_mechanism(m, bits, None if direct else key.get('caller_bytes', {}).get(m)) for m in mechs}
    worst = min((c for c, _ in per.values()), key=RANK.index)
    actions = []
    if allowed is None:
        actions.append('set CKA_ALLOWED_MECHANISMS; with no list the key can be used with raw RSA')
    if any(c in ('raw_oracle', 'format_no_obstacle', 'digest_at_threshold') for c, _ in per.values()):
        actions.append('remove caller-formatted mechanisms; sign through a hash-inside mechanism such as CKM_SHA256_RSA_PKCS')
    if 'CKM_RSA_PKCS' in mechs and not direct:
        actions.append('only the hashing application stands between callers and CKM_RSA_PKCS; keep direct access closed or move to a hash-inside mechanism')
    if bits < 2048:
        actions.append('retire: RSA under 2048 bits is not approved for generating signatures (NIST SP 800-131A Rev. 2)')
    return {'label': key['label'], 'modulus_bits': bits, 'class': worst,
            'mechanisms': {m: {'class': c, 'caller_chosen_bytes': b} for m, (c, b) in per.items()}, 'actions': actions}


def toy_raw_oracle_demo():
    """Textbook raw RSA with a toy key shows why a raw signing interface is an oracle: signatures of
    chosen values multiply. Real attacks are far more involved; this only shows the algebra."""
    p, q, e = 61, 53, 17
    n, d = p * q, pow(17, -1, (p - 1) * (q - 1))
    sign = lambda m: pow(m, d, n)          # what a raw interface computes for any caller value m < n
    m1, m2 = 42, 55
    forged = sign(m1) * sign(m2) % n       # never asked the signer about m1 * m2
    return {'n': n, 'm1': m1, 'm2': m2, 'target': m1 * m2 % n, 'forged_signature': forged,
            'verifies': pow(forged, e, n) == m1 * m2 % n}
