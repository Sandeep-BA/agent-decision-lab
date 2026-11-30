"""Clock skew between a token issuer and a verifier: which tokens PyJWT accepts, and what leeway costs.

Author: Sandeep Belgavi. Companion to https://aicassindra.com/blogs/security/jwt_clock_skew_leeway.html
model() restates PyJWT 2.15.1's checks (jwt/api_jwt.py): reject when iat > now + leeway or nbf > now + leeway
(ImmatureSignatureError), and when exp <= now - leeway (ExpiredSignatureError).
skew = issuer clock minus verifier clock, in seconds; age = seconds since the token was minted on the
issuer's clock. Synthetic HS256 key; nothing leaves the machine.
"""
import json
import sys
import time


def model(skew, age, ttl, leeway):
    """Outcome when a token minted with iat = nbf = mint time on the issuer clock is checked `age` seconds
    later on the verifier clock. iat in the future: skew > age + leeway. Expired: skew + ttl + leeway <= age."""
    if skew > age + leeway:
        return "ImmatureSignatureError (iat)"
    if skew + ttl + leeway <= age:
        return "ExpiredSignatureError"
    return "accepted"


def acceptance_window(ttl, leeway, skew):
    """Verifier-clock interval after minting in which the token is accepted: (start, end) seconds."""
    return max(0.0, skew - leeway), skew + ttl + leeway


def leeway_for(observed_skews, margin=5):
    """Smallest whole-second leeway that covers every observed |skew| plus a margin."""
    return int(max(abs(s) for s in observed_skews)) + margin


def pyjwt_decode(skew, ttl, leeway, key="local-test-key-not-a-secret-0123456789", has_nbf=True):
    import jwt
    now = int(time.time()) + skew
    claims = {"sub": "Geetha", "iat": now, "exp": now + ttl}
    if has_nbf:
        claims["nbf"] = now
    token = jwt.encode(claims, key, algorithm="HS256")
    try:
        jwt.decode(token, key, algorithms=["HS256"], leeway=leeway)
        return "accepted"
    except jwt.ImmatureSignatureError as e:
        return "ImmatureSignatureError (iat)" if "iat" in str(e) else "ImmatureSignatureError (nbf)"
    except jwt.ExpiredSignatureError:
        return "ExpiredSignatureError"


if __name__ == "__main__":
    rows = []
    for skew in (-400, -301, -295, -30, 0, 2, 30, 90):
        for leeway in (0, 60):
            rows.append({"skew": skew, "leeway": leeway, "model": model(skew, 0, 300, leeway)})
    print(json.dumps({"rows": rows, "window_ttl300_leeway60_skew0": acceptance_window(300, 60, 0),
                      "leeway_for_observed": leeway_for([0.4, -1.8, 2.6, -0.2])}, indent=2))
    sys.exit(0)
