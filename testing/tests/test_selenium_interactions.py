"""
Tests des interactions Selenium
"""

import sys
from pathlib import Path
from typing import Callable, Optional
from unittest.mock import MagicMock, call, patch

import pytest
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


class TestAcceptCookies:
    """Tests pour la fonction accept_cookies"""

    @patch("conso_downloader.WebDriverWait")
    def test_accept_cookies_success(self, mock_wait_class):
        """Test d'acceptation réussie des cookies"""
        from conso_downloader import accept_cookies

        # Setup
        mock_driver = MagicMock()
        mock_button = MagicMock()
        mock_button.is_displayed.return_value = True
        mock_button.is_enabled.return_value = True

        mock_wait = MagicMock()
        
        # Configurer until pour exécuter la fonction de callback (nouveau comportement)
        def side_effect(callback):
            return callback(mock_driver)
            
        mock_wait.until.side_effect = side_effect
        mock_wait_class.return_value = mock_wait
        
        # Configurer find_element pour retourner le bouton quand appelé dans le callback
        mock_driver.find_element.return_value = mock_button

        # Test
        result = accept_cookies(mock_driver, "test_button_id")

        # Vérifications
        assert result is True
        mock_driver.execute_script.assert_called_once()

    @patch("conso_downloader.WebDriverWait")
    @patch("conso_downloader.TimeoutException", Exception)
    def test_accept_cookies_timeout(self, mock_wait_class):
        """Test quand le popup n'apparaît pas"""
        from conso_downloader import accept_cookies

        # Setup
        mock_driver = MagicMock()
        mock_wait = MagicMock()
        mock_wait.until.side_effect = Exception("Timeout")
        mock_wait_class.return_value = mock_wait

        # Test
        result = accept_cookies(mock_driver)

        # Vérifications
        assert result is False


class TestLoginStep1Email:
    """Tests pour la fonction login_step1_email"""

    @patch("conso_downloader.WebDriverWait")
    @patch("conso_downloader.time.sleep")
    def test_login_step1_success(self, mock_sleep, mock_wait_class):
        """Test de saisie email réussie"""
        from conso_downloader import login_step1_email

        # Setup
        mock_driver = MagicMock()
        mock_email_field = MagicMock()
        mock_driver.current_url = "https://mon-compte.enedis.fr/"
        mock_button = MagicMock()
        mock_button.is_enabled.return_value = True

        mock_wait = MagicMock()
        mock_wait.until.return_value = mock_email_field
        mock_wait_class.return_value = mock_wait

        mock_driver.find_element.return_value = mock_button

        # Test
        result = login_step1_email(mock_driver, "test@example.com")

        # Vérifications
        assert result is True
        mock_email_field.clear.assert_called_once()
        mock_email_field.send_keys.assert_called_once_with("test@example.com")

    @patch("conso_downloader.WebDriverWait")
    def test_login_step1_failure(self, mock_wait_class):
        """Test d'échec de saisie email"""
        from conso_downloader import login_step1_email

        # Setup
        mock_driver = MagicMock()
        mock_wait = MagicMock()
        mock_wait.until.side_effect = Exception("Element not found")
        mock_wait_class.return_value = mock_wait

        # Test
        result = login_step1_email(mock_driver, "test@example.com")

        # Vérifications
        assert result is False


class TestLoginStep2Password:
    """Tests pour la fonction login_step2_password"""

    @patch("conso_downloader.WebDriverWait")
    @patch("conso_downloader.time.sleep")
    def test_login_step2_success(self, mock_sleep, mock_wait_class):
        """Test de saisie mot de passe réussie"""
        from conso_downloader import login_step2_password

        # Setup
        mock_driver = MagicMock()
        mock_password_field = MagicMock()
        mock_driver.current_url = "https://mon-compte.enedis.fr/"
        mock_button = MagicMock()

        mock_wait = MagicMock()
        mock_wait.until.return_value = mock_password_field
        mock_wait_class.return_value = mock_wait

        mock_driver.find_element.return_value = mock_button

        # Test
        result = login_step2_password(mock_driver, "password123")

        # Vérifications
        assert result is True
        mock_password_field.clear.assert_called_once()
        mock_password_field.send_keys.assert_called_once_with("password123")

    @patch("conso_downloader.WebDriverWait")
    def test_login_step2_failure(self, mock_wait_class):
        """Test d'échec de saisie mot de passe"""
        from conso_downloader import login_step2_password

        # Setup
        mock_driver = MagicMock()
        mock_wait = MagicMock()
        mock_wait.until.side_effect = Exception("Element not found")
        mock_wait_class.return_value = mock_wait

        # Test
        result = login_step2_password(mock_driver, "password123")

        # Vérifications
        assert result is False


class TestNavigateToConsumption:
    """Tests pour la fonction navigate_to_consumption"""

    @patch("conso_downloader.accept_cookies")
    @patch("conso_downloader.WebDriverWait")
    @patch("conso_downloader.time.sleep")
    def test_navigate_success(self, mock_sleep, mock_wait_class, mock_accept_cookies):
        """Test de navigation réussie"""
        from conso_downloader import navigate_to_consumption

        # Setup
        mock_driver = MagicMock()

        # Mock bouton "Ma consommation"
        mock_menu_button = MagicMock()
        mock_menu_button.is_displayed.return_value = True
        mock_menu_button.text = "Ma consommation"

        # Mock lien "Suivre ma consommation"
        mock_link = MagicMock()
        mock_link.is_displayed.return_value = True
        mock_link.text = "Suivre ma consommation"

        mock_driver.find_elements.side_effect = [
            [mock_menu_button],  # Première recherche de boutons
            [mock_link],  # Recherche de liens
        ]

        mock_wait = MagicMock()
        mock_wait_class.return_value = mock_wait

        # Test
        result = navigate_to_consumption(mock_driver)

        # Vérifications
        assert result is True
        mock_accept_cookies.assert_called_once()


class TestSwitchToIframe:
    """Tests pour la fonction switch_to_iframe"""

    @patch("conso_downloader.WebDriverWait")
    def test_switch_to_iframe_success(self, mock_wait_class):
        """Test de basculement réussi vers iframe"""
        from conso_downloader import switch_to_iframe

        # Setup
        mock_driver = MagicMock()
        mock_iframe = MagicMock()
        mock_iframe.get_attribute.return_value = "https://example.com/mes-mesures"

        mock_driver.find_elements.return_value = [mock_iframe]
        mock_driver.execute_script.return_value = "complete"

        mock_wait = MagicMock()
        mock_wait.until.return_value = None
        mock_wait_class.return_value = mock_wait

        # Test
        result = switch_to_iframe(mock_driver)

        # Vérifications
        assert result is True
        mock_driver.switch_to.frame.assert_called_once_with(mock_iframe)

    @patch("conso_downloader.WebDriverWait")
    def test_switch_to_iframe_not_found(self, mock_wait_class):
        """Test quand iframe n'est pas trouvée"""
        from conso_downloader import switch_to_iframe

        # Setup
        mock_driver = MagicMock()
        mock_driver.find_elements.return_value = []

        mock_wait = MagicMock()
        mock_wait.until.side_effect = Exception("Timeout")
        mock_wait_class.return_value = mock_wait

        # Test
        result = switch_to_iframe(mock_driver)

        # Vérifications
        assert result is False

    @patch("conso_downloader.time.sleep")
    @patch("conso_downloader.WebDriverWait")
    def test_unready_frame_fails(
        self, mock_wait_class: MagicMock, mock_sleep: MagicMock
    ) -> None:
        """Reject a loaded iframe whose measurement controls never appear."""
        from conso_downloader import switch_to_iframe

        driver = MagicMock()
        frame = MagicMock()
        frame.get_attribute.return_value = "https://example.com/mes-mesures"
        driver.find_elements.return_value = [frame]
        mock_wait_class.return_value.until.side_effect = [
            True, True, TimeoutException(),
        ]

        assert switch_to_iframe(driver) is False
        mock_sleep.assert_not_called()


class TestSelectHeuresMode:
    """Tests pour la fonction select_heures_mode"""

    @patch("conso_downloader.WebDriverWait")
    @patch("conso_downloader.time.sleep")
    def test_select_heures_mode_success(self, mock_sleep, mock_wait_class):
        """Test de sélection mode Heures réussie"""
        from conso_downloader import select_heures_mode

        # Setup
        mock_driver = MagicMock()
        mock_span = MagicMock()
        mock_span.is_displayed.return_value = True
        mock_span.text = "Heures"
        mock_label = MagicMock()
        mock_span.find_element.return_value = mock_label

        mock_driver.find_elements.side_effect = (
            lambda by, selector: [mock_span] if by == By.XPATH else []
        )

        mock_wait = MagicMock()
        mock_wait_class.return_value = mock_wait

        # Test
        result = select_heures_mode(mock_driver)

        # Vérifications
        assert result is True
        mock_driver.execute_script.assert_called_once()

    def test_select_heures_mode_not_found(self):
        """Test quand bouton Heures n'est pas trouvé"""
        from conso_downloader import select_heures_mode

        # Setup
        mock_driver = MagicMock()
        mock_driver.find_elements.return_value = []

        # Test
        result = select_heures_mode(mock_driver)

        # Vérifications
        assert result is False

    @patch("conso_downloader.WebDriverWait")
    def test_select_load_curve(self, mock_wait_class: MagicMock) -> None:
        """Select load-curve data before accepting the singular hourly tab."""
        from conso_downloader import select_heures_mode

        driver = MagicMock()
        selector = MagicMock()
        option = MagicMock()
        hourly_tab = MagicMock()
        driver.find_elements.return_value = [selector]
        driver.find_element.side_effect = [option, hourly_tab]
        option.is_displayed.return_value = True
        option.is_enabled.return_value = True
        mock_wait_class.return_value.until.side_effect = (
            lambda condition: condition(driver)
        )

        assert select_heures_mode(driver) is True
        assert driver.execute_script.call_args_list == [
            call("arguments[0].click();", selector),
            call("arguments[0].click();", option),
        ]
        assert driver.find_element.call_args_list[0].args == (
            By.CSS_SELECTOR, "sds-option[data-value='courbeDeCharge']",
        )

    @patch("conso_downloader.WebDriverWait")
    def test_load_curve_unavailable(
        self, mock_wait_class: MagicMock
    ) -> None:
        """Do not silently substitute daily energy for unavailable load data."""
        from conso_downloader import select_heures_mode

        driver = MagicMock()
        driver.find_elements.return_value = [MagicMock()]
        mock_wait_class.return_value.until.side_effect = TimeoutException()

        assert select_heures_mode(driver) is False


class TestVisualizeAndDownload:
    """Verify both portal versions and actual download completion."""

    @pytest.mark.parametrize("current_portal", [True, False])
    @patch("conso_downloader.WebDriverWait")
    def test_download_completed(
        self,
        mock_wait_class: MagicMock,
        current_portal: bool,
        tmp_path: Path,
    ) -> None:
        """Accept automatic or explicit visualization only with a final file."""
        from conso_downloader import visualize_and_download

        driver = MagicMock()
        download_button = MagicMock()
        download_button.text = "Télécharger le .xlsx"
        visualize_button = MagicMock()
        visualize_button.text = "Visualiser"
        driver.find_elements.side_effect = (
            lambda by, selector: [MagicMock()] if current_portal
            and by == By.CSS_SELECTOR else (
                [visualize_button, download_button] if by == By.TAG_NAME
                else []
            )
        )

        def click_script(script: str, element: MagicMock) -> None:
            """Finish the export when the download button is clicked."""
            if element is download_button:
                (tmp_path / "export.xlsx").write_bytes(b"workbook")

        driver.execute_script.side_effect = click_script
        mock_wait_class.return_value.until.side_effect = (
            lambda condition: condition(driver)
        )

        assert visualize_and_download(driver, tmp_path) is True
        assert driver.execute_script.call_count == (
            1 if current_portal else 2
        )

    @pytest.mark.parametrize(
        "pending_file", [None, "export.xlsx.crdownload", "export.xlsx"]
    )
    @patch("conso_downloader.WebDriverWait")
    def test_download_not_completed(
        self,
        mock_wait_class: MagicMock,
        pending_file: Optional[str],
        tmp_path: Path,
    ) -> None:
        """Reject old exports, temporary downloads and empty final files."""
        from conso_downloader import visualize_and_download

        (tmp_path / "previous.xlsx").write_bytes(b"previous workbook")
        driver = MagicMock()
        button = MagicMock()
        button.text = "Télécharger le .xlsx"
        driver.find_elements.side_effect = (
            lambda by, selector: [button]
        )

        def click_script(script: str, element: MagicMock) -> None:
            """Simulate a pending or failed export without a complete file."""
            if pending_file:
                (tmp_path / pending_file).touch()

        def until(condition: Callable[[MagicMock], object]) -> object:
            """Evaluate completion once, failing rather than waiting a minute."""
            result = condition(driver)
            if not result:
                raise TimeoutException()
            return result

        driver.execute_script.side_effect = click_script
        mock_wait_class.return_value.until.side_effect = until

        assert visualize_and_download(driver, tmp_path) is False
