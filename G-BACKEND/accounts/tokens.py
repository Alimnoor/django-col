# accounts/tokens.py
from django.conf import settings
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

def _ser():
    return URLSafeTimedSerializer(settings.SECRET_KEY, salt="set-password-v1")

def _ttl():
    return int(getattr(settings, "SET_PASSWORD_TOKEN_TTL", 900))  # default 15 min

def make_set_password_token(identifier: str) -> tuple[str, int]:
    token = _ser().dumps({"identifier": identifier})
    return token, _ttl()

def parse_set_password_token(token: str):
    try:
        return _ser().loads(token, max_age=_ttl())
    except (BadSignature, SignatureExpired):
        return None
# rset password tokens
def _ser_reset():
    return URLSafeTimedSerializer(settings.SECRET_KEY, salt="reset-password-v1")

def make_reset_password_token(identifier: str):
    token = _ser_reset().dumps({"identifier": identifier})
    return token, int(getattr(settings, "RESET_PASSWORD_TOKEN_TTL", 900))

def parse_reset_password_token(token: str):
    try:
        return _ser_reset().loads(token, max_age=int(getattr(settings, "RESET_PASSWORD_TOKEN_TTL", 900)))
    except (BadSignature, SignatureExpired):
        return None
