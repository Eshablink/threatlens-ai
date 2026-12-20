# ThreatLens AI · v1.1

Interactive security intelligence portfolio project: defensive detection rules, browser-side Isolation Forest inference, a searchable event explorer, and transparent model evaluation.

**[Live public demo](https://eshablink.github.io/threatlens-ai/)** · [Backup demo](https://threatlens-ai-esha.lavishrat32.chatgpt.site) · No signup, API key, database, or server wake-up. Use the preloaded sample; click an event to investigate or open Model lab to inspect validation-selected results.

**[Watch the 75-second demo video (MP4)](https://eshablink.github.io/threatlens-ai/demo.mp4)** — captioned recording of the live app.

## Screenshots

![Overview](docs/screenshots/overview.jpg)

![Event explorer](docs/screenshots/event-explorer.jpg)

![Model lab](docs/screenshots/model-lab.jpg)

## Run locally

```bash
npm ci
npm test
npm run dev
```

Or run `npm run build` to generate the static `dist/` directory. The UI is React + TypeScript; no API key or backend is required. The public demo is deployed on GitHub Pages. The included GitHub Actions workflow tests and deploys the project from `main`; for a fork, enable GitHub Actions as the Pages source in Settings → Pages.

## Architecture

```mermaid
flowchart LR
  A[Synthetic generator] --> B[Benign training]
  A --> C[Validation]
  A --> D[Independent labeled test]
  B --> E[Isolation Forest and z-score]
  E --> F[Calibrate thresholds]
  C --> F
  F --> G[Export model parameters]
  G --> H[TypeScript browser inference]
  D --> H
  H --> I[React dashboard and investigator]
```

The portable inference implementation uses the same expected path length correction as scikit-learn. Tests compare every holdout score for both models with Python references, verify both confusion matrices, validate CSV input, and test evidence-grounded alert explanations. The dashboard uses no remote API once its static assets have loaded. No source file requires a runtime server or API key; Python is used offline to train/evaluate, and the Vite development server is optional.

## Reproducibility

```bash
python -m venv .venv
# Activate the virtual environment for your platform.
pip install -r requirements.txt
python ml/train.py
npm test
```

Dataset: 1,400 benign training windows (seed 42); 420 validation windows (350 normal, 70 injected anomalies, seed 43); and 840 independent test windows (700 normal, 140 injected anomalies, seed 44) across four simulated hosts over seven days. The injected prevalence of 16.7% is deliberate, not an estimate of production anomaly prevalence. Model and baseline thresholds maximize validation F1 only. The test set is not used for threshold selection.

| Model | Test precision | Test recall | Test F1 | ROC-AUC | Validation-selected threshold |
|---|---:|---:|---:|---:|---:|
| Isolation Forest | 68.87% | 52.14% | 59.35% | 0.8701 | 0.616990 |
| Max absolute z-score | 100.00% | 92.14% | 95.91% | 0.9972 | 4.310316 |

Isolation Forest confusion matrix: TN 667, FP 33, FN 67, TP 73. Baseline: TN 700, FP 0, FN 11, TP 129. The simple statistical baseline performs better on deliberately extreme synthetic features. This illustrates why comparison is necessary and does not prove real-world superiority. The UI slider is exploratory and does not redefine the reported model.

## External benchmark (not yet measured)

The [KDD Cup 1999 UCI dataset](https://archive.ics.uci.edu/dataset/130/kdd) is a historical network intrusion benchmark, not production traffic. Citation: Stolfo et al. (1999), DOI 10.24432/C51C7N, CC BY 4.0. Download attempts were unsuccessful in the development environment (404 and 403). No public dataset result is claimed.

Once the genuine labeled 10% CSV/GZIP is obtained, run:

```bash
python ml/benchmark_kdd.py /path/to/kddcup.data_10_percent.gz
```

The offline runner uses the 38 numeric connection features (log1p), removes duplicate model vectors and conflicting labels before splitting, trains on benign training records only and independently calibrates both thresholds on validation. It writes provenance, SHA-256 and measured test metrics. It is a separate experiment, not a direct application of the five-feature synthetic model.

## Defensive analytics

Rules for repeated authentication failures (candidate MITRE ATT&CK T1110), unusual port diversity (candidate T1046), unusual transfers and off-hours failed logins. These are contextual indicators, not confirmed attacks. The investigation drawer uses deterministic evidence and defensive guidance, not a live LLM. No automatic blocking, external scanning, or real-world exploitation.

## Data import

Upload a plain CSV with these exact headers (unquoted, no embedded commas):

`id,timestamp,source,host,failed_logins,unique_ports,requests,bytes_kb,off_hours`

Use valid ISO timestamps, nonnegative numeric features, and 0/1 for off_hours. Input remains local to the browser. Imported data has no known labels and is not used to compute benchmark performance. Includes a template download.

## Limitations & future work

Synthetic aggregates do not model full production log distributions; no raw log parser, live SOC integration, persistent cases, or generative LLM. The optional FastAPI service is deferred to a later version. No hosted database or paid dependencies. Review status is local session state, not a durable incident-management system.

Project contributor: Esha Dabbara. Educational portfolio demo.
