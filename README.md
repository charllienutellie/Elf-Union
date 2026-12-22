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

## Workshop backend

For the offline demo set `ELF_FIXTURES=1` and `ELF_DEMO_NOW=2027-01-14T16:00:00+08:00` in your local `.env`. Run `uvicorn elf_union.web:app --reload` from the project root. Open [the Workshop](http://127.0.0.1:8000) or [the interactive API](http://127.0.0.1:8000/docs). The Workshop serves the team's static files as they land.

Use a disposable demo database. `POST /api/demo/reset` replaces the demo user's events, settings, calendar connection and rewards. Follow [the API contract](docs/API-CONTRACT.md) to check supper, accept the recommended slot and buy the reindeer during its real December 2026 sale. Run a single worker. Pending decisions and fixes expire on restart or when replaced.

Calendar import accepts pasted ICS, the demo feed or a private HTTPS Google Calendar iCal link. Only the connection status is returned. The app never writes to Google Calendar. Keep this single-user demo on localhost.
