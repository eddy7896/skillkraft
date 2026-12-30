# The Drive project
You are the tester of SkillKraft Drive. Work alone. Write tests for its interface, its web page, its speed and its Android app.

## Start the app
In the folder above this one:

    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app:app --port 8000

Leave it running. The web page is http://127.0.0.1:8000/cloud and every endpoint is listed at http://127.0.0.1:8000/docs.
Every answer has the shape `{"code", "message", "data"}`. The administrator is `admin@drive.test` / `admin-pass-1`.
Start each test run with `POST /v1/api/reset/system`, so earlier runs do not affect it.

## Rules the app must follow
| Area | Rules |
|---|---|
| Accounts | Registering answers 201, "Registered successfully". An email registers once and needs a name, an @ and a dot in the domain. A password has 8 to 32 characters. A verification code works once. After signing out the token stops working. |
| Files | Names are unique inside a folder, ignoring capitals. A folder's details count its own folders and files; its size includes everything inside. A path reads "My Files/Docs/a.txt". A deleted file goes to the recycle bin and can be restored. |
| Sharing | A share opens only with its 4-character access code, for 1, 7 or 30 days, or for ever. A cancelled or expired share answers 404. Only the owner can change or cancel it. |
| Administration | Only the administrator lists, disables, resizes or deletes users. A disabled user is signed out at once and cannot sign in. |

## Your tasks
| Part | Make | Starter | Run it | Finished when |
|---|---|---|---|---|
| 1. Interface | Three Postman collections: accounts; files; sharing and administration | `postman/starter.json` | Postman, or `cd postman` then `newman run starter.json --env-var baseUrl=http://127.0.0.1:8000` | Each scores 100% on the platform (session 13) |
| 2. Web page | A pytest file using Selenium | `web/test_web.py` | `cd web` then `pytest` | 100% on the platform (session 19) |
| 3. Load | A JMeter plan for one user journey | `load/starter.jmx` | `jmeter -n -t load/starter.jmx -l result.jtl` | 100% on the platform (session 24) |
| 4. Android | Appium tests for the app | `android/test_app.py` | see [the app's guide](../android/README.md) | Show your trainer on the call |

Each starter is one working test. Copy it, then add your own.

## Tools
| Part | Install |
|---|---|
| 1 | Postman; for the command line, Node and `npm install -g newman` |
| 2 | Chrome, and `pip install selenium pytest` |
| 3 | Java and Apache JMeter |
| 4 | Android Studio with an emulator, Appium, and `pip install Appium-Python-Client pytest` |

## Uploading
- The platform runs your file against the correct app first; every check must pass. It then runs it against faulty copies of the app, and your score is the share of faults you catch. Each fault you miss comes with a clue.
- Upload `.json` (the collection, exported as v2.1), `.py` or `.jmx`, up to 50,000 characters.
- In Postman, use the variable `{{baseUrl}}` for the address.
- A collection may upload one file, `sample.txt`, which holds the line `hello drive`. The server uses its own copy wherever your collection chooses a file.
- The server runs your tests without a screen and without the internet.
