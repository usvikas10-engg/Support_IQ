# SupportIQ

SupportIQ helps support agents triage incoming requests. Three local classifiers suggest a category, priority and sentiment. The agent can change any label, review a suggested reply and track the ticket through resolution.

**React · Tailwind CSS · FastAPI · SQLite · scikit-learn**

[Run locally](#run-locally) · [Try a ticket](#try-a-ticket) · [Model evaluation](#dataset-and-model-evaluation) · [Run tests](#run-automated-tests)

![SupportIQ overview showing 22 fictional tickets, seven days of activity and six support categories](screenshots/dashboard.png)

## Try a ticket

1. Select **New ticket** and choose **Duplicate payment**.
2. Click **Analyze ticket**. The sample message describes an urgent refund request. SupportIQ suggests **Billing**, **High** priority and **Negative** sentiment.
3. Review the labels and reply template. Choose **Save ticket**, mark it **Resolved** and check how the dashboard changes.

![The duplicate payment example with editable labels, model scores and a suggested reply for Billing Support](screenshots/classifier.png)

<details>
<summary><strong>Analytics</strong> · View workload and customer sentiment in dark mode</summary>

In this sample queue, 11 of 22 tickets are resolved and four high-priority requests remain active. The ticket list supports search, filters and CSV export.

![Dark mode analytics showing resolution rate, active requests, priority and sentiment](screenshots/analytics.png)

</details>

<details>
<summary><strong>Model insights</strong> · Compare versions and inspect classification errors</summary>

The priority classifier correctly labeled 34 of 39 synthetic validation tickets. The confusion matrix shows that two low-priority tickets were labeled high. An agent can correct those labels before saving.

![Validation results for category, priority and sentiment with a priority confusion matrix for 39 synthetic tickets](screenshots/model-insights.png)

</details>

All screenshots use fictional demo tickets. The first launch creates 22 tickets in a local database.

## Run locally

Download and extract the repository or clone it. The compiled interface is included, so you can run the app with 64-bit Python and pip. Python 3.12 is a tested option. The first run needs internet access for Python packages. Predictions run locally without API keys.

**Windows** — Open the project folder and double-click `START_SUPPORTIQ_LOCAL.bat`. Leave the terminal open while you use the app. The launcher stores dependencies in `.supportiq-local/`.

**Terminal** — From the project root, use the same launcher on Windows, Linux or macOS.

```sh
python -I -S supportiq_local.py
```

Use `python3` if needed. Open the URL printed in the terminal, usually http://127.0.0.1:8000. Press **Ctrl+C** to stop the server.

## How it works

```mermaid
flowchart LR
    UI[React interface] <-->|JSON| API[FastAPI]
    API --> F[Word and character features]
    F --> M[Three logistic regression models]
    M -->|Labels and scores| API
    API <-->|Reviewed tickets| DB[(SQLite)]
```

The server stores tickets in `backend/data/supportiq.sqlite3` and caches the trained models under `backend/models/`. Both are generated locally and excluded from version control. The app binds to the local computer and has no user authentication. Use fictional data for demos and keep the server private.

### API routes

Interactive API documentation is available at **http://127.0.0.1:8000/docs** (use the actual local port if different).

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Service and ML readiness |
| POST | /api/predict | Analyze title and description |
| POST | /api/tickets | Classify and save a new ticket |
| GET | /api/tickets | List stored tickets |
| GET | /api/tickets/{id} | Retrieve a specific ticket |
| PATCH | /api/tickets/{id} | Update labels or lifecycle status |
| GET | /api/dashboard | Aggregate dashboard and analytics data |
| GET | /api/model | Model training and held-out metrics |

## Dataset and model evaluation

All examples are synthetic English support messages. The 156 originals cover Billing, Technical, Account, Orders, Feedback and General. The generator varies 180 additional training scenarios by greeting, context, word choice, and tone to create 2,160 training variants in memory. Those variants are correlated and should never be counted as independently collected tickets.

The updated pipeline combines word and character TF-IDF with domain vocabulary counts and three logistic regression classifiers. Vocabulary signals are weighted features, so they can be misleading on negations and messages involving multiple issues. Predictions are editable. The first run caches models under backend/models. A change to a training file or the library version triggers retraining. The existing ticket database is never used as training data.

### Evaluation sets

- **Original** reproduces the original 117/39 category-stratified split, seed 42. The v1 baseline uses the original 117 examples. Version 2 fits its vocabulary, category and priority models with 117 originals plus 2,160 generated variants. The same 39 tickets score both versions.
- **Extra** uses 72 separately written synthetic cases that never enter training. The v1 baseline uses all 156 originals. The deployed v2 classifiers have access to the 156 originals and the training-only variants.
- **Sentiment** uses only the individually written labels with the shared v2 feature vocabulary. In development, repeated tone phrases reduced accuracy. Four-fold checks on the 117 original training examples favoured excluding generated sentiment labels.
- **Limitations** — Both comparisons were inspected during development. The extra cases are from the same authoring process and both sets are small. The scores describe only these synthetic examples. Similar vocabulary can make classification easier. Model scores are uncalibrated. Human review remains important.

| Task | v1 original | v2 original | v1 extra | v2 extra |
|---|---:|---:|---:|---:|
| Category | 27/39 | 38/39 | 45/72 | 62/72 |
| Priority | 23/39 | 34/39 | 54/72 | 56/72 |
| Sentiment | 31/39 | 35/39 | 56/72 | 56/72 |

These counts were reproduced with Python 3.12 and scikit-learn 1.8.0. The dashboard computes the metrics on the installed version. Results may differ. The confusion matrix counts examples by actual label (row) and predicted label (column). Macro F1 gives each class equal weight.

## Edit the frontend

To change the React source, install Node.js with npm and use two terminals. In the first, from the project root, start the backend.

```powershell
python -I -S .\supportiq_local.py
```

In the second terminal, run these commands.

```powershell
cd frontend
npm ci
npm run dev
```

Open the Vite address printed in that terminal, normally http://127.0.0.1:5173. Vite proxies API calls to port 8000. If the backend starts on a different port, adjust the proxy in `frontend/vite.config.js`. After editing, stop the dev server and run `npm run build` from the frontend directory to refresh the bundled application. Start the normal launcher again.

## Run automated tests

From the project root with the same Python interpreter used to start the app, run the test suite.

```powershell
python -I -S .\supportiq_local.py --test
```

The tests use a temporary database and temporary model directory. They do not modify your tickets. The optional browser smoke test requires installing Playwright and a compatible Chromium locally.

