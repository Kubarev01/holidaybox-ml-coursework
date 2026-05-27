from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from fastapi import HTTPException, status

from holidaybox_ml.config.settings import settings
from holidaybox_ml_api.schemas.auth import TokenPair


@dataclass(frozen=True)
class TokenPayload:
    sub: str
    jti: str
    exp: int
    token_type: str


class RedisClient:
    def __init__(self, url: str) -> None:
        parsed = urlparse(url)
        self.host = parsed.hostname or "localhost"
        self.port = parsed.port or 6379
        self.password = parsed.password
        self.username = parsed.username
        self.db = int(parsed.path.lstrip("/") or "0")

    async def setex(self, key: str, ttl: int, value: str) -> Any:
        return await self.command("SETEX", key, str(ttl), value)

    async def exists(self, key: str) -> int:
        return int(await self.command("EXISTS", key))

    async def delete(self, key: str) -> int:
        return int(await self.command("DEL", key))

    async def command(self, *parts: str) -> Any:
        reader, writer = await asyncio.open_connection(self.host, self.port)
        try:
            if self.password:
                auth_parts = ["AUTH"]
                if self.username:
                    auth_parts.append(self.username)
                auth_parts.append(self.password)
                await self._send(writer, *auth_parts)
                await self._read(reader)
            if self.db:
                await self._send(writer, "SELECT", str(self.db))
                await self._read(reader)

            await self._send(writer, *parts)
            return await self._read(reader)
        finally:
            writer.close()
            await writer.wait_closed()

    @staticmethod
    async def _send(writer: asyncio.StreamWriter, *parts: str) -> None:
        encoded = [part.encode() for part in parts]
        payload = [f"*{len(encoded)}\r\n".encode()]
        for part in encoded:
            payload.append(f"${len(part)}\r\n".encode())
            payload.append(part + b"\r\n")
        writer.write(b"".join(payload))
        await writer.drain()

    @classmethod
    async def _read(cls, reader: asyncio.StreamReader) -> Any:
        prefix = await reader.readexactly(1)
        if prefix == b"+":
            return (await reader.readline()).rstrip(b"\r\n").decode()
        if prefix == b":":
            return int((await reader.readline()).rstrip(b"\r\n"))
        if prefix == b"$":
            length = int((await reader.readline()).rstrip(b"\r\n"))
            if length == -1:
                return None
            value = await reader.readexactly(length)
            await reader.readexactly(2)
            return value.decode()
        if prefix == b"-":
            message = (await reader.readline()).rstrip(b"\r\n").decode()
            raise RuntimeError(message)
        raise RuntimeError("Unexpected Redis response")


class AuthService:
    def __init__(self) -> None:
        self._redis: RedisClient | None = None

    def redis(self) -> RedisClient:
        if self._redis is None:
            self._redis = RedisClient(settings.redis_url)
        return self._redis

    async def login(self, username: str, password: str) -> TokenPair:
        if not (
            hmac.compare_digest(username, settings.auth_username)
            and hmac.compare_digest(password, settings.auth_password)
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
            )

        return await self.issue_pair(username)

    async def issue_pair(self, username: str) -> TokenPair:
        now = int(time.time())
        access_ttl = settings.jwt_access_token_expire_minutes * 60
        refresh_ttl = settings.jwt_refresh_token_expire_days * 24 * 60 * 60
        access_jti = str(uuid.uuid4())
        refresh_jti = str(uuid.uuid4())

        access_token = self._encode(
            {
                "sub": username,
                "jti": access_jti,
                "type": "access",
                "iat": now,
                "exp": now + access_ttl,
            }
        )
        refresh_token = self._encode(
            {
                "sub": username,
                "jti": refresh_jti,
                "type": "refresh",
                "iat": now,
                "exp": now + refresh_ttl,
            }
        )

        await self.redis().setex(self._refresh_key(refresh_jti), refresh_ttl, username)
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=access_ttl,
        )

    async def refresh(self, refresh_token: str) -> TokenPair:
        payload = self.decode(refresh_token, expected_type="refresh")
        refresh_key = self._refresh_key(payload.jti)
        refresh_exists = await self.redis().exists(refresh_key)
        if not refresh_exists or await self.is_blacklisted(payload):
            raise self.credentials_error()

        await self.blacklist(payload)
        await self.redis().delete(refresh_key)
        return await self.issue_pair(payload.sub)

    async def logout(self, access_token: str, refresh_token: str | None) -> None:
        access_payload = self.decode(access_token, expected_type="access")
        await self.blacklist(access_payload)

        if refresh_token:
            refresh_payload = self.decode(refresh_token, expected_type="refresh")
            await self.blacklist(refresh_payload)
            await self.redis().delete(self._refresh_key(refresh_payload.jti))

    async def require_access(self, token: str) -> TokenPayload:
        payload = self.decode(token, expected_type="access")
        if await self.is_blacklisted(payload):
            raise self.credentials_error()
        return payload

    async def is_blacklisted(self, payload: TokenPayload) -> bool:
        return bool(await self.redis().exists(self._blacklist_key(payload)))

    async def blacklist(self, payload: TokenPayload) -> None:
        ttl = max(payload.exp - int(time.time()), 1)
        await self.redis().setex(self._blacklist_key(payload), ttl, "1")

    def decode(self, token: str, expected_type: str) -> TokenPayload:
        try:
            header_raw, payload_raw, signature = token.split(".")
            signed = f"{header_raw}.{payload_raw}".encode()
            expected_signature = self._sign(signed)
            if not hmac.compare_digest(signature, expected_signature):
                raise ValueError("bad signature")

            payload = json.loads(self._b64decode(payload_raw))
            exp = int(payload["exp"])
            token_type = str(payload["type"])
            if exp <= int(time.time()) or token_type != expected_type:
                raise ValueError("expired or wrong token type")

            return TokenPayload(
                sub=str(payload["sub"]),
                jti=str(payload["jti"]),
                exp=exp,
                token_type=token_type,
            )
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            raise self.credentials_error()

    @staticmethod
    def credentials_error() -> HTTPException:
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    def _encode(self, payload: dict[str, Any]) -> str:
        header = {"alg": settings.jwt_algorithm, "typ": "JWT"}
        header_raw = self._b64encode(json.dumps(header, separators=(",", ":")).encode())
        payload_raw = self._b64encode(json.dumps(payload, separators=(",", ":")).encode())
        signature = self._sign(f"{header_raw}.{payload_raw}".encode())
        return f"{header_raw}.{payload_raw}.{signature}"

    def _sign(self, value: bytes) -> str:
        digest = hmac.new(
            settings.jwt_secret_key.encode(),
            value,
            hashlib.sha256,
        ).digest()
        return self._b64encode(digest)

    @staticmethod
    def _b64encode(value: bytes) -> str:
        return base64.urlsafe_b64encode(value).rstrip(b"=").decode()

    @staticmethod
    def _b64decode(value: str) -> bytes:
        padding = "=" * (-len(value) % 4)
        return base64.urlsafe_b64decode(value + padding)

    @staticmethod
    def _refresh_key(jti: str) -> str:
        return f"auth:refresh:{jti}"

    @staticmethod
    def _blacklist_key(payload: TokenPayload) -> str:
        return f"auth:blacklist:{payload.token_type}:{payload.jti}"


auth_service = AuthService()
