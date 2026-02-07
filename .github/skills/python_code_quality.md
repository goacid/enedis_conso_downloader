# Python Code Quality & Modernization Skill

## Description
Expertise in modern Python coding standards, refactoring legacy patterns, and enforcing static type safety.

## Capabilities

### 1. Modern Python Practices
-   **Pathlib Migration**: Ability to refactor all `os.path` and `glob` usage to `pathlib.Path` objects.
    -   *Bad*: `os.path.join(DIR, "file.txt")`
    -   *Good*: `Path(DIR) / "file.txt"`
-   **F-strings**: Replace `%` formatting and `.format()` with f-strings.
-   **Data Classes**: Suggest `dataclasses` for simple data holding classes.

### 2. Static Analysis & Linting
-   **PEP 8 Compliance**: Enforce line length, whitespace, and import sorting (isort).
-   **Type Hinting**: 
    -   Add missing type hints to function signatures.
    -   Use `typing` module (List, Dict, Optional) or Python 3.10+ `|` syntax.
    -   Verify strict `-> None` for void functions.

### 3. Refactoring Patterns
-   Extract complex logic into small, testable functions with single responsibilities.
-   Replace magic numbers/strings with named constants.
-   Add PEP 257 compliant docstrings to all public modules, classes, and functions.
