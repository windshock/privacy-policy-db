"""공개 APK에서 호스트 이름만 뽑는다(자산 찾기의 앱 경로).

디컴파일·실행은 하지 않는다. APK(zip) 안 파일의 바이트에서 도메인 모양 문자열만 정규식으로 찾고,
광고·분석 SDK와 흔한 외부 도메인은 뺀다. 문자열까지 암호화한 앱은 결과가 비고, 그대로 '결과 없음'으로 둔다.
APK는 apkeep(EFF)으로 공개 미러(APKPure)에서 받는다. 용량이 크므로 클러스터(NAS)에서만 돌린다.
"""
import io
import json
import os
import re
import stat
import subprocess
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from .assets import SKIP_DOMAINS, registered_domain

APKEEP_URL = "https://github.com/EFForg/apkeep/releases/latest/download/apkeep-x86_64-unknown-linux-gnu"

TLDS = r"(?:co\.kr|or\.kr|go\.kr|ne\.kr|re\.kr|ac\.kr|kr|com|net|org|io|co|me|app|dev|biz|info|ai|cloud|so|asia)"
HOST_RE = re.compile(rb"(?<![A-Za-z0-9_.-])((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+" + TLDS.encode() + rb")(?![A-Za-z0-9-])")

# 앱에 흔히 들어 있는 SDK·플랫폼 도메인(자산 후보가 아님)
SDK_DOMAINS = re.compile(
    r"(^|\.)(google|googleapis|gstatic|googlesyndication|doubleclick|google-analytics|googletagmanager|firebaseio|firebase|"
    r"crashlytics|app-measurement|android|gradle|jetbrains|kotlinlang|apache|github|githubusercontent|jquery|jsdelivr|"
    r"cloudflare|unpkg|bootstrapcdn|facebook|fbcdn|instagram|twitter|kakao|kakaocdn|daumcdn|naver|pstatic|navercorp|"
    r"appsflyer|adjust|branch|onelink|airbridge|braze|amplitude|mixpanel|sentry|bugsnag|newrelic|datadoghq|segment|"
    r"apple|microsoft|amazonaws|akamaihd|akamaized|w3|schema|xmlpull|xml|json|example|mozilla|chromium|"
    r"bitly|youtube|ytimg|tiktok|line|linecorp|unity3d|applovin|mopub|inmobi|vungle|ironsrc|criteo|adfit|"
    r"onesignal|pushwoosh|paypal|stripe|iamport|tosspayments|inicis|kcp|nicepay|danal|kgmobilians|"
    r"exoplayer|bumptech|squareup|okhttp|realm|jakewharton|reactivex|airbnb|lottiefiles|"
    r"gnu|opensource|creativecommons|wikipedia|openssl|bouncycastle|sun|oracle|java|eclipse|"
    # 광고 네트워크·분석·개발 도구(에어 앱 등에서 대량으로 나옴)
    r"applvn|pubmatic|pubnative|chartboost|supersonicads|supersonic|sonicsads|ssacdn|fyber|fivecdm|vrvm|verve|vervegroupinc|"
    r"moloco|adsmoloco|dsp-api|inmobicdn|unity3dusercontent|tiktokpangle-cdn-us|pangleglobal|byted|byteoversea|i18n-pglstatp|"
    r"ogury|maxesads|adiscope|tnkfactory|tnkad|bigoad|adsbigo|mxpnl|posthog|datadog|ntp|aliyuncs|iabtechlab|iabtechnologylab|"
    r"sourceforge|maven|jboss|hamcrest|slf4j|joda|unicode|ietf|iana|rfc-editor|python|npmjs|boost|sqlite|golang|googlesource|"
    r"googleusercontent|gserviceaccount|recaptcha|googlapis|googleapi|adobe|att|ibm|vuejs|website-files|swmansion|angusj|"
    r"unoosa|w3ctech|revopush|blueduckredapple|thecatmachine|tk0x1|baseflow|expo|evilmartians|crbug|dlib|arm|gmail|bar|"
    r"123|click|hoolapp|doobalhero|tenqube|tnpick|thetem|oberthur|kakaopay)\.[a-z.]+$")

# 파일 이름이 'a.b'처럼 도메인 모양인 흔한 거짓 양성(클래스·패키지 이름 조각)
FALSE_HOSTS = re.compile(r"^(?:[a-z]{1,2}\.)+[a-z]{2,3}$|\.(?:png|jpg|xml|json|so|js|html|kt|java|io)\.")


def ensure_apkeep(tools_dir: Path) -> Path:
    tools_dir.mkdir(parents=True, exist_ok=True)
    exe = tools_dir / "apkeep"
    if not exe.exists():
        with urllib.request.urlopen(APKEEP_URL, timeout=120) as r:
            exe.write_bytes(r.read())
        exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    return exe


def download(app_id: str, apk_dir: Path, tools_dir: Path):
    """APKPure에서 최신판을 받는다. 이미 받았으면 다시 받지 않는다."""
    out = apk_dir / app_id
    have = [p for p in out.glob("*") if p.suffix in (".apk", ".xapk", ".apks")] if out.exists() else []
    if have:
        return have, None
    out.mkdir(parents=True, exist_ok=True)
    exe = ensure_apkeep(tools_dir)
    # APKPure는 변조 배포 이력이 있다. 연구 목적으로 문자열만 읽고 설치·실행하지 않으므로 위험을 인지하고 받는다.
    # 변조 여부는 서명 인증서 해시(signer_sha256)를 같은 개발사의 다른 앱·다른 출처와 대조해 판단한다.
    proc = subprocess.run([str(exe), "-a", app_id, "-d", "apk-pure", "-o", "acknowledge_dangers=true", str(out)],
                          capture_output=True, text=True, timeout=900)
    have = [p for p in out.glob("*") if p.suffix in (".apk", ".xapk", ".apks")]
    return have, None if have else (proc.stderr or proc.stdout or "no file")[-300:]


def _walk(zf: zipfile.ZipFile, prefix=""):
    """zip 안 파일(XAPK 안의 분할 APK 포함)의 (경로, 바이트)."""
    for info in zf.infolist():
        if info.is_dir() or info.file_size > 200 * 1024 * 1024:
            continue
        data = zf.read(info)
        name = prefix + info.filename
        if name.endswith((".apk", ".zip")) and data[:2] == b"PK":
            try:
                yield from _walk(zipfile.ZipFile(io.BytesIO(data)), name + "!/")
                continue
            except zipfile.BadZipFile:
                pass
        if re.search(r"\.(png|jpg|jpeg|webp|gif|ogg|mp3|mp4|ttf|otf|wav)$", name, re.I):
            continue
        if re.search(r"public.?suffix", name, re.I):  # 공개 접미사 목록(수천 개 도메인, 자산 아님)
            continue
        yield name, data


PACKAGE_HEAD = {"com", "kr", "org", "net", "io", "androidx", "android", "java", "javax", "kotlin", "kotlinx", "dalvik", "lib"}
CODE_TLDS = {"app", "io", "so", "me", "ai", "dev", "info", "co", "biz", "cloud", "asia"}


def plausible_host(h: str) -> bool:
    """클래스·패키지·라이브러리 이름 조각(appcompat.app, libc.so, com.skt.nn.com)을 거른다."""
    labels = h.split(".")
    if labels[0] in PACKAGE_HEAD or labels[0].isdigit():
        return False
    return not (labels[-1] in CODE_TLDS and len(labels) < 3)


def hosts_in(data: bytes):
    found = set(m.group(1).decode().lower() for m in HOST_RE.finditer(data.lower()))
    # resources.arsc 등의 UTF-16 문자열: 0바이트를 빼고 한 번 더 찾는다
    if data.count(b"\x00") > len(data) // 8:
        found |= set(m.group(1).decode().lower() for m in HOST_RE.finditer(data.replace(b"\x00", b"").lower()))
    return found


def signer_sha256(path: Path):
    """v1 서명(META-INF/*.RSA|DSA|EC) 블록의 SHA-256. 블록 전체 해시라 같은 키면 버전마다 다를 수 있어 참고용이다.
    v2 전용 앱은 None."""
    import hashlib
    out = set()
    with zipfile.ZipFile(path) as zf:
        for name, data in _walk(zf):
            if re.search(r"META-INF/[^/]+\.(RSA|DSA|EC)$", name):
                out.add(hashlib.sha256(data).hexdigest())
    return sorted(out) or None


def apk_hosts(path: Path):
    """APK 하나에서 호스트 → 발견된 파일 목록. SDK·흔한 외부 도메인은 뺀다."""
    out = {}
    with zipfile.ZipFile(path) as zf:
        for name, data in _walk(zf):
            for h in hosts_in(data):
                if (SDK_DOMAINS.search(h) or SKIP_DOMAINS.search(h) or FALSE_HOSTS.search(h) or len(h) > 80
                        or not plausible_host(h)):
                    continue
                out.setdefault(h, set()).add(name.rsplit("/", 1)[-1][:60])
    return {h: sorted(v)[:5] for h, v in sorted(out.items())}


def run(app_ids, out_dir: Path, apk_dir: Path, tools_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    res_path = out_dir / "apk_hosts.json"
    res = json.loads(res_path.read_text(encoding="utf-8")) if res_path.exists() else {"apps": {}}
    for app_id in app_ids:
        files, err = download(app_id, apk_dir, tools_dir)
        rec = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "files": [p.name for p in files],
               "error": err, "hosts": {}}
        for p in files:
            try:
                rec.setdefault("signer_sha256", {})[p.name] = signer_sha256(p)
                for h, where in apk_hosts(p).items():
                    rec["hosts"].setdefault(h, where)
            except zipfile.BadZipFile as exc:
                rec["error"] = f"bad zip: {exc}"
        rec["registered_domains"] = sorted({registered_domain(h) for h in rec["hosts"]})
        rec["result"] = "결과 없음(문자열 암호화 등)" if files and not rec["hosts"] else ("받기 실패" if not files else "ok")
        res["apps"][app_id] = rec
        res_path.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res
