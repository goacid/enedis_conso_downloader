# Security Audit & OWASP Skill

## Description
Expertise in identifying security vulnerabilities, enforcing data protection, and secure configuration management in Python applications.

## Capabilities

### 1. Credential Management
-   **Secret Detection**: Identify hardcoded secrets (API keys, passwords, tokens) in source code.
-   **Safe Loading**: implement `os.environ.get()` or secure vault integration for all sensitive values.
-   **Output Sanitization**: Ensure no secrets are printed to stdout/stderr or written to logs unmasked.

### 2. File & System Security
-   **Permission Auditing**: Verify that sensitive files (config, logs) have restrictive permissions (e.g., `0o600`).
-   **Path Traversal Prevention**: Validate file paths coming from user input or external sources.
-   **Subprocess Safety**: Ensure usage of `shlex.quote()` when constructing shell commands.

### 3. Cryptography & Randomness
-   **Secure Randomness**: Enforce usage of `secrets` module instead of `random` for generating tokens or passwords.
-   **Encryption**: Verify usage of strong encryption standards if data at rest is handled.

### 4. Tooling Knowledge
-   Ability to interpret output from security scanners like **Bandit**.
