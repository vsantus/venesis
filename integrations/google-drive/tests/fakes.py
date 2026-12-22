"""Fakes determinísticos da API do Drive. Nenhuma chamada de rede é feita."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any


class FakeHttpError(Exception):
    """Substituto de googleapiclient.errors.HttpError para testes."""

    def __init__(self, status: int, reason: str = "fake") -> None:
        super().__init__(f"HTTP {status}: {reason}")
        self.resp = SimpleNamespace(status=status)


class FakeRequest:
    def __init__(self, result: dict[str, Any], error: BaseException | None = None) -> None:
        self._result = result
        self._error = error

    def execute(self) -> dict[str, Any]:
        if self._error is not None:
            raise self._error
        return dict(self._result)


class FakeDrive:
    """Serviço mínimo com files().get/list/create e sem delete/permissions."""

    def __init__(self, records: list[dict[str, Any]] | None = None) -> None:
        self.records = {item["id"]: dict(item) for item in (records or [])}
        self.calls: list[tuple[Any, ...]] = []
        self._next_id = 1
        self.get_error_status: int | None = None

    def files(self) -> "FakeDrive":
        return self

    def get(self, fileId: str, **kwargs: Any) -> FakeRequest:
        self.calls.append(("get", fileId))
        if self.get_error_status is not None:
            return FakeRequest({}, FakeHttpError(self.get_error_status))
        record = self.records.get(fileId)
        if record is None:
            return FakeRequest({}, FakeHttpError(404))
        return FakeRequest(record)

    def list(self, q: str, **kwargs: Any) -> FakeRequest:
        self.calls.append(("list", q))
        parts = q.split("'")
        parent = parts[1] if len(parts) > 1 else ""
        items = [
            dict(record)
            for record in self.records.values()
            if parent in (record.get("parents") or []) and not record.get("trashed")
        ]
        return FakeRequest({"files": items})

    def create(self, body: dict[str, Any], media_body: Any = None, **kwargs: Any) -> FakeRequest:
        name = body.get("name", "")
        self.calls.append(("create", name, media_body is not None))
        file_id = f"remote-{self._next_id:04d}"
        self._next_id += 1
        record = {
            "id": file_id,
            "name": name,
            "mimeType": body.get("mimeType", "application/octet-stream"),
            "parents": body.get("parents") or [],
            "trashed": False,
            "webViewLink": f"https://drive.example/{file_id}",
        }
        self.records[file_id] = record
        return FakeRequest(record)
