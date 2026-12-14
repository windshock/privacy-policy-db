"""Ego Lite(로컬 macOS 브라우저)로 자동 수집이 막힌 페이지를 캡처한다(3단계 예외 처리 경로).

- 빈 프로필로 쓴다(Chrome 데이터 가져오기 안 함). 로그인·캡차는 하지 않는다.
- 캡차·사람 확인 화면이 보이면 그 사실만 기록하고 다음 URL로 넘어간다. 사람이 처리할 목록으로 보고한다.
- 페이지마다 같은 추출 JS(collect.EXTRACT_JS)로 텍스트·표를 뽑고, 실행한 스크립트 전체를 action_log로 번들에 남긴다.
"""
import json
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

from .collect import CAPTURES, EXTRACT_JS, bundle_from_snapshot

COLLECTOR = "ego-lite/ego-browser-cli"
CAPTCHA_HINT = r"captcha|보안문자|자동입력\s*방지|i'm not a robot|verify you are human|just a moment|사람인지 확인"


def build_script(targets, out_dir: Path, space_name: str) -> str:
    urls = [u for _, u in targets]
    return f"""const fs = await import("node:fs/promises");
const URLS = {json.dumps(urls, ensure_ascii=False)};
const OUT = {json.dumps(str(out_dir))};
const EXTRACT_SRC = {json.dumps(EXTRACT_JS)};
const CAPTCHA = new RegExp({json.dumps(CAPTCHA_HINT)}, "i");
const task = await createTaskSpace({json.dumps(space_name)});
const page = task.page("p1");
for (const [i, u] of URLS.entries()) {{
  const rec = {{ url: u, collected_at: new Date().toISOString() }};
  try {{
    await page.goto(u);
    try {{ await page.waitForLoadState("networkidle", {{ timeout: 8000 }}); }} catch (e) {{}}
    const r = await page.evaluate(`(() => {{
      const d = (${{EXTRACT_SRC}})();
      const nav = performance.getEntriesByType("navigation")[0];
      return {{ ...d, html: document.documentElement.outerHTML, final_url: location.href,
               http_status: nav && nav.responseStatus ? nav.responseStatus : null }};
    }})()`);
    Object.assign(rec, r);
    if (CAPTCHA.test((r.text || "").slice(0, 4000))) rec.needs_user = "captcha_or_verification";
  }} catch (e) {{
    rec.error = String(e).slice(0, 300);
  }}
  await fs.writeFile(`${{OUT}}/${{i}}.json`, JSON.stringify(rec));
  console.log(i, rec.http_status, rec.needs_user || rec.error || "ok", u);
}}
"""


def finish(space_name: str):
    script = f"const task = await useTaskSpace({json.dumps(space_name)});\nawait task.finish({{ keep: [] }});\n"
    subprocess.run(["ego-browser", "nodejs"], input=script.encode("utf-8"), capture_output=True, timeout=120)


def capture(targets, out_dir: Path = CAPTURES, timeout=1800):
    """targets: [(org_id, url)] → [meta]. needs_user가 있는 항목은 실패로 기록하고 사유를 남긴다."""
    space = f"ppdb blocked-page capture {datetime.now().strftime('%Y%m%d-%H%M%S')}"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        script = build_script(targets, tmp, space)
        proc = subprocess.run(["ego-browser", "nodejs"], input=script.encode("utf-8"), capture_output=True, timeout=timeout)
        log = proc.stdout.decode("utf-8", "replace") + proc.stderr.decode("utf-8", "replace")
        metas = []
        for i, (org_id, url) in enumerate(targets):
            path = tmp / f"{i}.json"
            data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"error": "결과 파일 없음"}
            if data.get("needs_user"):
                data["error"] = f"사람 확인 필요: {data['needs_user']}(우회하지 않음)"
            iso = data.get("collected_at")
            if iso:  # 2026-12-14T01:02:03.456Z → 2026-12-14T01:02:03+00:00
                data["collected_at"] = iso[:19] + "+00:00"
            action_log = f"# ego-browser nodejs 실행 스크립트 (task space: {space})\n{script}\n# 실행 출력\n{log}"
            metas.append(bundle_from_snapshot(out_dir, org_id, url, data, "ego_lite", COLLECTOR, action_log))
    finish(space)
    return metas, log
