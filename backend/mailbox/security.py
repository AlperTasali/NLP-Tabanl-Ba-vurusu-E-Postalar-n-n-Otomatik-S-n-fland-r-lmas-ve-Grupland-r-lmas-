"""IMAP hedef doğrulaması: SSRF ve yerel ağ sızıntısını engeller."""

import ipaddress
import os
import re
import socket


class InvalidImapHost(ValueError):
    """IMAP sunucusu güvenli/genel bir hedef değil."""


class InvalidMailboxName(ValueError):
    """IMAP posta kutusu adı komut enjeksiyonu içeriyor."""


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


def resolve_imap_host(host: str) -> tuple[str, list[str]]:
    """Geçerli genel IMAP hedefini ve bağlanılacak IP listesini tek seferde döner.

    DNS çözümü yalnızca burada yapılır; bağlantı katmanı bu IP'lere doğrudan
    bağlanır (DNS-rebinding TOCTOU engeli). Boş/geçersiz veya özel/yerel
    adreste ``InvalidImapHost`` yükseltir.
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
        return value, [str(literal)]

    try:
        infos = socket.getaddrinfo(value, None, type=socket.SOCK_STREAM)
    except (socket.gaierror, OSError, UnicodeError) as exc:
        raise InvalidImapHost("IMAP sunucusu çözümlenemedi.") from exc
    if not infos:
        raise InvalidImapHost("IMAP sunucusu çözümlenemedi.")
    addresses: list[str] = []
    for info in infos:
        try:
            address = str(info[4][0]).split("%")[0]
            ip = ipaddress.ip_address(address)
        except (ValueError, IndexError, TypeError) as exc:
            raise InvalidImapHost("IMAP sunucusu çözümlenemedi.") from exc
        if not _allow_private_hosts() and not _is_public_ip(ip):
            raise InvalidImapHost(
                "IMAP sunucusu özel veya yerel bir adrese çözümleniyor; reddedildi."
            )
        if address not in addresses:
            addresses.append(address)
    if not addresses:
        raise InvalidImapHost("IMAP sunucusu çözümlenemedi.")
    return value, addresses


def validate_imap_host(host: str) -> str:
    """Genel internete açık, özel olmayan bir IMAP sunucusu döndürür.

    - Sadece ASCII hostname / IP kabul eder (URL, kullanıcı@host, boşluk yok).
    - localhost, .local/.internal ve özel/loopback/link-local IP'leri reddeder.
    - Alan adını DNS'te çözer ve tüm cevapların genel IP olduğunu doğrular.
    """
    resolved, _addresses = resolve_imap_host(host)
    return resolved


def validate_mailbox_name(mailbox: str) -> str:
    """IMAP posta kutusu adını doğrular; komut enjeksiyonu karakterlerini reddeder."""
    value = (mailbox or "").strip()
    if not value:
        return "INBOX"
    if len(value) > 255:
        raise InvalidMailboxName("Posta kutusu adı çok uzun.")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise InvalidMailboxName("Posta kutusu adı kontrol karakteri içeremez.")
    if '"' in value or "\\" in value:
        raise InvalidMailboxName("Posta kutusu adı tırnak veya ters bölü içeremez.")
    return value
