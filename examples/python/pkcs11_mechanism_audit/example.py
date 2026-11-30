"""Audit a synthetic HSM key inventory for RSA signing oracles. Author: Sandeep Belgavi.

Run: python example.py   (prints JSON matching expected.json)
"""
import json
import audit

INVENTORY = [
    {'label': 'invoice-signing-2019', 'type': 'RSA', 'modulus_bits': 1024, 'sign': True, 'allowed_mechanisms': None},
    {'label': 'legacy-token-signer', 'type': 'RSA', 'modulus_bits': 1024, 'sign': True,
     'allowed_mechanisms': ['CKM_RSA_PKCS'], 'direct_access': True},
    {'label': 'catalogue-feed-sha512', 'type': 'RSA', 'modulus_bits': 1024, 'sign': True,
     'allowed_mechanisms': ['CKM_RSA_PKCS'], 'direct_access': False, 'caller_bytes': {'CKM_RSA_PKCS': 64}},
    {'label': 'order-receipts-sha256', 'type': 'RSA', 'modulus_bits': 1024, 'sign': True,
     'allowed_mechanisms': ['CKM_RSA_PKCS'], 'direct_access': False, 'caller_bytes': {'CKM_RSA_PKCS': 32}},
    {'label': 'release-signing-2024', 'type': 'RSA', 'modulus_bits': 3072, 'sign': True,
     'allowed_mechanisms': ['CKM_SHA256_RSA_PKCS', 'CKM_SHA256_RSA_PKCS_PSS']},
    {'label': 'partner-api-2023', 'type': 'RSA', 'modulus_bits': 2048, 'sign': True,
     'allowed_mechanisms': ['CKM_RSA_X_509', 'CKM_SHA256_RSA_PKCS']},
    {'label': 'backup-wrap-key', 'type': 'AES', 'sign': False},
]

if __name__ == '__main__':
    print(json.dumps({'threshold_bytes_1024': audit.threshold_bytes(1024), 'threshold_bytes_2048': audit.threshold_bytes(2048),
                      'keys': [audit.audit(k) for k in INVENTORY], 'toy_raw_oracle': audit.toy_raw_oracle_demo()}, indent=1))
