#!/usr/bin/env bash
# Sergi öncesi smoke testi (13 kontrol): frontend rotaları, APK, discover,
# 3 profil taksonomisi, atölye analitik, demo kalkanı ve geçersiz stant token'ı.
# Harici bağımlılık: curl, python3 (yalnızca JSON kontrolü için).
#
# Kullanım:
#   scripts/smoke_exhibition.sh
#       # canlı ortam: https://tasnif.yilmazcs.xyz
#   scripts/smoke_exhibition.sh http://127.0.0.1:5173 http://127.0.0.1:18000/api
set -u

BASE="${1:-https://tasnif.yilmazcs.xyz}"
API="${2:-$BASE/api}"

PASS=0
FAIL=0
pass() { PASS=$((PASS + 1)); printf 'PASS  %s\n' "$1"; }
fail() { FAIL=$((FAIL + 1)); printf 'FAIL  %s\n' "$1"; }

echo "Ortam: BASE=$BASE  API=$API"
echo "----"

# 1-4) Frontend rotaları (SPA): 200
for route in / /discover /exhibition /stand; do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$BASE$route")
  if [ "$code" = "200" ]; then
    pass "frontend $route (HTTP 200)"
  else
    fail "frontend $route (HTTP $code)"
  fi
done

# 5) APK indirmesi: 200, text/html DEĞİL ve > 1.000.000 bayt
# Ayırıcı '|' : content_type boş olabildiği için boşlukla bölmek alanları kaydırır
IFS='|' read -r apk_code apk_type apk_size < <(
  curl -s -o /dev/null -w '%{http_code}|%{content_type}|%{size_download}' \
    --max-time 40 "$BASE/downloads/tasnif.apk"
)
case "$apk_type" in
  text/html*) apk_type_ok=0 ;;
  *) apk_type_ok=1 ;;
esac
if [ "$apk_code" = "200" ] && [ "$apk_type_ok" = "1" ] && [ "${apk_size:-0}" -gt 1000000 ]; then
  pass "APK /downloads/tasnif.apk (HTTP 200, tip=$apk_type, ${apk_size} bayt)"
else
  fail "APK /downloads/tasnif.apk (HTTP $apk_code, tip=$apk_type, ${apk_size:-0} bayt)"
fi

# 6-7) Girişsiz /discover analizi: dolu alanlar + mini proje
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
  pass "discover alanları (kategori + arketip + 3 öneri)"
else
  fail "discover alanları eksik: $(printf '%s' "$discover_body" | head -c 120)"
fi
if printf '%s' "$discover_body" | python3 -c '
import json, sys
d = json.load(sys.stdin)
assert (d.get("archetype") or {}).get("mini_project")
' 2>/dev/null; then
  pass "discover archetype.mini_project dolu"
else
  fail "discover archetype.mini_project eksik"
fi

# 8-9) JWT girişi sonrası taksonomi: öğrenci 6, İK 8 kategori
login_token() {
  curl -s --max-time 20 -X POST "$API/auth/login/" \
    -H 'Content-Type: application/json' \
    -d "{\"email\":\"$1\",\"password\":\"$2\"}" |
    python3 -c 'import json,sys; print(json.load(sys.stdin).get("access",""))' 2>/dev/null
}

check_taxonomy() {
  local email="$1" password="$2" expected_profile="$3" expected_count="$4" label="$5"
  local token result
  token=$(login_token "$email" "$password")
  if [ -z "$token" ]; then
    fail "$label (giriş başarısız)"
    return
  fi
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

# 10-11) Atölye (custom) taksonomisi + analitik
ATOLYE_TOKEN=$(login_token "atolye@demo.test" "AtolyeDemo123!")
if [ -z "$ATOLYE_TOKEN" ]; then
  fail "atölye taksonomisi (giriş başarısız)"
  fail "atölye analitik (giriş başarısız)"
else
  atolye_tax=$(curl -s --max-time 20 -H "Authorization: Bearer $ATOLYE_TOKEN" \
    "$API/applications/taxonomy/" |
    python3 -c '
import json, sys
d = json.load(sys.stdin)
print(d.get("profile", "?"), len(d.get("categories") or []))
' 2>/dev/null)
  if echo "$atolye_tax" | grep -Eq '^custom [2-8]$'; then
    pass "atölye taksonomisi (profil custom, $atolye_tax kategori)"
  else
    fail "atölye taksonomisi (beklenen 'custom 2-8', gelen '$atolye_tax')"
  fi

  atolye_an=$(curl -s --max-time 20 -H "Authorization: Bearer $ATOLYE_TOKEN" \
    "$API/applications/analytics/" |
    python3 -c '
import json, sys
d = json.load(sys.stdin)
assert "agreement_rate" in d.get("agreement", {})
assert "learned_examples_count" in d.get("learning", {})
print("ok")
' 2>/dev/null)
  if [ "$atolye_an" = "ok" ]; then
    pass "atölye analitik (agreement + learning dolu)"
  else
    fail "atölye analitik yanıtı eksik"
  fi
fi

# 12) Demo kalkanı: demo hesabıyla profil değişimi kesin 403 (DB değişmez)
HR_TOKEN=$(login_token "demo@basvuru.test" "GucluParola123!")
shield=$(curl -s --max-time 20 -o /dev/null -w '%{http_code}' \
  -X PATCH "$API/companies/$(curl -s --max-time 20 -H "Authorization: Bearer $HR_TOKEN" \
    "$API/auth/me/" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("company",""))')/" \
  -H "Authorization: Bearer $HR_TOKEN" -H 'Content-Type: application/json' \
  -d '{"workspace_profile":"hr"}')
if [ "$shield" = "403" ]; then
  pass "demo kalkanı: profil değişimi 403"
else
  fail "demo kalkanı: beklenen 403, gelen $shield"
fi

# 13) Geçersiz stant token'ı: 404 (uç canlı ve reddediyor; DB'ye yazmaz)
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
