"""Demo hesabını gerçek CV'lerle (opensporks/resumes, CC0) doldurur.

Veri seti: 2.484 gerçek PDF özgeçmiş (24 kategori). Yazılım ağırlıklı
seçim: INFORMATION-TECHNOLOGY, DESIGNER, ENGINEERING + 2 uzak kategori
(sınıflandırılmamış gösterimi için). PDF'ler multipart ile test-email
ucundan yüklenir; metin çıkarma + sınıflandırma üretim hattından geçer.

Kullanım:
    DEMO_API_BASE=http://localhost:18000/api python3 ml/seed_real_demo.py
    DEMO_API_BASE=https://basvuru.yilmazcs.xyz/api python3 ml/seed_real_demo.py

Demo hesabı yoksa oluşturulur (demo@basvuru.test / GucluParola123!).
Mevcut başvurular silinip yerine gerçek örnekler yazılır.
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

SELECTION = [
    ("INFORMATION-TECHNOLOGY", 4, "IT"),
    ("DESIGNER", 3, "TASARIM"),
    ("ENGINEERING", 2, "MUH"),
    ("HR", 1, "IK"),
    ("SALES", 1, "SATIS"),
]


def call(method, path, body=None, token=None):
    req = urllib.request.Request(
        BASE + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "Content-Type": "application/json",
            **({"Authorization": f"Bearer {token}"} if token else {}),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            raw = res.read()
            return res.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read()
        return e.code, (json.loads(raw) if raw else {})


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
    print("demo kaydi:", status)
    return data["access"]


def clear_existing(token):
    ids = []
    page = 1
    while True:
        status, data = call("GET", f"/applications/?page={page}&page_size=100", token=token)
        if status != 200:
            break
        ids += [item["id"] for item in data["results"]]
        if not data.get("next"):
            break
        page += 1
    for app_id in ids:
        call("DELETE", f"/applications/{app_id}/", token=token)
    print(f"silinen eski basvuru: {len(ids)}")


def upload_sample(token, pdf_path, codename, sender_email):
    cmd = [
        "curl", "-s", "-X", "POST", f"{BASE}/test-emails/",
        "-H", f"Authorization: Bearer {token}",
        "-F", f"name={codename}",
        "-F", f"email={sender_email}",
        "-F", "body=Merhaba, CV dosyam ektedir.",
        "-F", f"attachment=@{pdf_path};type=application/pdf",
    ]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return json.loads(out.stdout)


def main():
    from datasets import load_dataset

    ds = load_dataset("opensporks/resumes", split="train")
    token = login_or_register()
    clear_existing(token)

    label_names = ds.features["label"].names
    by_label = {}
    for row in ds:
        label_value = row["label"]
        label_name = label_names[label_value] if isinstance(label_value, int) else label_value
        by_label.setdefault(label_name, []).append(row)

    created = []
    counters = {}
    with tempfile.TemporaryDirectory() as tmp:
        for label, count, code in SELECTION:
            rows = by_label.get(label, [])[:count]
            for idx, row in enumerate(rows, start=1):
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
                pdf_path = os.path.join(tmp, f"{code}-{counters[code]:02d}.pdf")
                with open(pdf_path, "wb") as fh:
                    fh.write(data)
                result = upload_sample(token, pdf_path, codename, f"ornek{code.lower()}{counters[code]}@ornek.com")
                created.append(result)
                print(
                    codename,
                    "| gercek etiket:", label,
                    "| tahmin:", result.get("predicted_category"),
                    "guven:", result.get("confidence_score"),
                    "| ek:", result.get("attachment_count"),
                    "fotograf:", result.get("photo_attachment_id") is not None,
                )

    # Sunum hikayesi: IT örneğini Backend'e daralt + HR örneğini zorla sınıflandırılmamış yap
    if created:
        target = next(
            (c for c in created if c.get("predicted_category") != "Backend Developer"),
            created[0],
        )
        status, _ = call(
            "PATCH", f"/applications/{target['id']}/",
            {"manual_category": "Backend Developer"}, token,
        )
        print("manuel duzeltme (Backend):", target["id"], status)
    hr_sample = next(
        (c for c in created if c.get("sender_name", "").startswith("Gerçek CV · IK")), None
    )
    if hr_sample:
        status, _ = call(
            "PATCH", f"/applications/{hr_sample['id']}/",
            {"manual_category": "unclassified"}, token,
        )
        print("manuel duzeltme (siniflandirilmemis):", hr_sample["id"], status)
    if len(created) > 2:
        call("PATCH", f"/applications/{created[2]['id']}/", {"status": "accepted"}, token)

    status, summary = call("GET", "/applications/summary/", token=token)
    print("OZET:", summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
