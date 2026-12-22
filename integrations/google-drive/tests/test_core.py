"""Testes unitários puros: não usam credenciais, rede ou dependências externas."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import core  # noqa: E402


class CoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.env = patch.dict(os.environ, {"VENESIS_PROJECT_ROOT": str(self.root)}, clear=False)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(self.tmp.cleanup)

    def test_mask_id_nao_revela_identificador_completo(self) -> None:
        masked = core.mask_id("abcDEF1234567890XYZ")
        self.assertNotIn("DEF1234567890", masked)
        self.assertTrue(masked.startswith("abc"))
        self.assertTrue(masked.endswith("XYZ"))

    def test_folder_id_rejeita_injecao_de_consulta(self) -> None:
        self.assertEqual(core.validate_folder_id("abcDEF1234567890"), "abcDEF1234567890")
        with self.assertRaises(core.ConfigError):
            core.validate_folder_id("abc' or 'a'='a")
        with self.assertRaises(core.ConfigError):
            core.validate_folder_id("curto")
        with self.assertRaises(core.ConfigError):
            core.validate_folder_id("")

    def test_children_query_usa_id_validado(self) -> None:
        query = core.children_query("abcDEF1234567890")
        self.assertEqual(query, "'abcDEF1234567890' in parents and trashed = false")

    def test_escape_query_string(self) -> None:
        self.assertEqual(core.escape_query_string("capa' v1\\final"), "capa\\' v1\\\\final")

    def test_creatives_root_padrao(self) -> None:
        self.assertEqual(core.creatives_root(), self.root / "creatives")

    def test_creatives_root_respeita_config(self) -> None:
        (self.root / "venesis.config.json").write_text(
            '{"agents": {"rams": {"outputDir": "./artes"}}}', encoding="utf-8"
        )
        self.assertEqual(core.creatives_root(), self.root / "artes")

    def test_creatives_root_rejeita_config_fora_da_raiz(self) -> None:
        (self.root / "venesis.config.json").write_text(
            '{"agents": {"rams": {"outputDir": "../fora"}}}', encoding="utf-8"
        )
        with self.assertRaises(core.ConfigError):
            core.creatives_root()

    def test_creatives_root_rejeita_json_invalido(self) -> None:
        (self.root / "venesis.config.json").write_text("{invalido", encoding="utf-8")
        with self.assertRaises(core.ConfigError):
            core.creatives_root()

    def test_resolve_local_rejeita_traversal_e_absoluto(self) -> None:
        base = self.root / "creatives"
        base.mkdir()
        with self.assertRaises(core.PathViolation):
            core.resolve_local("../segredo.txt", base)
        with self.assertRaises(core.PathViolation):
            core.resolve_local(str(self.root / "creatives" / "ok.txt"), base)
        with self.assertRaises(core.PathViolation):
            core.resolve_local("C:/Windows/system32", base)

    def test_validate_local_file_filtra_extensao_e_tamanho(self) -> None:
        base = self.root / "creatives"
        (base / "drafts").mkdir(parents=True)
        ok = base / "drafts" / "01-cover-v001.png"
        ok.write_bytes(b"png")
        self.assertEqual(core.validate_local_file("drafts/01-cover-v001.png"), ok)

        (base / "drafts" / "malware.exe").write_bytes(b"x")
        with self.assertRaises(core.PathViolation):
            core.validate_local_file("drafts/malware.exe")

        (base / "drafts" / "vazio.svg").write_bytes(b"")
        with self.assertRaises(core.PathViolation):
            core.validate_local_file("drafts/vazio.svg")

        with patch.object(core, "MAX_FILE_BYTES", 2):
            with self.assertRaises(core.PathViolation):
                core.validate_local_file("drafts/01-cover-v001.png")

    def test_campaign_parts_e_arquivos_elegiveis(self) -> None:
        base = self.root / "creatives"
        campaign = base / "instagram" / "2026" / "11" / "campanha-teste"
        (campaign / "drafts").mkdir(parents=True)
        (campaign / "sources").mkdir()
        (campaign / "drafts" / "01-cover-v001.png").write_bytes(b"png")
        (campaign / "sources" / "01-cover-v001.svg").write_bytes(b"svg")
        (campaign / "manifest.json").write_bytes(b"{}")
        (campaign / ".DS_Store").write_bytes(b"x")
        (campaign / "rascunho.exe").write_bytes(b"x")

        self.assertEqual(
            core.campaign_parts(campaign, base),
            ("instagram", "2026", "11", "campanha-teste"),
        )
        names = [p.name for p in core.iter_campaign_files(campaign, base)]
        self.assertEqual(
            names,
            ["01-cover-v001.png", "manifest.json", "01-cover-v001.svg"],
        )

    def test_sanitize_segment(self) -> None:
        self.assertEqual(core.sanitize_segment("  instagram\\2026 "), "instagram-2026")
        self.assertEqual(core.sanitize_segment("a\x00b"), "ab")
        with self.assertRaises(core.ConfigError):
            core.sanitize_segment("..")
        with self.assertRaises(core.ConfigError):
            core.sanitize_segment("\x00")


if __name__ == "__main__":
    unittest.main()
