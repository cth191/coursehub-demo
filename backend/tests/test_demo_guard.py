"""Unit test độc lập cho demo_read_only_guard và CORS_ORIGINS (không cần DB hay httpx)."""
import json
from types import SimpleNamespace

from fastapi.responses import JSONResponse

from backend.app.demo_guard import demo_read_only_guard
from backend.app.main import _build_cors_origins


def _run_coro(coro):
    """Chạy coroutine thuần không I/O mà không phụ thuộc socket event loop."""
    try:
        coro.send(None)
    except StopIteration as exc:
        return exc.value
    finally:
        coro.close()
    raise AssertionError("Coroutine không kết thúc đồng bộ như kỳ vọng")


async def _ok_next(_request):
    return JSONResponse(status_code=200, content={"ok": True})


def _call_guard(method: str):
    called = False

    async def call_next(request):
        nonlocal called
        called = True
        return await _ok_next(request)

    response = _run_coro(
        demo_read_only_guard(SimpleNamespace(method=method), call_next)
    )
    return response, called


def test_default_mode_allows_write_methods(monkeypatch):
    monkeypatch.delenv("DEMO_READ_ONLY", raising=False)
    for method in ("GET", "POST", "DELETE"):
        response, called = _call_guard(method)
        assert called is True
        assert response.status_code == 200


def test_read_only_mode_allows_safe_methods(monkeypatch):
    monkeypatch.setenv("DEMO_READ_ONLY", "1")
    for method in ("GET", "HEAD", "OPTIONS"):
        response, called = _call_guard(method)
        assert called is True
        assert response.status_code == 200


def test_read_only_mode_blocks_write_methods_with_403(monkeypatch):
    monkeypatch.setenv("DEMO_READ_ONLY", "1")
    for method in ("POST", "DELETE", "PUT", "PATCH"):
        response, called = _call_guard(method)
        assert called is False
        assert response.status_code == 403
        assert json.loads(response.body) == {
            "detail": "Public demo: read-only mode"
        }


def test_cors_origins_reads_env_and_rejects_wildcard(monkeypatch):
    monkeypatch.setenv(
        "CORS_ORIGINS",
        " https://coursehub-web.onrender.com/ , * , https://demo.vercel.app ",
    )
    origins = _build_cors_origins()
    assert "http://localhost:5173" in origins
    assert "http://127.0.0.1:5173" in origins
    assert "https://coursehub-web.onrender.com" in origins
    assert "https://demo.vercel.app" in origins
    assert "*" not in origins
