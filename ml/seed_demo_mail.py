"""Demo için GreenMail'e gerçek e-postalar + PDF CV ekleri gönderir.

Ön şart: GreenMail ayakta olmalı (database/docker-compose.yml içinde
`mail` servisi; IMAP 3143, SMTP 3025, API 8080).

Kullanım:
    python3 ml/seed_demo_mail.py

Sonrası (demo hesabıyla):
    IMAP ayarları: host=mail (compose içinde) veya localhost (host'ta
    çalışan backend için), port=3143, username=ikbasvuru (GreenMail
    login adı; e-posta değil), password=DemoMail123!, SSL kapalı
    -> Kaydet -> "Şimdi senkronize et"

Gövde metinleri bilerek jenerik bırakılmıştır; sınıflandırmanın
PDF CV metninden geldiği görülebilir.
"""

import smtplib
from email.message import EmailMessage

API = "http://localhost:8080"
SMTP_HOST, SMTP_PORT = "localhost", 3025
BOX_EMAIL = "ik@basvuru.test"
# GreenMail'de teslimat e-posta adresine yapılır; IMAP girişi de aynı kimlikle
# yapılmalı (login = e-posta), yoksa mail başka kullanıcının kutusuna düşer.
BOX_LOGIN = BOX_EMAIL
BOX_PASSWORD = "DemoMail123!"


def make_pdf(lines):
    """Tek sayfalık minimal PDF üretir (xref ofsetleri doğru)."""

    def esc(s):
        return s.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")

    content_parts = ["BT /F1 16 Tf 20 TL 56 760 Td"]
    for line in lines:
        content_parts.append(f"({esc(line)}) Tj T*")
    content_parts.append("ET")
    stream = "\n".join(content_parts).encode("ascii")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_start = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_start}\n%%EOF\n"
    ).encode()
    return bytes(out)


def ensure_user():
    import json
    import urllib.request

    payload = json.dumps(
        {"email": BOX_EMAIL, "login": BOX_LOGIN, "password": BOX_PASSWORD}
    ).encode()
    req = urllib.request.Request(
        f"{API}/api/user",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            print("GreenMail kullanicisi olusturuldu:", res.status)
    except Exception as exc:  # kullanici zaten varsa API hata doner; sorun degil
        print("Kullanici olusturma atlandi:", exc)


def send_mail(from_name, from_email, subject, body, pdf_lines, pdf_name):
    msg = EmailMessage()
    msg["From"] = f"{from_name} <{from_email}>"
    msg["To"] = BOX_EMAIL
    msg["Subject"] = subject
    msg.set_content(body)
    msg.add_attachment(
        make_pdf(pdf_lines),
        maintype="application",
        subtype="pdf",
        filename=pdf_name,
    )
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as smtp:
        smtp.send_message(msg)
    print("Gonderildi:", subject)


def main():
    ensure_user()
    send_mail(
        "Zeynep Kaya",
        "zeynep@ornek.com",
        "Frontend Developer pozisyonu icin basvuru",
        "Merhaba, ilaniniz ile ilgileniyorum. CV dosyam ektedir, incelemenizi rica ederim.",
        [
            "ZEYNEP KAYA - Frontend Developer",
            "React ve TypeScript ile arayuz gelistirme deneyimi",
            "CSS, HTML ve modern JavaScript uzmanligi",
            "Kullanici deneyimi ve responsive tasarim",
        ],
        "zeynep-kaya-cv.pdf",
    )
    send_mail(
        "Mert Demir",
        "mert@ornek.com",
        "Backend Developer pozisyonu icin basvuru",
        "Merhaba, CV dosyam ektedir. Detayli bilgi icin donus yapabilirsiniz.",
        [
            "MERT DEMIR - Backend Developer",
            "Django ve PostgreSQL ile REST API gelistirme",
            "Microservice mimarisi ve sunucu tarafi gelistirme",
            "Veritabani optimizasyonu ve API tasarimi",
        ],
        "mert-demir-cv.pdf",
    )
    print(f"\nBitti. IMAP ayarlari: host=mail port=3143 username={BOX_LOGIN} password=DemoMail123! ssl=kapali")


if __name__ == "__main__":
    main()
