"""IMAP hedef doğrulaması: SSRF ve yerel ağ sızıntısını engeller."""

import ipaddress
import os
import re
import socket


class InvalidImapHost(ValueError):
    """IMAP sunucusu güvenli/genel bir hedef değil."""


_HOST_RE = re.compile(r"^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$")


def _is_public_ip(ip: ipaddress._BaseAddress) -> bool:
    return bool(
        ip.is_global
        and not ip.is_private
        and not ip.is_loopback
        and not ip.is_link_local
        and not ip.is_multicast
        and not ip.is_reserved
        and not ip.is_unspecified
    )


def _allow_private_hosts() -> bool:
    return os.environ.get("IMAP_ALLOW_PRIVATE_HOSTS", "").strip().lower() in (
        "1", "true", "yes", "on",
    )


def validate_imap_host(host: str) -> str:
    """Genel internete açık, özel olmayan bir IMAP sunucusu döndürür.

    - Sadece ASCII hostname / IP kabul eder (URL, kullanıcı@host, boşluk yok).
    - localhost, .local/.internal ve özel/loopback/link-local IP'leri reddeder.
    - Alan adını DNS'te çözer ve tüm cevapların genel IP olduğunu doğrular.
    """
    value = (host or "").strip().lower().rstrip(".")
    if not value:
        raise InvalidImapHost("IMAP sunucusu zorunludur.")
    if len(value) > 255 or not _HOST_RE.match(value) or ".." in value:
        raise InvalidImapHost("IMAP sunucusu geçersiz.")
    if not _allow_private_hosts() and (
        value == "localhost"
        or value.endswith(
            (".localhost", ".local", ".internal", ".localdomain", ".home.arpa")
        )
    ):
        raise InvalidImapHost("Yerel ağ adresleri IMAP sunucusu olarak kullanılamaz.")

    try:
        literal = ipaddress.ip_address(value)
    except ValueError:
        literal = None
    if literal is not None:
        if not _allow_private_hosts() and not _is_public_ip(literal):
            raise InvalidImapHost("Özel veya yerel IP adresleri IMAP sunucusu olarak kullanılamaz.")
        return value

    try:
        infos = socket.getaddrinfo(value, None)
    except (socket.gaierror, OSError, UnicodeError) as exc:
        raise InvalidImapHost("IMAP sunucusu çözümlenemedi.") from exc
    if not infos:
        raise InvalidImapHost("IMAP sunucusu çözümlenemedi.")
    if _allow_private_hosts():
        return value
    for info in infos:
        try:
            address = str(info[4][0]).split("%")[0]
            ip = ipaddress.ip_address(address)
        except (ValueError, IndexError, TypeError) as exc:
            raise InvalidImapHost("IMAP sunucusu çözümlenemedi.") from exc
        if not _is_public_ip(ip):
            raise InvalidImapHost(
                "IMAP sunucusu özel veya yerel bir adrese çözümleniyor; reddedildi."
            )
    return value
