"""Smoke test read-only cho CourseHub qua Nginx local hoặc public demo API (Buổi 7)."""
import argparse
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def _join(base_url: str, api_prefix: str, path: str) -> str:
    prefix = api_prefix.strip("/")
    prefix_part = f"/{prefix}" if prefix else ""
    return f"{base_url.rstrip('/')}{prefix_part}{path}"


def get_json(base_url: str, api_prefix: str, path: str):
    url = _join(base_url, api_prefix, path)
    with urlopen(url, timeout=15) as response:
        if response.status != 200:
            raise RuntimeError(f"GET {path}: HTTP {response.status}")
        return json.load(response)


def check_read_only_guard(base_url: str, api_prefix: str):
    url = _join(base_url, api_prefix, "/enrollments")
    payload = json.dumps(
        {"student_id": "22000004", "class_section_id": "WEB-01"}
    ).encode("utf-8")
    req = Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(req, timeout=15) as response:
            raise AssertionError(
                f"Kỳ vọng POST /enrollments bị chặn 403 nhưng nhận HTTP {response.status}"
            )
    except HTTPError as exc:
        if exc.code != 403:
            raise AssertionError(
                f"Kỳ vọng POST /enrollments trả HTTP 403 nhưng nhận HTTP {exc.code}"
            ) from exc
        body = json.loads(exc.read().decode("utf-8"))
        print(f"PASS POST /enrollments blocked with HTTP 403 ({body})")


def run(base_url: str, api_prefix: str, check_read_only: bool):
    health = get_json(base_url, api_prefix, "/health")
    if not isinstance(health, dict):
        raise AssertionError("/health phải trả JSON object")
    print(f"PASS GET {api_prefix}/health (HTTP 200 + JSON object)")

    sections = get_json(base_url, api_prefix, "/sections?available_only=true")
    if not isinstance(sections, list):
        raise AssertionError("/sections phải trả JSON array")
    if not all(
        isinstance(row, dict) and int(row["remaining"]) > 0
        for row in sections
    ):
        raise AssertionError("Có lớp hết chỗ trong kết quả available_only=true")
    print(
        f"PASS GET {api_prefix}/sections?available_only=true ({len(sections)} lớp)"
    )

    if check_read_only:
        check_read_only_guard(base_url, api_prefix)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CourseHub read-only smoke test")
    parser.add_argument(
        "--base-url",
        default=os.getenv("COURSEHUB_BASE_URL", "http://127.0.0.1:8080"),
    )
    parser.add_argument(
        "--api-prefix",
        default=os.getenv("COURSEHUB_API_PREFIX", "/api"),
        help="Prefix API ('/api' cho Nginx local, '' khi gọi thẳng FastAPI/Render)",
    )
    parser.add_argument(
        "--check-read-only",
        action="store_true",
        help="Kiểm chứng thêm POST /enrollments bị chặn HTTP 403 ở chế độ DEMO_READ_ONLY=1",
    )
    args = parser.parse_args()
    try:
        run(args.base_url, args.api_prefix, args.check_read_only)
    except (
        HTTPError,
        URLError,
        ValueError,
        KeyError,
        AssertionError,
        RuntimeError,
        TimeoutError,
    ) as exc:
        print(f"FAIL smoke test: {exc}", file=sys.stderr)
        sys.exit(1)
