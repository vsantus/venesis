"""Validações puras e sem dependências externas para a integração Google Drive.

Este módulo não importa Google nem MCP. Ele existe para que caminhos, nomes e
limites possam ser testados localmente sem credenciais e sem dependências.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Iterable

# Tipos que Rams produz: imagem final, fonte editável, legenda e manifest.
ALLOWED_EXTENSIONS = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".gif",
        ".svg",
        ".html",
        ".md",
        ".txt",
        ".json",
        ".pdf",
        ".fig",
        ".ai",
        ".psd",
        ".sketch",
    }
)
MAX_FILE_BYTES = 100 * 1024 * 1024  # 100 MiB

_ID_RE = re.compile(r"^[A-Za-z0-9_-]{10,255}$")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")


class ConfigError(ValueError):
    """Configuração ausente, inválida ou insegura."""


class PathViolation(ValueError):
    """Caminho local fora da área permitida."""


class RemoteViolation(ValueError):
    """Identificador remoto fora da pasta autorizada."""


class ConflictError(ValueError):
    """Arquivo remoto de mesmo nome já existe com conteúdo diferente."""


def mask_id(value: str) -> str:
    """Mascara identificadores em mensagens e logs."""
    text = str(value)
    if len(text) <= 8:
        return "***"
    return f"{text[:4]}…{text[-4:]}"


def _has_drive_or_unc(value: str) -> bool:
    """Detecta absolutos do Windows (unidade ou UNC) mesmo em POSIX."""
    return bool(re.match(r"^[A-Za-z]:[\\/]", value)) or value.startswith(("\\\\", "//"))


def project_root() -> Path:
    """Raiz do projeto consumidor; por padrão, o diretório de trabalho atual."""
    raw = os.environ.get("VENESIS_PROJECT_ROOT")
    path = Path(raw).expanduser() if raw else Path.cwd()
    return path.resolve()


def creatives_root(root: Path | None = None) -> Path:
    """Diretório de criativos, lendo venesis.config.json quando existir."""
    base = (root or project_root()).resolve()
    config = base / "venesis.config.json"
    output = "creatives"

    if config.is_file():
        try:
            data = json.loads(config.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ConfigError(f"venesis.config.json inválido: {exc}") from exc

        rams = data.get("agents", {}).get("rams", {})
        value = rams.get("outputDir")
        if value is not None:
            if not isinstance(value, str) or not value.strip():
                raise ConfigError("agents.rams.outputDir deve ser um texto não vazio")
            output = value.strip()

    if not isinstance(output, str) or _has_drive_or_unc(output):
        raise ConfigError("agents.rams.outputDir deve ser relativo à raiz do projeto")
    candidate = Path(output).expanduser()
    if candidate.is_absolute():
        raise ConfigError("agents.rams.outputDir deve ser relativo à raiz do projeto")

    resolved = (base / candidate).resolve()
    if not resolved.is_relative_to(base):
        raise ConfigError("agents.rams.outputDir escapa da raiz do projeto")
    return resolved


def resolve_local(value: str | Path, base: Path, *, must_exist: bool = True) -> Path:
    """Resolve um caminho relativo e garante que permaneça dentro de `base`."""
    if not isinstance(value, (str, Path)) or not str(value).strip():
        raise PathViolation("Caminho local vazio")
    text = str(value)
    if Path(text).is_absolute() or _has_drive_or_unc(text):
        raise PathViolation("Use um caminho relativo ao diretório de criativos")

    resolved = (base.resolve() / Path(text)).resolve()
    if not resolved.is_relative_to(base.resolve()):
        raise PathViolation("Caminho escapa do diretório de criativos")
    if must_exist and not resolved.exists():
        raise PathViolation("Caminho local não existe")
    return resolved


def validate_local_file(value: str | Path, root: Path | None = None) -> Path:
    """Valida um arquivo candidato a upload."""
    base = creatives_root(root)
    path = resolve_local(value, base)
    if path.is_symlink():
        raise PathViolation("Links simbólicos não são enviados")
    if not path.is_file():
        raise PathViolation("O caminho não é um arquivo")
    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise PathViolation(f"Extensão não permitida: {path.suffix.lower() or 'sem extensão'}")
    size = path.stat().st_size
    if size <= 0:
        raise PathViolation("Arquivo vazio; não envie arquivos placeholder")
    if size > MAX_FILE_BYTES:
        raise PathViolation(f"Arquivo acima do limite de {MAX_FILE_BYTES} bytes")
    return path


def campaign_dir(value: str | Path, root: Path | None = None) -> tuple[Path, Path]:
    """Retorna (diretório da campanha, raiz de criativos)."""
    base = creatives_root(root)
    path = resolve_local(value, base)
    if path.is_symlink() or not path.is_dir():
        raise PathViolation("A campanha deve ser um diretório real dentro de creatives/")
    return path, base


def sanitize_segment(name: str) -> str:
    """Nome seguro para uma pasta ou arquivo no Drive."""
    if not isinstance(name, str):
        raise ConfigError("Nome de pasta inválido")
    cleaned = _CONTROL_RE.sub("", name).strip()
    cleaned = cleaned.replace("\\", "-").replace("/", "-")
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned or cleaned in {".", ".."}:
        raise ConfigError("Nome de pasta inválido")
    if len(cleaned) > 120:
        raise ConfigError("Nome de pasta muito longo (máximo 120 caracteres)")
    return cleaned


def campaign_parts(campaign: Path, base: Path) -> tuple[str, ...]:
    """Segmentos relativos da campanha, já sanitizados para o Drive."""
    relative = campaign.resolve().relative_to(base.resolve())
    parts = tuple(sanitize_segment(part) for part in relative.parts)
    if len(set(parts)) != len(parts):
        raise ConfigError("A campanha tem segmentos que colidem após sanitização")
    return parts


def iter_campaign_files(campaign: Path, base: Path) -> list[Path]:
    """Arquivos elegíveis de uma campanha, em ordem determinística."""
    campaign.resolve().relative_to(base.resolve())  # valida contenção
    files: list[Path] = []
    for path in sorted(campaign.rglob("*")):
        if path.is_symlink() or not path.is_file() or path.name.startswith("."):
            continue
        if path.suffix.lower() not in ALLOWED_EXTENSIONS:
            continue
        files.append(path)
    return files


def validate_folder_id(folder_id: str) -> str:
    """Valida o ID antes de usá-lo em consultas da API do Drive."""
    if not isinstance(folder_id, str):
        raise ConfigError("ID da pasta não configurado")
    value = folder_id.strip()
    if not _ID_RE.fullmatch(value):
        raise ConfigError("ID da pasta inválido ou não configurado")
    return value


def children_query(folder_id: str) -> str:
    """Consulta segura para listar filhos diretos de uma pasta."""
    return f"'{validate_folder_id(folder_id)}' in parents and trashed = false"


def escape_query_string(value: str) -> str:
    """Escapa aspas e barras em valores de consulta da API v3."""
    return str(value).replace("\\", "\\\\").replace("'", "\\'")


def file_md5(path: Path) -> str:
    """MD5 local para comparar com o md5Checksum devolvido pelo Drive."""
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def unique_names(values: Iterable[str]) -> list[str]:
    """Remove duplicidades preservando a ordem."""
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result
