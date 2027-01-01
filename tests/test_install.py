import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATHS = ROOT / "share" / "install-paths.sh"


def vault_path(config: Path, default: str, home: Path) -> str:
    result = subprocess.run(
        ["bash", "-c", 'source "$1"; vault_path_from_config "$2" "$3"',
         "check", str(PATHS), str(config), default],
        capture_output=True, text=True, check=True,
        env={**os.environ, "HOME": str(home)})
    return result.stdout.rstrip("\n")


class InstallTests(unittest.TestCase):
    def test_install_help_exits_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                ["bash", str(ROOT / "install.sh"), "--help"],
                capture_output=True, text=True,
                env={**os.environ, "HOME": tmp})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("--yes", result.stdout)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_install_refuses_unknown_option(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                ["bash", str(ROOT / "install.sh"), "--bogus"],
                capture_output=True, text=True,
                env={**os.environ, "HOME": tmp})
            self.assertEqual(result.returncode, 2)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_bootstrap_help_exits_cleanly(self):
        result = subprocess.run(
            ["bash", str(ROOT / "tools" / "bootstrap-claude-engine.sh"), "--help"],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--prefix", result.stdout)

    def test_vault_defaults_when_config_is_missing_or_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            missing = home / "missing.toml"
            self.assertEqual(vault_path(missing, "~/vault/default", home),
                             str(home / "vault" / "default"))
            broken = home / "broken.toml"
            broken.write_text("[claude\nvault = ")
            self.assertEqual(vault_path(broken, "~/vault/default", home),
                             str(home / "vault" / "default"))

    def test_vault_expands_home_and_respects_empty_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            config = home / "config.toml"
            config.write_text('[claude]\nvault = "~/Documents/Vault"\n')
            self.assertEqual(vault_path(config, "~/vault/default", home),
                             str(home / "Documents" / "Vault"))
            config.write_text('[claude]\nvault = ""\n')
            self.assertEqual(vault_path(config, "~/vault/default", home), "")
            config.write_text('[claude]\nvault = "/srv/vault"\n')
            self.assertEqual(vault_path(config, "~/vault/default", home), "/srv/vault")


if __name__ == "__main__":
    unittest.main()
