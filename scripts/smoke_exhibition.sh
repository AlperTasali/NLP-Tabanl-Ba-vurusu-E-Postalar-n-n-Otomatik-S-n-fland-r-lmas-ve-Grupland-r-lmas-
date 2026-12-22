#!/usr/bin/env bash
# Sergi öncesi smoke testi: frontend rotaları + APK indirmesi + API + taksonomi.
# Harici bağımlılık: curl, python3 (yalnızca JSON kontrolü için).
#
# Kullanım:
#   scripts/smoke_exhibition.sh
#       # canlı ortam: https://basvuru.yilmazcs.xyz
#   scripts/smoke_exhibition.sh http://127.0.0.1:5173 http://127.0.0.1:18000/api
#       # yerel: frontend dev/preview + backend
set -u

BASE="${1:-https://basvuru.yilmazcs.xyz}"
API="${2:-$BASE/api}"

PASS=0
FAIL=0
pass() { PASS=$((PASS + 1)); printf 'PASS  %s\n' "$1"; }
fail() { FAIL=$((FAIL + 1)); printf 'FAIL  %s\n' "$1"; }

echo "Ortam: BASE=$BASE  API=$API"
echo "----"

# 1) Frontend rotaları (SPA): 200
for route in / /discover /exhibition /stand; do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$BASE$route")
  if [ "$code" = "200" ]; then
    pass "frontend $route (HTTP 200)"
  else
    fail "frontend $route (HTTP $code)"
  fi
done

# 2) APK indirmesi: 200, text/html DEĞİL ve > 1.000.000 bayt
# Ayırıcı '|' : content_type boş olabildiği için boşlukla bölmek alanları kaydırır
IFS='|' read -r apk_code apk_type apk_size < <(
  curl -s -o /dev/null -w '%{http_code}|%{content_type}|%{size_download}' \
    --max-time 40 "$BASE/downloads/basvuru.apk"
)
case "$apk_type" in
  text/html*) apk_type_ok=0 ;;
  *) apk_type_ok=1 ;;
esac
if [ "$apk_code" = "200" ] && [ "$apk_type_ok" = "1" ] && [ "${apk_size:-0}" -gt 1000000 ]; then
  pass "APK indirmesi (HTTP 200, tip=$apk_type, ${apk_size} bayt)"
else
  fail "APK indirmesi (HTTP $apk_code, tip=$apk_type, ${apk_size:-0} bayt)"
fi

# 3) Girişsiz /discover analizi: 200 + dolu alanlar
discover_body=$(curl -s --max-time 25 -X POST "$API/applications/discover/" \
  -H 'Content-Type: application/json' \
  -d '{"text":"React ve CSS ile arayüz geliştirdim, veri analizi de yaptım."}')
if printf '%s' "$discover_body" | python3 -c '
import json, sys
d = json.load(sys.stdin)
assert d.get("predicted_category")
assert (d.get("archetype") or {}).get("title")
assert len(d.get("recommended_skills") or []) == 3
' 2>/dev/null; then
  pass "discover analizi (predicted_category + archetype.title + 3 öneri)"
else
  fail "discover analizi (beklenen alanlar eksik: $(printf '%s' "$discover_body" | head -c 120))"
fi

# 4-5) JWT girişi sonrası taksonomi: öğrenci 6, İK 8 kategori
check_taxonomy() {
  local email="$1" password="$2" expected_profile="$3" expected_count="$4" label="$5"
  local token
  token=$(curl -s --max-time 20 -X POST "$API/auth/login/" \
    -H 'Content-Type: application/json' \
    -d "{\"email\":\"$email\",\"password\":\"$password\"}" |
    python3 -c 'import json,sys; print(json.load(sys.stdin).get("access",""))' 2>/dev/null)
  if [ -z "$token" ]; then
    fail "$label (giriş başarısız)"
    return
  fi
  local result
  result=$(curl -s --max-time 20 -H "Authorization: Bearer $token" \
    "$API/applications/taxonomy/" |
    python3 -c '
import json, sys
d = json.load(sys.stdin)
print(d.get("profile", "?"), len(d.get("categories") or []))
' 2>/dev/null)
  if [ "$result" = "$expected_profile $expected_count" ]; then
    pass "$label (profil $expected_profile, $expected_count kategori)"
  else
    fail "$label (beklenen '$expected_profile $expected_count', gelen '$result')"
  fi
}

check_taxonomy "ogrenci@demo.test" "OgrenciDemo123!" "student" "6" "öğrenci taksonomisi"
check_taxonomy "demo@basvuru.test" "GucluParola123!" "hr" "8" "İK taksonomisi"

# 6) Geçersiz stant token'ı: 404 (uç canlı ve reddediyor; DB'ye yazmaz)
stand_code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 \
  "$API/applications/stand/gecersiz-token/")
if [ "$stand_code" = "404" ]; then
  pass "stant ucu geçersiz token'ı reddediyor (HTTP 404)"
else
  fail "stant ucu geçersiz token (HTTP $stand_code)"
fi

echo "----"
echo "SONUÇ: $PASS PASS / $FAIL FAIL"
[ "$FAIL" -eq 0 ] || exit 1
