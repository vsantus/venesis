"""OAuth 2.0 para o Drive, com token fora do repositório e escopo drive.file.

As credenciais e o token nunca são gravados no clone do Venesis por padrão.
Use as variáveis de ambiente VENESIS_GDRIVE_CREDENTIALS, VENESIS_GDRIVE_TOKEN
e VENESIS_GDRIVE_FOLDER_ID para apontar para locais externos ao repositório.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path
from typing import Any

from core import ConfigError, mask_id, validate_folder_id

SCOPES = ("https://www.googleapis.com/auth/drive.file",)

ENV_CREDENTIALS = "VENESIS_GDRIVE_CREDENTIALS"
ENV_TOKEN = "VENESIS_GDRIVE_TOKEN"
ENV_FOLDER_ID = "VENESIS_GDRIVE_FOLDER_ID"


class AuthError(RuntimeError):
    """Falha de configuração ou autorização OAuth."""


class ProviderError(RuntimeError):
    """Falha comunicando com a API do Google Drive."""


def _default_base_dir() -> Path:
    """Diretório de configuração fora do repositório, por plataforma."""
    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        return base / "venesis" / "google-drive"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    return (Path(xdg) if xdg else Path.home() / ".config") / "venesis" / "google-drive"


def _env_path(name: str, file_name: str) -> Path:
    raw = os.environ.get(name)
    return Path(raw).expanduser() if raw else _default_base_dir() / file_name


def credentials_path() -> Path:
    return _env_path(ENV_CREDENTIALS, "credentials.json")


def token_path() -> Path:
    return _env_path(ENV_TOKEN, "token.json")


def configured_folder_id() -> str:
    """ID da pasta autorizada, lido apenas do ambiente."""
    raw = os.environ.get(ENV_FOLDER_ID, "")
    try:
        return validate_folder_id(raw)
    except ConfigError as exc:
        raise ConfigError(
            f"Defina {ENV_FOLDER_ID} com o ID da pasta autorizada ({exc}). "
            "Nenhum ID é embutido no código."
        ) from exc


def _import_google() -> tuple[Any, Any, Any, Any]:
    """Importa as dependências somente quando há uso real do Drive."""
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise AuthError(
            "Dependências do Google ausentes. Instale as bibliotecas de "
            "integrations/google-drive/requirements.txt antes de continuar."
        ) from exc
    return Request, Credentials, InstalledAppFlow, build


def save_token(credentials: Any, path: Path | None = None) -> Path:
    """Persiste o token com permissão restrita (best effort no Windows)."""
    target = path or token_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(credentials.to_json(), encoding="utf-8")
    try:
        target.chmod(stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass  # Windows não expõe permissões POSIX para todos os sistemas de arquivos.
    return target


def load_credentials(*, interactive: bool = False) -> Any | None:
    """Carrega o token; renova quando possível; opcionalmente autoriza no navegador."""
    Request, Credentials, _, _ = _import_google()
    path = token_path()
    credentials = None

    if path.is_file():
        try:
            credentials = Credentials.from_authorized_user_file(str(path), list(SCOPES))
        except Exception as exc:
            raise AuthError(
                f"Token local inválido ({path.name}). Remova o arquivo e autorize novamente."
            ) from exc

    if credentials is not None and credentials.valid:
        return credentials

    if credentials is not None and credentials.expired and credentials.refresh_token:
        try:
            credentials.refresh(Request())
            save_token(credentials, path)
            return credentials
        except Exception as exc:
            raise AuthError(
                "Não foi possível renovar o token automaticamente. "
                "Autorize novamente no navegador."
            ) from exc

    if interactive:
        return authorize_interactive()
    return None


def authorize_interactive() -> Any:
    """Primeira autorização: abre o navegador com InstalledAppFlow."""
    _, _, InstalledAppFlow, _ = _import_google()
    path = credentials_path()
    if not path.is_file():
        raise AuthError(
            f"Arquivo de credenciais OAuth não encontrado em {path.name}. "
            f"Defina {ENV_CREDENTIALS} com o caminho absoluto do JSON baixado "
            "do Google Cloud (fora do repositório)."
        )
    try:
        flow = InstalledAppFlow.from_client_secrets_file(str(path), list(SCOPES))
        credentials = flow.run_local_server(
            port=0, access_type="offline", prompt="consent"
        )
    except Exception as exc:
        raise AuthError(f"Autorização no navegador falhou: {type(exc).__name__}") from exc
    save_token(credentials)
    return credentials


def get_service(*, interactive: bool = True) -> Any:
    """Constrói o cliente autorizado da API Drive v3."""
    credentials = load_credentials(interactive=interactive)
    if credentials is None:
        raise AuthError(
            "Sem autorização ativa. Execute drive_check_connection para abrir "
            "a autorização inicial no navegador."
        )
    _, _, _, build = _import_google()
    try:
        return build("drive", "v3", credentials=credentials, cache_discovery=False)
    except Exception as exc:
        raise AuthError(f"Falha ao criar o cliente da API: {type(exc).__name__}") from exc


def describe_target() -> str:
    """Descrição segura da pasta configurada, para mensagens."""
    try:
        return mask_id(configured_folder_id())
    except ConfigError:
        return "não configurada"
