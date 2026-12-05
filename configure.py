"""Save an API key locally using hidden terminal input. Never contacts the API."""

from getpass import getpass
from pathlib import Path
import shutil
import sys

from dotenv import set_key


def main() -> int:
    if not sys.stdin.isatty():
        print("Run this setup command in your own Terminal so the key can be entered privately.")
        return 1
    root = Path(__file__).resolve().parent
    path = root / ".env"
    print("Paste your OpenAI API key below. The input is hidden; no dots or characters will appear.")
    secret = getpass("API key: ").strip()
    if not secret:
        print("No key entered. Nothing was changed.")
        return 1
    if any(character.isspace() for character in secret):
        print("The key contains whitespace. Copy only the key, then run setup again.")
        return 1
    if not path.exists():
        shutil.copyfile(root / ".env.example", path)
    path.chmod(0o600)
    set_key(path, "OPENAI_API_KEY", secret, quote_mode="always")
    path.chmod(0o600)
    print("API key saved locally. It is excluded from Git. Restart a running app to load it.")
    print("Start the tutor: python -m streamlit run app.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
