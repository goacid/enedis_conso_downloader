"""Launch the downloader headlessly using validated environment settings."""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Mapping


def build_command(environment: Mapping[str, str]) -> List[str]:
    """Build CLI arguments from credentials, optional dates and loop settings."""
    for name in ("ACCOUNT_EMAIL", "ACCOUNT_PASSWORD"):
        if not environment.get(name):
            raise ValueError(f"Variable obligatoire manquante : {name}")

    loop = environment.get("LOOP", "false").lower()
    if loop not in ("true", "false", "1", "0"):
        raise ValueError("LOOP doit valoir true, false, 1 ou 0")

    try:
        interval = int(environment.get("INTERVAL", "30"))
    except ValueError as error:
        raise ValueError("INTERVAL doit être un entier positif") from error
    if interval <= 0:
        raise ValueError("INTERVAL doit être un entier positif")

    command = [sys.executable, "/app/conso_downloader.py", "--headless"]
    dates = {}
    for name, option in (
        ("START_DATE", "--start-date"),
        ("END_DATE", "--end-date"),
    ):
        value = environment.get(name, "")
        if value:
            try:
                dates[name] = datetime.strptime(value, "%d/%m/%Y")
            except ValueError as error:
                raise ValueError(
                    f"{name} doit être une date valide au format JJ/MM/AAAA"
                ) from error
            command.extend([option, value])

    end = dates.get("END_DATE", datetime.now() - timedelta(days=1))
    start = dates.get("START_DATE", end - timedelta(days=6))
    if start > end:
        raise ValueError("START_DATE doit précéder ou égaler END_DATE")
    if end > datetime.now():
        raise ValueError("END_DATE ne doit pas être dans le futur")
    if (end - start).days > 365:
        raise ValueError("La période ne doit pas dépasser 365 jours")

    if loop in ("true", "1"):
        command.extend(["--loop", "--interval", f"{interval}"])
    return command


def main() -> None:
    """Prepare private downloads and replace this process with the downloader."""
    try:
        command = build_command(os.environ)
        os.umask(0o077)
        downloads = Path("downloads")
        downloads.mkdir(mode=0o700, exist_ok=True)
        downloads.chmod(0o700)
    except (ValueError, OSError) as error:
        print(f"Erreur de configuration Docker : {error}", file=sys.stderr)
        sys.exit(1)
    os.execv(command[0], command)


if __name__ == "__main__":
    main()
