"""Servidor MCP local do VENESIS para Google Drive.

Ferramentas:
  drive_check_connection, drive_list_files, drive_create_folder,
  drive_upload_file, drive_sync_campaign.

Nenhuma ferramenta exclui arquivos remotos, altera compartilhamento ou
sobrescreve um arquivo existente. O Drive é destino complementar: os criativos
continuam salvos localmente e o status de aprovação permanece no manifest.
"""

from __future__ import annotations

from typing import Any

import auth
import core

_FOLDER_MIME = "application/vnd.google-apps.folder"
_LIST_FIELDS = (
    "nextPageToken,files(id,name,mimeType,size,modifiedTime,webViewLink,md5Checksum,parents)"
)
_GET_FIELDS = "id,name,mimeType,parents,trashed,isAppAuthorized"
_QUOTA_REASONS = {"rateLimitExceeded", "userRateLimitExceeded", "storageQuotaExceeded"}


def _status(exc: BaseException) -> int | None:
    response = getattr(exc, "resp", None)
    status = getattr(response, "status", None)
    if status is None:
        status = getattr(exc, "status", None)
    try:
        return int(status) if status is not None else None
    except (TypeError, ValueError):
        return None


def _reason(exc: BaseException) -> str | None:
    """Extrai o motivo de HttpError sem logar o corpo completo."""
    details = getattr(exc, "error_details", None)
    if isinstance(details, list):
        for item in details:
            if isinstance(item, dict) and item.get("reason"):
                return str(item["reason"])
    return None


def _quota_error(operation: str) -> auth.ProviderError:
    return auth.ProviderError(
        f"{operation}: cota ou limite de requisições do Google Drive excedido. "
        "Aguarde e tente novamente; nenhum arquivo foi removido."
    )


def _translate_error(exc: BaseException, operation: str) -> auth.ProviderError:
    """Converte falhas da API em mensagens acionáveis, sem vazar dados sensíveis."""
    status = _status(exc)
    reason = _reason(exc)
    if status == 403 and reason in _QUOTA_REASONS:
        return _quota_error(operation)
    if status in (401, 403):
        return auth.ProviderError(
            f"{operation}: acesso negado ou autorização insuficiente. "
            "Confirme o escopo drive.file e se a pasta foi criada/aberta por "
            "este aplicativo (isAppAuthorized)."
        )
    if status == 404:
        return auth.ProviderError(
            f"{operation}: pasta não encontrada ou não acessível com drive.file. "
            "Uma pasta criada manualmente não entra no escopo do app apenas por "
            "ter o ID; use drive_create_folder sem parent_id ou selecione a pasta "
            "via Google Picker em uma versão futura."
        )
    if status == 429 or (status is not None and 500 <= status < 600):
        return _quota_error(operation)
    return auth.ProviderError(f"{operation}: falha na API do Drive ({type(exc).__name__}).")


def _execute(request: Any, operation: str) -> dict[str, Any]:
    try:
        return request.execute()
    except Exception as exc:
        raise _translate_error(exc, operation) from exc


def _files(service: Any) -> Any:
    try:
        return service.files()
    except Exception as exc:
        raise auth.ProviderError(f"Cliente do Drive inválido: {type(exc).__name__}") from exc


def _resolve_remote_folder(service: Any, folder_id: str | None = None) -> dict[str, Any]:
    """Garante que o alvo remoto esteja dentro da pasta autorizada."""
    allowed = auth.configured_folder_id()
    target = core.validate_folder_id(folder_id) if folder_id else allowed
    seen: set[str] = set()
    current = target
    target_meta: dict[str, Any] = {}

    while current:
        if current in seen:
            raise core.RemoteViolation("Ciclo detectado na hierarquia remota")
        seen.add(current)
        meta = _execute(
            _files(service).get(
                fileId=current,
                fields=_GET_FIELDS,
                supportsAllDrives=True,
            ),
            "Leitura de pasta",
        )
        if meta.get("trashed"):
            raise core.RemoteViolation("A pasta remota está na lixeira")
        if current != allowed and meta.get("mimeType") != _FOLDER_MIME:
            raise core.RemoteViolation("O alvo remoto não é uma pasta")
        if current == target:
            target_meta = meta
        if current == allowed:
            return target_meta
        parents = meta.get("parents") or []
        if not parents:
            break
        current = parents[0]

    raise core.RemoteViolation(
        f"Pasta {core.mask_id(target)} está fora da pasta autorizada "
        f"{core.mask_id(allowed)}"
    )


def _list_children(service: Any, parent_id: str) -> list[dict[str, Any]]:
    query = core.children_query(parent_id)
    token: str | None = None
    files: list[dict[str, Any]] = []
    while True:
        response = _execute(
            _files(service).list(
                q=query,
                pageSize=1000,
                pageToken=token,
                fields=_LIST_FIELDS,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            ),
            "Listagem de arquivos",
        )
        files.extend(response.get("files") or [])
        token = response.get("nextPageToken")
        if not token:
            return files


def _find_child(files: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    for item in files:
        if item.get("name") == name:
            return item
    return None


def _ensure_folder(
    service: Any,
    name: str,
    parent_id: str,
    cache: dict[tuple[str, str], str],
) -> str:
    key = (parent_id, name)
    if key in cache:
        return cache[key]
    existing = _find_child(_list_children(service, parent_id), name)
    if existing is not None:
        if existing.get("mimeType") != _FOLDER_MIME:
            raise core.ConflictError(f"Já existe um arquivo com o nome da pasta '{name}'")
        folder_id = str(existing["id"])
    else:
        created = _execute(
            _files(service).create(
                body={
                    "name": name,
                    "mimeType": _FOLDER_MIME,
                    "parents": [parent_id],
                },
                fields="id,name,mimeType,webViewLink",
                supportsAllDrives=True,
            ),
            "Criação de pasta",
        )
        folder_id = str(created["id"])
    cache[key] = folder_id
    return folder_id


def _upload_media(path: Any, service: Any, parent_id: str, name: str) -> dict[str, Any]:
    """Importação tardia para manter os testes sem dependências externas."""
    try:
        from googleapiclient.http import MediaFileUpload
    except ImportError as exc:
        raise auth.AuthError(
            "google-api-python-client não está instalado; veja requirements.txt"
        ) from exc
    media = MediaFileUpload(str(path), resumable=True)
    return _execute(
        _files(service).create(
            body={"name": name, "parents": [parent_id]},
            media_body=media,
            fields="id,name,size,mimeType,webViewLink,md5Checksum,parents",
            supportsAllDrives=True,
        ),
        "Upload de arquivo",
    )


def _upload_one(path: Any, service: Any, parent_id: str) -> dict[str, Any]:
    """Envia sem sobrescrever: duplicatas idênticas são ignoradas."""
    name = core.sanitize_segment(path.name)
    existing = _find_child(_list_children(service, parent_id), name)
    if existing is not None:
        local_md5 = core.file_md5(path)
        remote_md5 = existing.get("md5Checksum")
        if remote_md5 and remote_md5 == local_md5:
            return {
                "status": "duplicate",
                "name": name,
                "id": existing.get("id"),
                "webViewLink": existing.get("webViewLink"),
                "message": "Arquivo idêntico já existe; upload ignorado",
            }
        return {
            "status": "conflict",
            "name": name,
            "id": existing.get("id"),
            "message": "Arquivo de mesmo nome existe com conteúdo diferente; "
            "crie uma nova versão (ex.: v002). Nada foi sobrescrito.",
        }
    created = _upload_media(path, service, parent_id, name)
    return {
        "status": "uploaded",
        "name": name,
        "id": created.get("id"),
        "webViewLink": created.get("webViewLink"),
        "size": created.get("size"),
        "message": "Arquivo enviado",
    }


def _tool_error(exc: BaseException) -> dict[str, Any]:
    if isinstance(exc, core.ConfigError):
        kind = "config"
    elif isinstance(exc, auth.AuthError):
        kind = "auth"
    elif isinstance(exc, core.PathViolation):
        kind = "path"
    elif isinstance(exc, core.RemoteViolation):
        kind = "remote"
    elif isinstance(exc, core.ConflictError):
        kind = "conflict"
    elif isinstance(exc, auth.ProviderError):
        kind = "provider"
    else:
        kind = "error"
    return {"ok": False, "error": {"type": kind, "message": str(exc)}}


def drive_check_connection(interactive: bool = True) -> dict[str, Any]:
    """Verifica autenticação, escopo e acesso de leitura à pasta autorizada."""
    try:
        folder_id = auth.configured_folder_id()
        service = auth.get_service(interactive=interactive)
        meta = _resolve_remote_folder(service, folder_id)
        children = _list_children(service, folder_id)
        return {
            "ok": True,
            "folder": {
                "id": core.mask_id(folder_id),
                "name": meta.get("name"),
                "mimeType": meta.get("mimeType"),
                "isAppAuthorized": meta.get("isAppAuthorized"),
            },
            "readable_children": len(children),
            "message": "Autenticação e leitura da pasta autorizada confirmadas",
        }
    except Exception as exc:
        result = _tool_error(exc)
        result["hint"] = (
            "Com drive.file, uma pasta criada manualmente pode não ser visível. "
            "Use drive_create_folder sem parent_id para criar uma pasta própria e "
            "atualize VENESIS_GDRIVE_FOLDER_ID; a seleção via Google Picker pode "
            "ser adicionada depois. Não ampliamos o escopo automaticamente."
        )
        return result


def drive_list_files(
    folder_id: str | None = None,
    page_size: int = 100,
    page_token: str | None = None,
) -> dict[str, Any]:
    """Lista arquivos e pastas dentro da pasta autorizada."""
    try:
        if page_size < 1 or page_size > 1000:
            raise core.ConfigError("page_size deve estar entre 1 e 1000")
        service = auth.get_service(interactive=False)
        target = _resolve_remote_folder(service, folder_id)
        response = _execute(
            _files(service).list(
                q=core.children_query(str(target["id"])),
                pageSize=page_size,
                pageToken=page_token,
                fields=_LIST_FIELDS,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            ),
            "Listagem de arquivos",
        )
        files = [
            {
                "id": item.get("id"),
                "name": item.get("name"),
                "mimeType": item.get("mimeType"),
                "size": item.get("size"),
                "modifiedTime": item.get("modifiedTime"),
                "webViewLink": item.get("webViewLink"),
            }
            for item in response.get("files") or []
        ]
        return {
            "ok": True,
            "files": files,
            "nextPageToken": response.get("nextPageToken"),
            "message": f"{len(files)} item(s) listado(s)",
        }
    except Exception as exc:
        return _tool_error(exc)


def drive_create_folder(name: str, parent_id: str | None = None) -> dict[str, Any]:
    """Cria uma subpasta. Sem parent_id, cria no raiz do Drive do usuário."""
    try:
        safe_name = core.sanitize_segment(name)
        service = auth.get_service(interactive=False)
        if parent_id is None:
            created = _execute(
                _files(service).create(
                    body={"name": safe_name, "mimeType": _FOLDER_MIME},
                    fields="id,name,mimeType,webViewLink",
                    supportsAllDrives=True,
                ),
                "Criação de pasta no raiz do Drive",
            )
            note = (
                "Pasta criada fora da hierarquia autorizada. Defina "
                "VENESIS_GDRIVE_FOLDER_ID com este ID para usá-la como destino."
            )
        else:
            parent = _resolve_remote_folder(service, parent_id)
            created = _execute(
                _files(service).create(
                    body={
                        "name": safe_name,
                        "mimeType": _FOLDER_MIME,
                        "parents": [str(parent["id"])],
                    },
                    fields="id,name,mimeType,webViewLink",
                    supportsAllDrives=True,
                ),
                "Criação de subpasta",
            )
            note = "Subpasta criada dentro da pasta autorizada."
        return {
            "ok": True,
            "folder": {
                "id": created.get("id"),
                "name": created.get("name"),
                "webViewLink": created.get("webViewLink"),
            },
            "message": note,
        }
    except Exception as exc:
        return _tool_error(exc)


def drive_upload_file(local_path: str, folder_id: str | None = None) -> dict[str, Any]:
    """Envia um arquivo de creatives/ para a pasta autorizada."""
    try:
        path = core.validate_local_file(local_path)
        service = auth.get_service(interactive=False)
        target = _resolve_remote_folder(service, folder_id)
        result = _upload_one(path, service, str(target["id"]))
        result["ok"] = True
        result["localPath"] = str(path.relative_to(core.creatives_root()))
        return result
    except Exception as exc:
        return _tool_error(exc)


def drive_sync_campaign(
    campaign_path: str,
    remote_root_id: str | None = None,
    include_sources: bool = True,
) -> dict[str, Any]:
    """Espelha uma campanha local no Drive, sem excluir ou sobrescrever nada."""
    try:
        campaign, base = core.campaign_dir(campaign_path)
        parts = core.campaign_parts(campaign, base)
        files = core.iter_campaign_files(campaign, base)
        if not include_sources:
            files = [p for p in files if "sources" not in p.relative_to(campaign).parts]

        service = auth.get_service(interactive=False)
        target = _resolve_remote_folder(service, remote_root_id)
        cache: dict[tuple[str, str], str] = {}
        current = str(target["id"])
        created_folders: list[str] = []

        for part in parts:
            current = _ensure_folder(service, part, current, cache)
            created_folders.append(part)

        results: list[dict[str, Any]] = []
        for path in files:
            parent = current
            for part in path.relative_to(campaign).parent.parts:
                part_name = core.sanitize_segment(part)
                parent = _ensure_folder(service, part_name, parent, cache)
            result = _upload_one(path, service, parent)
            result["localPath"] = str(path.relative_to(base))
            results.append(result)

        return {
            "ok": True,
            "campaign": str(campaign.relative_to(base)),
            "remoteFolders": list(parts),
            "createdFolders": created_folders,
            "uploaded": [r for r in results if r["status"] == "uploaded"],
            "duplicates": [r for r in results if r["status"] == "duplicate"],
            "conflicts": [r for r in results if r["status"] == "conflict"],
            "links": [r["webViewLink"] for r in results if r.get("webViewLink")],
            "message": "Sincronização concluída; status de aprovação permanece inalterado",
        }
    except Exception as exc:
        return _tool_error(exc)


TOOLS = (
    drive_check_connection,
    drive_list_files,
    drive_create_folder,
    drive_upload_file,
    drive_sync_campaign,
)


def build_mcp() -> Any:
    """Registra as ferramentas no SDK MCP oficial (v2, com fallback v1)."""
    try:
        from mcp.server import MCPServer as Server
    except ImportError:  # linha v1 de manutenção
        from mcp.server.fastmcp import FastMCP as Server

    server = Server("venesis-google-drive")
    for tool in TOOLS:
        server.tool()(tool)
    return server


if __name__ == "__main__":
    # stdio é o transporte padrão nas duas linhas do SDK.
    build_mcp().run()
