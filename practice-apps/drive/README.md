# SkillKraft Drive (practice app)
The app used in the laptop sessions. Made-up data only. Run it on your own laptop; never put it on a public address.

1. Install Python 3.12.
2. In this folder: `python -m venv .venv`, activate it, then `pip install -r requirements.txt`.
3. Start: `uvicorn app:app --port 8000`, then open http://127.0.0.1:8000
4. Users: `ana` / `ana-pass-1` and `bo` / `bo-pass-1`.
5. Trainer only: set `DRIVE_BUGS=1` before starting to switch on the planted defects.

From the Android emulator the laptop is at `http://10.0.2.2:8000`.
## The larger project
Learners start with the [project task sheet](project/README.md). Open http://127.0.0.1:8000/cloud for accounts, folders, sharing and administration. Its interface is under `/v1/api`, and every endpoint is listed at http://127.0.0.1:8000/docs. Register your own user; the administrator is `admin@drive.test` / `admin-pass-1`. `POST /v1/api/reset/system` empties it.

The Android app is in [android](android/README.md).

Data is forgotten when the app stops; `POST /api/reset` empties it.
