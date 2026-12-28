"""Authenticated Tuya 3.5 LAN signalling for a single Ramili WebRTC call."""

import asyncio
from contextlib import suppress
import hmac
from ipaddress import IPv4Address, IPv4Network
import json
import secrets
import string
import struct
import time
import uuid

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


_HEADER = struct.Struct(">IHIII")
_PREFIX = 0x6699
_SUFFIX = b"\x00\x00\x99\x66"
_START, _CHALLENGE, _FINISH = 3, 4, 5
_HEARTBEAT, _QUERY, _SIGNAL = 9, 16, 32
_LAN = tuple(map(IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))


class LanError(RuntimeError):
    """Only fixed error codes may leave the signalling layer."""


def _private(ip):
    try:
        address = IPv4Address(ip)
    except ValueError:
        return False
    return any(address in network for network in _LAN)


def _candidate(line, camera=None):
    if not isinstance(line, str) or len(line) > 1024:
        return None
    line = line.strip().removeprefix("a=")
    if not line.startswith("candidate:") or any(c in line for c in "\r\n\x00"):
        return None
    fields = line.split()
    if len(fields) < 8 or fields[1] != "1" or fields[2].lower() != "udp":
        return None
    if fields[6:8] != ["typ", "host"] or not _private(fields[4]):
        return None
    if camera and fields[4] != camera:
        return None
    if not fields[5].isdigit() or not fields[3].isdigit():
        return None
    try:
        if not (0 < int(fields[5]) <= 65535 and 0 <= int(fields[3]) < 2**32):
            return None
    except ValueError:
        return None
    return " ".join(fields[:8])


def _description(sdp, camera=None):
    """Collect remote candidates separately for addIceCandidate in the browser."""
    if not isinstance(sdp, str) or len(sdp) > 60000 or "\x00" in sdp:
        raise LanError("invalid_sdp")
    lines, candidates = [], []
    audio = pcmu = False
    direction = default_direction = "sendrecv"
    in_session = True
    for raw in sdp.splitlines():
        line = raw.strip()
        if not line or line == "a=end-of-candidates":
            continue
        if line.lower().startswith("a=candidate:"):
            candidate = _candidate(line, camera)
            if candidate and candidate not in candidates and len(candidates) < 8:
                candidates.append(candidate)
                if camera is None:
                    lines.append("a=" + candidate)
            continue
        if line.startswith("m="):
            in_session = False
            audio = line.startswith("m=audio ")
            if audio:
                parts = line.split()
                if pcmu or len(parts) < 4 or parts[1] == "0" or parts[2] != "UDP/TLS/RTP/SAVPF":
                    raise LanError("invalid_audio")
                pcmu = "0" in parts[3:]
                direction = default_direction
        if line in ("a=sendrecv", "a=recvonly", "a=sendonly", "a=inactive"):
            if in_session:
                default_direction = line[2:]
            elif audio:
                direction = line[2:]
        if audio and line.startswith("a=rtpmap:0 ") and line.upper() not in (
            "A=RTPMAP:0 PCMU/8000", "A=RTPMAP:0 PCMU/8000/1"
        ):
            raise LanError("no_pcmu")
        lines.append(line)
    if not lines or lines[0] != "v=0" or not any(s.startswith("a=fingerprint:") for s in lines):
        raise LanError("invalid_sdp")
    if not pcmu:
        raise LanError("no_pcmu")
    if direction not in ("sendrecv", "recvonly" if camera else "sendonly"):
        raise LanError("audio_direction")
    return "\r\n".join(lines) + "\r\n", candidates


class LanTalk:
    """One camera connection. The caller owns the deadline and calls close on release."""

    def __init__(self, host, device_id, local_key, uid, auth, moto_id):
        if not _private(host) or not device_id or not uid or not auth:
            raise LanError("invalid_camera")
        key = local_key.encode() if isinstance(local_key, str) else local_key
        if not isinstance(key, bytes) or len(key) != 16:
            raise LanError("invalid_camera")
        self.host = host
        self._key = key
        self._cipher = AESGCM(key)
        self._auth = auth
        suffix = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(8))
        self._session = f"{device_id}{int(time.time())}{suffix}"
        self._header = {
            "from": uid, "to": device_id, "moto_id": moto_id or "", "path": "lan",
            "is_pre": 0, "p2p_skill": 1635, "security_level": 3,
            "sessionid": self._session, "sub_dev_id": "", "tid": "",
        }
        self._seq = 0
        self._signal_nonce = secrets.randbits(48)
        self._writer = self._task = None
        self._write_lock = asyncio.Lock()
        self._status = asyncio.Event()
        self._ready = asyncio.Event()
        self.closed = asyncio.Event()
        self._failure = "closed"
        self._used = self._speaking = self._offered = False
        self._sdp = None
        self._candidates = []

    async def _send(self, command, payload, iv=None):
        if self.closed.is_set() or self._writer is None:
            raise LanError(self._failure)
        if len(payload) + 28 > 65535:
            raise LanError("oversize")
        self._seq += 1
        header = _HEADER.pack(_PREFIX, 0, self._seq, command, len(payload) + 28)
        nonce = iv or secrets.token_bytes(12)
        data = self._cipher.encrypt(nonce, payload, header[4:])
        self._writer.write(header + nonce + data + _SUFFIX)
        async with asyncio.timeout(1):
            await self._writer.drain()

    async def _receive(self):
        # Time out only the header, so an idle heartbeat never loses an
        # already consumed header while waiting for the encrypted body.
        for idle in range(3):
            try:
                async with asyncio.timeout(8):
                    head = await self._reader.readexactly(_HEADER.size)
                break
            except TimeoutError:
                if idle == 2:
                    raise LanError("camera_offline") from None
                async with self._write_lock:
                    await self._send(_HEARTBEAT, b"")
        prefix, _, _, command, size = _HEADER.unpack(head)
        if prefix != _PREFIX or not 28 <= size <= 65535:
            raise LanError("frame")
        async with asyncio.timeout(2):
            data = await self._reader.readexactly(size + 4)
        if data[-4:] != _SUFFIX:
            raise LanError("frame")
        try:
            payload = self._cipher.decrypt(data[:12], data[12:-4], head[4:])
        except InvalidTag:
            raise LanError("authentication") from None
        return command, payload

    async def _negotiate(self):
        local = secrets.token_bytes(16)
        await self._send(_START, local)
        command, response = await self._receive()
        if len(response) == 52 and response[:4] == bytes(4):
            response = response[4:]
        if command != _CHALLENGE or len(response) != 48:
            raise LanError("handshake")
        remote = response[:16]
        if not hmac.compare_digest(response[16:], hmac.digest(self._key, local, "sha256")):
            raise LanError("authentication")
        await self._send(_FINISH, hmac.digest(self._key, remote, "sha256"))
        mixed = bytes(a ^ b for a, b in zip(local, remote))
        self._cipher = AESGCM(self._cipher.encrypt(local[:12], mixed, None)[:16])
        self._key = None

    async def _signal(self, kind, **values):
        # Firmware expects an uppercase ASCII UUID prefix as the 3.5 GCM nonce.
        # Rotate it for each frame sharing this key, retaining the session ID.
        self._signal_nonce = (self._signal_nonce + 1) % (1 << 48)
        prefix = f"{self._signal_nonce:012X}"
        trace = str(uuid.UUID(hex=prefix + uuid.uuid4().hex[12:])).upper()
        trace_id = f"{trace}_{self._header['to']}_{int(time.time()) * 1000}"
        body = {
            "header": dict(self._header, type=kind, trace_id=trace_id),
            "msg": {"mode": "webrtc", **values},
        }
        await self._send(_SIGNAL, json.dumps(body, separators=(",", ":")).encode(), prefix.encode())

    def _accept(self, data):
        if not data.startswith(b"{"):
            data = data[4:]
        if not data.startswith(b"{"):
            return  # binary ACK
        try:
            frame = json.loads(data)
        except (ValueError, RecursionError):
            return
        if not isinstance(frame, dict):
            return
        header = frame.get("header")
        if not isinstance(header, dict):
            return
        ids = [header[k] for k in ("sessionid", "session_id") if k in header]
        if not ids or any(sid != self._session for sid in ids):
            return
        kind = header.get("type")
        if kind in ("disconnect", "reject", "error"):
            raise LanError("camera_closed")
        msg = frame.get("msg", frame.get("message"))
        if not isinstance(msg, dict):
            return
        if kind == "answer" and not self._sdp:
            self._sdp, candidates = _description(msg.get("sdp"), self.host)
        elif kind == "candidate":
            candidates = [_candidate(msg.get("candidate"), self.host)]
        else:
            return
        for line in candidates:
            if line and line not in self._candidates and len(self._candidates) < 8:
                self._candidates.append(line)
        if self._sdp and self._candidates:
            self._ready.set()

    async def _watch(self):
        try:
            while True:
                cmd, data = await self._receive()
                if cmd == _QUERY:
                    self._status.set()
                elif cmd == _SIGNAL:
                    self._accept(data)
        except LanError as exc:
            self._failure = str(exc)
        except (OSError, EOFError):
            self._failure = "camera_offline"
        finally:
            self._shutdown()

    def _shutdown(self):
        self.closed.set()
        self._status.set()
        self._ready.set()
        if self._writer:
            self._writer.close()
        self._cipher = self._auth = self._key = self._sdp = None
        self._candidates.clear()

    async def offer(self, sdp: str) -> dict:
        if self._used or self.closed.is_set():
            raise LanError("session_used")
        sdp, _ = _description(sdp)
        self._used = True
        try:
            async with asyncio.timeout(7):
                self._reader, self._writer = await asyncio.open_connection(self.host, 6668)
                local = self._writer.get_extra_info("sockname")[0]
                if not _private(local):
                    raise LanError("not_lan")
                await self._negotiate()
                await self._send(_QUERY, b"{}")
                self._task = asyncio.create_task(self._watch())
                with suppress(TimeoutError):
                    async with asyncio.timeout(1.5):
                        await self._status.wait()
                await self._signal(
                    "offer", auth=self._auth, sdp=sdp, stream_type=0,
                    datachannel_enable=False, token=[{"urls": f"stun:{local}:3478"}],
                )
                self._offered = True
                await self._ready.wait()
                if not self.closed.is_set():
                    # The cameras send adjacent trickle candidates after the SDP.
                    await asyncio.sleep(0.10)
                if self.closed.is_set():
                    raise LanError(self._failure)
                return {"sdp": self._sdp, "candidates": list(self._candidates)}
        except TimeoutError:
            await self.close()
            raise LanError("timeout") from None
        except (OSError, EOFError):
            await self.close()
            raise LanError("camera_offline") from None
        except BaseException:
            await self.close()
            raise

    async def speaker(self, enabled: bool):
        if not isinstance(enabled, bool):
            raise LanError("invalid_speaker")
        async with self._write_lock:
            if self.closed.is_set() or not self._ready.is_set():
                raise LanError(self._failure)
            if self._speaking == enabled:
                return
            # Remember a possible ON even if its drain is interrupted.
            if enabled:
                self._speaking = True
            try:
                await self._signal("speaker", cmdValue=int(enabled))
            except OSError:
                raise LanError("speaker_failed") from None
            self._speaking = enabled

    async def close(self):
        async with self._write_lock:
            try:
                if self._offered and not self.closed.is_set():
                    if self._speaking:
                        with suppress(OSError, LanError):
                            await self._signal("speaker", cmdValue=0)
                    with suppress(OSError, LanError):
                        await self._signal("disconnect", close_reason=4, close_reason_local=0)
            finally:
                self._shutdown()
                if self._task:
                    self._task.cancel()
                    with suppress(asyncio.CancelledError):
                        await self._task
                if self._writer:
                    with suppress(OSError, TimeoutError):
                        async with asyncio.timeout(1):
                            await self._writer.wait_closed()
