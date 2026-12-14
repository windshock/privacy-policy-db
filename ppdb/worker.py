"""격리된 브라우저 작업 하나를 실행하는 자식 프로세스.

Playwright의 content()·evaluate()는 자체 시간 제한이 없어, 페이지 스크립트가 무한 루프를 돌면 끝나지 않는다.
SIGALRM으로도 끊기지 않으므로(동기 API가 자체 이벤트 루프에서 기다린다) 페이지마다 이 프로세스를 따로 띄우고,
부모가 시간 제한을 넘기면 프로세스 그룹째(브라우저 포함) 종료한다.

사용(부모 쪽): run_isolated(["render", url], timeout) 또는 run_isolated(["capture", json.dumps(job)], timeout)
출력: 마지막 줄에 JSON 한 줄
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile


def run_isolated(args, timeout):
    """(성공 여부, JSON 결과 또는 오류 문자열)

    작업자마다 전용 TMPDIR을 주고 끝나면 폴더째 지운다. 프로세스 그룹을 강제 종료하면 Chromium이 /tmp의 임시
    프로필을 지우지 못해, 긴 수집에서 파드 임시 저장소가 차서 축출된 적이 있다(2026-12-14, 7분에 약 20GB).
    """
    tmp = tempfile.mkdtemp(prefix="ppdb-worker-")
    try:
        proc = subprocess.Popen([sys.executable, "-m", "ppdb.worker", *args], stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, start_new_session=True, cwd=os.getcwd(),
                                env={**os.environ, "TMPDIR": tmp})
        try:
            out, err = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.communicate()
            return False, f"HardTimeout: {timeout}s 제한 초과(작업 프로세스 종료)"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # str.splitlines()는 U+2028 등에서도 줄을 나누므로 '\n'으로만 나눈다(출력은 ASCII로 이스케이프된다).
    lines = [l for l in out.decode("utf-8", "replace").split("\n") if l.strip()]
    if proc.returncode != 0 or not lines:
        return False, f"worker exit {proc.returncode}: {err.decode('utf-8', 'replace').strip().splitlines()[-1:] or ''}"[:300]
    try:
        return True, json.loads(lines[-1])
    except json.JSONDecodeError as exc:
        return False, f"worker output not JSON: {exc}"[:300]


def _render(url):
    from .discover import RenderFetcher
    with RenderFetcher(min_interval=0, isolated=False) as rf:
        return rf.get(url)


def _capture(job):
    from pathlib import Path
    from .collect import Collector
    with Collector(out_dir=Path(job["out_dir"]), min_interval=0, screenshot=job["screenshot"], isolated=False) as c:
        return c.capture(job["org_id"], job["url"], job.get("source_id"), job.get("url_basis", "discovered"),
                         archive=job.get("archive"))


def main(argv):
    mode = argv[0]
    result = _render(argv[1]) if mode == "render" else _capture(json.loads(argv[1]))
    sys.stdout.write(json.dumps(result) + "\n")  # ASCII 이스케이프: 줄 구분 문자가 섞여도 한 줄로 유지


if __name__ == "__main__":
    main(sys.argv[1:])
