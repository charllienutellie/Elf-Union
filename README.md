# Elf Union

Elf Union: your animal companion protects your sleep from overbooking.

## Setup

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
# If activation is blocked, run this once and confirm:
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
Copy-Item .env.example .env
```

### macOS

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Never commit `.env`; it can contain private credentials.

## Checks

```sh
pytest -q
```

## Demo

Run saved scenarios without API calls:

```sh
python demo.py --scenario supper --fixtures
python demo.py --scenario lunch --fixtures
python demo.py --scenario meeting --fixtures
python demo.py --scenario injection --fixtures
```

The web app and Telegram bot are coming soon.
