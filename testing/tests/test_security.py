"""
Tests de sécurité
"""

import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


class TestCredentialsValidation:
    """Tests de validation des identifiants"""

    def test_credentials_from_env_vars(self):
        """Test que les credentials sont lus depuis les variables d'environnement"""
        with patch.dict(
            "os.environ",
            {"ACCOUNT_EMAIL": "test@example.com", "ACCOUNT_PASSWORD": "TestPass123"},
        ):
            # Recharger le module pour prendre en compte les nouvelles variables
            import importlib

            import conso_downloader

            importlib.reload(conso_downloader)

            assert conso_downloader.EMAIL == "test@example.com"
            assert conso_downloader.PASSWORD == "TestPass123"

    @pytest.mark.parametrize(
        "url",
        [
            "",
            "http://mon-compte.enedis.fr/",
            "https://example.com/",
            "https://mon-compte.enedis.fr.example.com/",
            "https://mon-compte.enedis.fr:8443/",
            "https://mon-compte.enedis.fr:not-a-port/",
            "https://secret@mon-compte.enedis.fr/",
            "https://mon-compte.enedis.fr/\n",
            "https://127.0.0.1/",
        ],
    )
    def test_reject_untrusted_origin(self, url: str) -> None:
        """Reject arbitrary hosts, credentials, ports and malformed URLs."""
        from conso_downloader import validate_enedis_url

        with pytest.raises(ValueError) as error:
            validate_enedis_url(url)
        assert "secret" not in str(error.value)

    @pytest.mark.parametrize(
        "url",
        [
            "https://mon-compte-particulier.enedis.fr/",
            "https://mon-compte.enedis.fr:443/login?oauth=example",
        ],
    )
    def test_accept_enedis_origin(self, url: str) -> None:
        """Preserve legitimate entry and OAuth account portals."""
        from conso_downloader import validate_enedis_url

        validate_enedis_url(url)

    @pytest.mark.parametrize(
        "function_name", ["login_step1_email", "login_step2_password"]
    )
    @patch("conso_downloader.WebDriverWait")
    def test_redirect_never_receives_credentials(
        self, mock_wait: MagicMock, function_name: str
    ) -> None:
        """Do not send credentials to a page redirected outside Enedis."""
        import conso_downloader

        field = MagicMock()
        driver = MagicMock()
        driver.current_url = "https://untrusted.example/"
        mock_wait.return_value.until.return_value = field
        login = getattr(conso_downloader, function_name)

        assert login(driver, "test-only-secret") is False
        field.send_keys.assert_not_called()
        driver.execute_script.assert_not_called()

    def test_https_url_validation(self):
        """Test que seules les URLs HTTPS sont acceptées"""
        # Cette fonction devrait être appelée au démarrage du module
        with patch.dict(
            "os.environ",
            {
                "ACCOUNT_EMAIL": "test@example.com",
                "ACCOUNT_PASSWORD": "TestPass123",
                "BASE_URL": "http://insecure.com",  # Non HTTPS
            },
        ):
            with pytest.raises(SystemExit):
                # Recharger le module devrait lever une erreur
                import importlib

                import conso_downloader

                importlib.reload(conso_downloader)


class TestDataMasking:
    """Tests du masquage de données sensibles"""

    def test_email_masking_in_logs(self):
        """Test que les emails sont masqués dans les logs"""
        with patch.dict(
            "os.environ",
            {"ACCOUNT_EMAIL": "john.doe@example.com", "ACCOUNT_PASSWORD": "pass123"},
        ):
            from conso_downloader import mask_sensitive_data

            masked = mask_sensitive_data("john.doe@example.com", "email")
            assert "john.doe" not in masked
            assert "@example.com" in masked
            assert "***" in masked

    def test_password_never_logged(self):
        """Test que les mots de passe ne sont jamais loggés en clair"""
        with patch.dict(
            "os.environ",
            {
                "ACCOUNT_EMAIL": "test@example.com",
                "ACCOUNT_PASSWORD": "MySecretPassword123!",
            },
        ):
            from conso_downloader import mask_sensitive_data

            masked = mask_sensitive_data("MySecretPassword123!", "password")
            assert "MySecretPassword123!" not in masked
            assert all(c == "*" for c in masked)


class TestFilePermissions:
    """Tests des permissions de fichiers"""

    @pytest.mark.skipif(sys.platform == "win32", reason="Permissions Unix uniquement")
    def test_log_file_permissions(self, tmp_path: Path):
        """Protect existing and newly rotated logs under a permissive umask."""
        (tmp_path / "downloader.log.2").write_text("test-only")
        (tmp_path / "downloader.log.2").chmod(0o644)
        environment = dict(
            os.environ,
            ACCOUNT_EMAIL="test@example.com",
            ACCOUNT_PASSWORD="test-only",
            BASE_URL="https://mon-compte-particulier.enedis.fr/",
            PYTHONPATH=str(Path(__file__).parents[2]),
        )
        subprocess.run(
            [
                sys.executable, "-c",
                "import os; os.umask(0o022); "
                "import conso_downloader as app; "
                "app.logger.info('test-only'); "
                "handler=next(h for h in app.logging.getLogger().handlers "
                "if isinstance(h, app.RotatingFileHandler)); "
                "handler.doRollover(); app.logger.info('test-only')",
            ],
            cwd=tmp_path, env=environment, check=True,
            capture_output=True, text=True,
        )
        files = list(tmp_path.glob("downloader.log*"))
        assert len(files) >= 2
        assert all(stat.S_IMODE(path.stat().st_mode) == 0o600 for path in files)

    @pytest.mark.skipif(sys.platform == "win32", reason="Permissions Unix uniquement")
    @patch("conso_downloader.webdriver.Chrome")
    def test_download_dir_permissions(
        self, mock_chrome: MagicMock, tmp_path: Path
    ):
        """Repair existing public directories and exports before browser use."""
        from conso_downloader import setup_driver

        directory = tmp_path / "downloads"
        directory.mkdir()
        directory.chmod(0o755)
        export = directory / "test.xlsx"
        export.write_bytes(b"test-only")
        export.chmod(0o644)

        setup_driver(str(directory))

        assert stat.S_IMODE(directory.stat().st_mode) == 0o700
        assert stat.S_IMODE(export.stat().st_mode) == 0o600


class TestAntiDetection:
    """Tests des mécanismes anti-détection"""

    def test_random_user_agent_is_realistic(self):
        """Test que les User-Agents sont réalistes"""
        with patch.dict(
            "os.environ",
            {"ACCOUNT_EMAIL": "test@example.com", "ACCOUNT_PASSWORD": "pass123"},
        ):
            from conso_downloader import USER_AGENTS, get_random_user_agent

            ua = get_random_user_agent()

            # Vérifier que c'est un User-Agent valide
            assert "Mozilla" in ua
            assert ua in USER_AGENTS

    def test_user_agent_rotation(self):
        """Test que les User-Agents changent (rotation)"""
        with patch.dict(
            "os.environ",
            {"ACCOUNT_EMAIL": "test@example.com", "ACCOUNT_PASSWORD": "pass123"},
        ):
            from conso_downloader import USER_AGENTS, get_random_user_agent

            if len(USER_AGENTS) > 1:
                # Générer plusieurs UA et vérifier qu'ils ne sont pas tous identiques
                agents = [get_random_user_agent() for _ in range(20)]
                unique_agents = set(agents)

                # Il devrait y avoir au moins 2 UA différents
                assert len(unique_agents) > 1


class TestSecureConfiguration:
    """Tests de configuration sécurisée"""

    def test_no_credentials_in_code(self):
        """Test qu'il n'y a pas de credentials en dur dans le code"""
        # Lire le fichier source (dans le répertoire racine du projet)
        source_file = Path(__file__).parent.parent.parent / "conso_downloader.py"
        content = source_file.read_text()

        # Vérifier qu'il n'y a pas de patterns suspects
        suspicious_patterns = ['EMAIL = "', 'PASSWORD = "', "email@", "password="]

        for pattern in suspicious_patterns:
            # Ignorer les commentaires et les variables d'environnement
            lines = content.split("\n")
            for line in lines:
                if pattern in line and not line.strip().startswith("#"):
                    # S'assurer que c'est bien une variable d'env
                    if "os.getenv" not in line and "EMAIL = EMAIL" not in line and "PASSWORD = PASSWORD" not in line:
                        # Vérifier qu'il n'y a pas de vrai email/password
                        if "@" in line and ".com" in line:
                            # Vérifier que c'est un exemple
                            assert "example.com" in line.lower() or "test" in line.lower() or "mai.l" in line.lower()
