# Testing & CI Mastery Skill

## Description
Proficiency in the Pytest ecosystem, mocking strategies, and ensuring code testability.

## Capabilities

### 1. Pytest Framework
-   **Fixture Management**: Utilize `conftest.py` effectively for shared setup/teardown.
-   **Parametrization**: Use `@pytest.mark.parametrize` to reduce test duplication.
-   **Markers**: Understand and use markers like `@pytest.mark.skipif` or custom markers.

### 2. Mocking & Isolation
-   **Pytest-Mock**: Expert usage of the `mocker` fixture to patch external dependencies (e.g., `requests.get`, `selenium.webdriver`).
-   **Avoid Side Effects**: Ensure tests do not perform real network calls or file system writes (use `tmp_path`).

### 3. Test Coverage & Maintenance
-   **Coverage Analysis**: Interpret `coverage.py` reports to identify untested code paths.
-   **Regression Prevention**: Ensure new features or bug fixes include corresponding test cases.
-   **Performance**: Optimize slow tests using `pytest-xdist` or better mocking.
