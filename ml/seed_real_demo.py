"""Demo hesabını gerçek CV'lerle (opensporks/resumes, CC0) doldurur.

Veri seti: 2.484 gerçek PDF özgeçmiş (24 genel kategori). Seçim,
2026-12-10'da üretim hattına (Adapter-4) test-email ucundan örnekler
yüklenerek tarandı: yazılım taksonomisinin 8 kategorisi + sınıflandırılmamış
ve %40-%97 arası değişen güvenler hedeflendi. PDF'ler multipart ile
test-email ucundan yüklenir; metin çıkarma + sınıflandırma üretim
hattından geçer. Tek manuel düzeltme: yoğun frontend anahtarlı bir CV'yi
model Backend (%41) dediği için İK Frontend'e düzeltir (sunum hikâyesi).

Kullanım:
    DEMO_API_BASE=http://localhost:18000/api python3 ml/seed_real_demo.py
    DEMO_API_BASE=https://tasnif.yilmazcs.xyz/api python3 ml/seed_real_demo.py

Demo hesabı yoksa oluşturulur (demo@basvuru.test / GucluParola123!).
Idempotenttir: aynı gönderen adresine ait örnek zaten varsa yeniden
yüklenmez; tekrar çalıştırmak veri biriktirmez. Demo hesabı silme korumalı
olduğu için mevcut kayıtlar silinmez.
"""

import json
import os
import subprocess
import sys
import tempfile
import urllib.request

BASE = os.environ.get("DEMO_API_BASE", "http://localhost:18000/api")
EMAIL = "demo@basvuru.test"
PASSWORD = "GucluParola123!"

# (opensporks satır indeksi, kod) — üretim tahminleriyle doğrulandı (bkz. üst not)
CURATED = [
    (1556, "BE"),   # Backend .917
    (1524, "BE"),   # Backend .489 (sınırda)
    (2148, "FE"),   # model Backend .412 -> manuel Frontend
    (1447, "MOB"),  # Mobile .884
    (1443, "MOB"),  # Mobile .561
    (1467, "DATA"), # Data .881
    (1439, "DATA"), # Data .441 (sınırda)
    (290, "OPS"),   # DevOps .558
    (2070, "OPS"),  # DevOps .402 (sınırda)
    (1515, "QA"),   # QA .968
    (1298, "UIUX"), # UI/UX .961
    (1545, "UIUX"), # UI/UX .817
    (2138, "NET"),  # Network .476 (sınırda)
    (1377, "NET"),  # Network .611
    (1373, "UZAK"), # sınıflandırılmamış
]

MANUAL_OVERRIDES = {2148: "Frontend Developer"}


def _parse_json(raw):
    if not raw:
        return {}
    try:
        text = raw.decode("utf-8", errors="replace") if isinstance(raw, (bytes, bytearray)) else str(raw)
        return json.loads(text)
    except (ValueError, TypeError):
        return {"_raw": str(raw)[:500]}


def call(method, path, body=None, token=None):
    req = urllib.request.Request(
        BASE + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
            **({"Authorization": f"Bearer {token}"} if token else {}),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            return res.status, _parse_json(res.read())
    except urllib.error.HTTPError as e:
        return e.code, _parse_json(e.read())


def login_or_register():
    status, data = call(
        "POST", "/auth/login/", {"email": EMAIL, "password": PASSWORD}
    )
    if status == 200:
        return data["access"]
    status, data = call(
        "POST",
        "/auth/register/",
        {
            "email": EMAIL,
            "password": PASSWORD,
            "first_name": "Demo",
            "last_name": "İK",
            "company_name": "Demo Şirketi A.Ş.",
        },
    )
    print("demo kaydi:", status, data)
    return data["access"]


def existing_by_sender(token):
    """Mevcut başvuruları gönderen adresine göre haritalar (silme yok)."""
    existing = {}
    page = 1
    while True:
        status, data = call("GET", f"/applications/?page={page}", token=token)
        if status != 200 or not isinstance(data, dict):
            break
        for item in data.get("results") or []:
            sender = (item.get("sender_email") or "").strip().lower()
            if sender:
                existing[sender] = item
        if not data.get("next"):
            break
        page += 1
    return existing


def upload_sample(token, pdf_path, codename, sender_email):
    cmd = [
        "curl", "-s", "-X", "POST", f"{BASE}/test-emails/",
        "-H", f"Authorization: Bearer {token}",
        "-F", f"name={codename}",
        "-F", f"email={sender_email}",
        "-F", f"subject={codename}",
        "-F", "body=Merhaba, CV dosyam ektedir.",
        "-F", f"attachment=@{pdf_path};type=application/pdf",
    ]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    parsed = _parse_json(out.stdout)
    if isinstance(parsed, dict) and "_raw" in parsed:
        raise RuntimeError(f"test-email yaniti JSON degil: {parsed['_raw'][:300]!r} (curl stderr: {out.stderr[:300]!r})")
    return parsed


def main():
    from datasets import load_dataset

    ds = load_dataset("opensporks/resumes", split="train")
    token = login_or_register()
    existing = existing_by_sender(token)

    label_names = ds.features["label"].names

    created = []
    counters = {}
    with tempfile.TemporaryDirectory() as tmp:
        for idx, code in CURATED:
            row = ds[int(idx)]
            label_value = row["label"]
            label = label_names[label_value] if isinstance(label_value, int) else label_value
            counters[code] = counters.get(code, 0) + 1
            codename = f"Gerçek CV · {code}-{counters[code]:02d}"
            pdf_obj = row["pdf"]
            if isinstance(pdf_obj, dict):
                data = pdf_obj["bytes"]
            elif hasattr(pdf_obj, "path"):
                with open(pdf_obj.path, "rb") as fh:
                    data = fh.read()
            else:
                data = bytes(pdf_obj)
            sender_email = f"ornek{code.lower()}{counters[code]}@ornek.com"
            if sender_email in existing:
                result = existing[sender_email]
                result["_dataset_idx"] = idx
                created.append(result)
                print(codename, "| zaten var, atlandi (id:", result.get("id"), ")")
                continue
            pdf_path = os.path.join(tmp, f"{code}-{counters[code]:02d}.pdf")
            with open(pdf_path, "wb") as fh:
                fh.write(data)
            result = upload_sample(token, pdf_path, codename, sender_email)
            result["_dataset_idx"] = idx
            created.append(result)
            print(
                codename,
                "| gercek etiket:", label,
                "| tahmin:", result.get("predicted_category"),
                "guven:", result.get("confidence_score"),
                "| ek:", result.get("attachment_count"),
                "fotograf:", result.get("photo_attachment_id") is not None,
            )

    # Sunum hikayesi: frontend-yogun CV'yi model Backend (%41) dedigi icin IK duzeltir
    for sample in created:
        override = MANUAL_OVERRIDES.get(sample.get("_dataset_idx"))
        if override and sample.get("manual_category") != override:
            status, _ = call(
                "PATCH", f"/applications/{sample['id']}/",
                {"manual_category": override}, token,
            )
            print("manuel duzeltme:", sample["_dataset_idx"], "->", override, status)
    if len(created) > 5 and created[5].get("status") != "accepted":
        call("PATCH", f"/applications/{created[5]['id']}/", {"status": "accepted"}, token)

    status, summary = call("GET", "/applications/summary/", token=token)
    print("OZET:", summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
