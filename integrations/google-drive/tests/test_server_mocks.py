"""Testes das ferramentas MCP com mocks: sem credenciais e sem rede."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import core  # noqa: E402
import server  # noqa: E402
from fakes import FakeDrive  # noqa: E402

FOLDER = "root-fake-0001"


class ServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.env = patch.dict(
            os.environ,
            {
                "VENESIS_PROJECT_ROOT": str(self.root),
                "VENESIS_GDRIVE_FOLDER_ID": FOLDER,
            },
            clear=False,
        )
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(self.tmp.cleanup)

        self.drive = FakeDrive(
            [
                {
                    "id": FOLDER,
                    "name": "Pasta autorizada",
                    "mimeType": "application/vnd.google-apps.folder",
                    "parents": [],
                    "trashed": False,
                    "webViewLink": "https://drive.example/root",
                }
            ]
        )

    def _patch_service(self) -> None:
        patcher = patch.object(
            server.auth, "get_service", lambda interactive=True: self.drive
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def _make_creatives(self) -> Path:
        base = self.root / "creatives"
        (base / "drafts").mkdir(parents=True)
        return base

    def test_check_connection_sem_config_retorna_erro(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with patch.object(server.auth, "get_service", side_effect=AssertionError):
                result = server.drive_check_connection(interactive=False)
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"]["type"], "config")

    def test_check_connection_403_nao_retorna_sucesso(self) -> None:
        self._patch_service()
        self.drive.get_error_status = 403
        result = server.drive_check_connection(interactive=False)
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"]["type"], "provider")
        self.assertIn("acesso negado", result["error"]["message"])
        self.assertIn("drive_create_folder", result["hint"])

    def test_upload_rejeita_caminho_fora_de_creatives(self) -> None:
        with patch.object(server.auth, "get_service", side_effect=AssertionError):
            result = server.drive_upload_file("../segredo.png")
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"]["type"], "path")

    def test_upload_duplicata_identica_nao_envia(self) -> None:
        base = self._make_creatives()
        path = base / "drafts" / "01-cover-v001.png"
        path.write_bytes(b"conteudo png")
        self.drive.records["remote-existing"] = {
            "id": "remote-existing",
            "name": "01-cover-v001.png",
            "mimeType": "image/png",
            "parents": [FOLDER],
            "trashed": False,
            "md5Checksum": core.file_md5(path),
            "webViewLink": "https://drive.example/existing",
        }
        self._patch_service()
        with patch.object(server, "_upload_media", side_effect=AssertionError("upload")):
            result = server.drive_upload_file("drafts/01-cover-v001.png")
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], "duplicate")
        self.assertIn("ignorado", result["message"].lower())

    def test_upload_conflito_nao_sobrescreve(self) -> None:
        base = self._make_creatives()
        path = base / "drafts" / "01-cover-v001.png"
        path.write_bytes(b"conteudo png")
        self.drive.records["remote-existing"] = {
            "id": "remote-existing",
            "name": "01-cover-v001.png",
            "mimeType": "image/png",
            "parents": [FOLDER],
            "trashed": False,
            "md5Checksum": "0" * 32,
            "webViewLink": "https://drive.example/existing",
        }
        self._patch_service()
        with patch.object(server, "_upload_media", side_effect=AssertionError("upload")):
            result = server.drive_upload_file("drafts/01-cover-v001.png")
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], "conflict")
        self.assertIn("Nada foi sobrescrito", result["message"])

    def test_pasta_fora_da_raiz_autorizada_e_rejeitada(self) -> None:
        self.drive.records["foreign-fake-001"] = {
            "id": "foreign-fake-001",
            "name": "Outra pasta",
            "mimeType": "application/vnd.google-apps.folder",
            "parents": ["orphan-fake-001"],
            "trashed": False,
        }
        self.drive.records["orphan-fake-001"] = {
            "id": "orphan-fake-001",
            "name": "Orfã",
            "mimeType": "application/vnd.google-apps.folder",
            "parents": [],
            "trashed": False,
        }
        self._patch_service()
        result = server.drive_list_files("foreign-fake-001")
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"]["type"], "remote")
        self.assertFalse(any(call[0] == "list" for call in self.drive.calls))

    def test_sync_campaign_espelha_estrutura_sem_deletar(self) -> None:
        base = self._make_creatives()
        campaign = base / "instagram" / "2026" / "11" / "campanha-teste"
        (campaign / "drafts").mkdir(parents=True)
        (campaign / "sources").mkdir()
        (campaign / "briefing.md").write_bytes(b"briefing")
        (campaign / "manifest.json").write_bytes(b"{}")
        (campaign / "drafts" / "01-cover-v001.png").write_bytes(b"png")
        (campaign / "sources" / "01-cover-v001.svg").write_bytes(b"svg")

        uploaded: list[str] = []

        def fake_upload(path, service, parent_id, name):
            uploaded.append(path.name)
            file_id = f"up-{len(uploaded)}"
            return {
                "id": file_id,
                "name": path.name,
                "webViewLink": f"https://drive.example/{file_id}",
                "size": str(path.stat().st_size),
            }

        self._patch_service()
        with patch.object(server, "_upload_media", side_effect=fake_upload):
            result = server.drive_sync_campaign(
                "instagram/2026/11/campanha-teste"
            )

        self.assertTrue(result["ok"], result)
        self.assertEqual(len(result["uploaded"]), 4)
        self.assertEqual(
            set(uploaded),
            {"briefing.md", "manifest.json", "01-cover-v001.png", "01-cover-v001.svg"},
        )
        created = [call[1] for call in self.drive.calls if call[0] == "create"]
        self.assertTrue({"instagram", "2026", "11", "campanha-teste", "drafts", "sources"}.issubset(set(created)))
        self.assertFalse(any(call[0] in {"delete", "update"} for call in self.drive.calls))
        self.assertEqual(result["conflicts"], [])

    def test_create_folder_sem_pai_cria_no_raiz_e_orienta_env(self) -> None:
        self._patch_service()
        result = server.drive_create_folder("pasta-do-app")
        self.assertTrue(result["ok"])
        self.assertEqual(result["folder"]["name"], "pasta-do-app")
        self.assertIn("VENESIS_GDRIVE_FOLDER_ID", result["message"])
        self.assertFalse(any(call[0] == "get" for call in self.drive.calls))

    def test_erro_429_e_mapeado_para_cota(self) -> None:
        self._patch_service()
        self.drive.get_error_status = 429
        result = server.drive_check_connection(interactive=False)
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"]["type"], "provider")
        self.assertIn("cota", result["error"]["message"])


if __name__ == "__main__":
    unittest.main()
