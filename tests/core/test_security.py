from datetime import timedelta

import pytest
from jose import jwt

from app.core.config import settings
from app.core.exceptions import InvalidTokenError, TokenExpiredError
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
    verify_token,
)


class TestCreateAccessToken:
    def test_creates_valid_jwt(self):
        token = create_access_token({"sub": "admin", "scope": "admin"})
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert payload["sub"] == "admin"
        assert payload["scope"] == "admin"
        assert "exp" in payload

    def test_custom_expiry(self):
        token = create_access_token({"sub": "admin"}, expires_delta=timedelta(minutes=5))
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert payload["sub"] == "admin"
        assert "exp" in payload

    def test_default_expiry_uses_settings(self):
        token = create_access_token({"sub": "admin"})
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert "exp" in payload


class TestVerifyToken:
    def test_valid_token(self):
        token = create_access_token({"sub": "admin", "scope": "admin"})
        payload = verify_token(token)
        assert payload["sub"] == "admin"
        assert payload["scope"] == "admin"

    def test_expired_token_raises(self):
        token = create_access_token({"sub": "admin"}, expires_delta=timedelta(seconds=-1))
        with pytest.raises(TokenExpiredError):
            verify_token(token)

    def test_invalid_token_raises(self):
        with pytest.raises(InvalidTokenError):
            verify_token("not.a.valid.token")

    def test_tampered_token_raises(self):
        token = create_access_token({"sub": "admin"})
        tampered = token[:-5] + "XXXXX"
        with pytest.raises(InvalidTokenError):
            verify_token(tampered)

    def test_wrong_secret_raises(self):
        token = jwt.encode(
            {"sub": "admin", "scope": "admin"},
            "wrong-secret",
            algorithm=settings.ALGORITHM,
        )
        with pytest.raises(InvalidTokenError):
            verify_token(token)


class TestPasswordHashing:
    def test_hash_and_verify(self):
        password = "securepassword123"
        hashed = hash_password(password)
        assert hashed != password
        assert verify_password(password, hashed)

    def test_wrong_password_fails(self):
        hashed = hash_password("correct_password")
        assert not verify_password("wrong_password", hashed)

    def test_different_hashes_for_same_password(self):
        password = "same_password"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        assert hash1 != hash2  # bcrypt uses random salt
        assert verify_password(password, hash1)
        assert verify_password(password, hash2)
