"""Author: Sandeep Belgavi. Issuer clock offset vs PyJWT decode outcome, with and without leeway (HS256, synthetic key)."""
import json, time, jwt
KEY = "local-test-key-not-a-secret-0123456789"
def mint(skew, ttl=300, nbf=True):
    now = int(time.time()) + skew          # issuer clock = verifier clock + skew
    claims = {"sub": "Geetha", "iat": now, "exp": now + ttl}
    if nbf: claims["nbf"] = now
    return jwt.encode(claims, KEY, algorithm="HS256")
def check(tok, leeway, delay=0):
    try:
        jwt.decode(tok, KEY, algorithms=["HS256"], leeway=leeway); return "accepted"
    except jwt.PyJWTError as e:
        return type(e).__name__ + ": " + str(e)
rows = []
for skew in (-400, -301, -295, -30, 0, 2, 30, 90):
    for leeway in (0, 60):
        rows.append({"issuer_skew_s": skew, "leeway_s": leeway, "with_nbf": check(mint(skew), leeway), "iat_only": check(mint(skew, nbf=False), leeway)})
for r in rows: print(json.dumps(r))
print(json.dumps({"pyjwt": jwt.__version__}))
