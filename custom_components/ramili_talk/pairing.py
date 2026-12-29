"""One-time owner approval for the selected Ramili cameras."""

import asyncio
import base64
import io
import json
import re
import secrets

import aiohttp
import segno

from .camera_slots import valid_slot


_ORIGINS = {
    "eu": "https://protect-eu.ismartlife.me",
    "we": "https://protect-we.ismartlife.me",
}
_CONFIG = "/api/jarvis/config"
_POLL = "/api/login/poll"
_QR = "/api/login/security/QCtoken"


class PairingError(RuntimeError):
    """Only fixed messages may cross the integration boundary."""

    def __init__(self, ru, en):
        super().__init__(en)
        self._ru = ru

    def localized(self, language):
        return self._ru if (language or "en").lower().split("-")[0] == "ru" else str(self)


def _png(token: str) -> str:
    image = io.BytesIO()
    qr = segno.make_qr("tuyaSmart--qrLogin?token=" + token, error="m")
    qr.save(image, kind="png", scale=6)
    return base64.b64encode(image.getvalue()).decode("ascii")


def _voice_config(cfg: object, device_id: str, uid: str) -> dict[str, str]:
    if not isinstance(cfg, dict) or cfg.get("id") != device_id:
        raise PairingError(
            "Tuya не подтвердила выбранную камеру.",
            "Tuya could not verify the selected camera.",
        )
    if cfg.get("supportsWebrtc") is not True:
        raise PairingError(
            "Камера не заявила поддержку WebRTC.",
            "The camera did not report WebRTC support.",
        )
    p2p = cfg.get("p2pConfig")
    if not isinstance(p2p, dict):
        p2p = {}
    auth = cfg.get("auth") or p2p.get("auth")
    moto = cfg.get("motoId") or p2p.get("motoId") or ""
    if (
        not isinstance(auth, str)
        or not 1 <= len(auth) <= 2048
        or not isinstance(moto, str)
        or len(moto) > 256
        or any(c in auth + moto for c in "\r\n\x00")
    ):
        raise PairingError(
            "Tuya не выдала параметры голосового канала.",
            "Tuya did not provide the talkback settings.",
        )
    return {"uid": uid, "auth": auth, "moto_id": moto}


class Pairing:
    """One private cookie jar, one selected Tuya region, no account discovery."""

    def __init__(self, region: str, ids: dict[str, str]) -> None:
        if region not in _ORIGINS:
            raise PairingError("Неизвестный регион Smart Life.", "Unknown Smart Life region.")
        if (
            not ids or not all(map(valid_slot, ids))
            or any(
                not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{22}", value)
                for value in ids.values()
            )
            or len(set(ids.values())) != len(ids)
        ):
            raise PairingError(
                "Проверьте привязку выбранных камер в Tuya Local.",
                "Check the selected cameras in Tuya Local.",
            )
        self._origin = _ORIGINS[region]
        self._ids = ids.copy()
        self._session: aiohttp.ClientSession | None = None
        self._token = ""

    async def _post(self, path: str, data: dict | None = None) -> object:
        if self._session is None:
            raise PairingError("Сеанс входа завершён.", "The sign-in session has ended.")
        headers = {
            "Origin": self._origin,
            "Referer": self._origin + ("/playback" if path == _CONFIG else "/login"),
            "Content-Type": "application/json; charset=utf-8",
            "X-Requested-With": "XMLHttpRequest",
        }
        try:
            async with self._session.post(
                self._origin + path, json=data, headers=headers, allow_redirects=False
            ) as response:
                if response.status != 200:
                    raise PairingError(
                        "Сервис Smart Life отклонил запрос.",
                        "Smart Life rejected the request.",
                    )
                body = bytearray()
                async for chunk in response.content.iter_chunked(16384):
                    if len(body) + len(chunk) > 262144:
                        raise PairingError(
                            "Слишком большой ответ Smart Life.",
                            "The Smart Life response was too large.",
                        )
                    body.extend(chunk)
                result = json.loads(body)
        except (aiohttp.ClientError, OSError, ValueError, RecursionError):
            raise PairingError(
                "Нет корректного ответа Smart Life.",
                "No valid response from Smart Life.",
            ) from None
        if not isinstance(result, dict):
            raise PairingError(
                "Неизвестный формат ответа Smart Life.",
                "Unexpected response format from Smart Life.",
            )
        if result.get("success") is not True:
            # The portal also uses success=false while waiting for the owner.
            if path == _POLL and result.get("success") is False:
                return None
            raise PairingError(
                "Smart Life не подтвердил запрос.",
                "Smart Life did not confirm the request.",
            )
        return result.get("result")

    async def qr(self) -> str:
        """Create a fresh approval code and render its PNG locally."""
        await self.close()
        self._session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10))
        try:
            token = await self._post(_QR)
            if (
                not isinstance(token, str)
                or not 10 <= len(token) <= 512
                or any(c in token for c in "\r\n\x00&?#")
            ):
                raise PairingError("Smart Life не выдал QR-код.", "Smart Life did not return a QR code.")
            image = await asyncio.to_thread(_png, token)
            self._token = token
            return image
        except BaseException:
            await self.close()
            raise

    async def poll(self) -> dict[str, dict[str, str]] | None:
        """Return selected RTC configurations together, or None while awaiting consent."""
        if not self._token:
            raise PairingError("Запросите новый QR-код.", "Request a new QR code.")
        waiting = False
        try:
            login = await self._post(_POLL, {"token": self._token})
            if not isinstance(login, dict) or "uid" not in login:
                waiting = True
                return None
            uid = login["uid"]
            if not isinstance(uid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,64}", uid):
                raise PairingError(
                    "Вход в Smart Life не подтверждён.",
                    "Smart Life sign-in was not confirmed.",
                )
            access = {}
            for model in self._ids:
                device_id = self._ids[model]
                cfg = await self._post(
                    _CONFIG, {"devId": device_id, "clientTraceId": secrets.token_hex(8)}
                )
                access[model] = _voice_config(cfg, device_id, uid)
            return access
        finally:
            if not waiting:
                await self.close()

    async def close(self) -> None:
        self._token = ""
        if self._session is not None:
            session, self._session = self._session, None
            session.cookie_jar.clear()
            await session.close()
