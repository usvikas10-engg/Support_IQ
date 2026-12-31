"""Small, reproducible text classifiers; all training runs locally on demo data."""
import hashlib
import sys
import sklearn
from threadpoolctl import threadpool_limits
from .training_data import labeled, training_variants
from .features import features, vectorizers
import json
import os
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "examples.txt"
MODEL_DIR = Path(os.getenv("SUPPORTIQ_MODEL_DIR", ROOT / "models"))
MODEL_FILE = MODEL_DIR / "classifiers-v2.joblib"
METRICS_FILE = MODEL_DIR / "metrics-v2.json"
VERSION = 2
DEPARTMENTS = {"Billing":"Billing Support", "Technical":"Engineering", "Account":"Account Support", "Orders":"Operations", "Feedback":"Product Team", "General":"Customer Care"}
REPLIES = {
    "Billing": "We understand your billing concern. Our billing team will review the transaction and invoice details, and provide an update. Please share your order or invoice reference if available.",
    "Technical": "Thank you for reporting the issue. Our technical team will investigate. Please share the steps to reproduce it, any error message, and your browser or app version.",
    "Account": "Our account support team will help you review this issue. Please use our secure recovery process if access is affected. Never send your password or verification codes.",
    "Orders": "We will check your order and shipping details with our operations team. Please share your order reference and any relevant delivery information.",
    "Feedback": "Thank you for sharing your feedback. We will pass your suggestions to our product team for review and use them to improve the experience.",
    "General": "Thank you for contacting us. Our customer care team will review your inquiry and help you with the appropriate next steps."
}

TARGETS = ("category","priority","sentiment")

def classifier():
    strength = {"alpha":0.25} if "alpha" in LogisticRegression().get_params() else {"C":4}
    return LogisticRegression(max_iter=400, class_weight="balanced", random_state=42, **strength)

def fit(rows, legacy=False, original_count=None):
    texts = [row["text"] for row in rows]
    if legacy:
        # Reproduce the original text-only baseline without touching saved model files.
        vec = TfidfVectorizer(ngram_range=(1,2), sublinear_tf=True, max_features=6000)
        x = vec.fit_transform(texts)
        vectors = [vec]
        matrices = dict.fromkeys(TARGETS,x)
    else:
        vectors = vectorizers()
        matrices = features(vectors,texts,fit=True)
    models = {}
    for key in TARGETS:
        # Shared vocabulary, but use only individually written labels for sentiment.
        # Repetitive tone additions hurt sentiment in four-fold training-only checks.
        count = original_count if key == "sentiment" and original_count else len(rows)
        models[key] = classifier().fit(matrices[key][:count],[r[key] for r in rows[:count]])
    return {"vectors":vectors,"models":models}

def matrices_for(bundle,texts):
    vectors = bundle["vectors"]
    if len(vectors)==1:
        return dict.fromkeys(TARGETS,vectors[0].transform(texts))
    return features(vectors,texts)

def evaluate(bundle,test):
    matrices = matrices_for(bundle,[row["text"] for row in test])
    scores = {}
    for target,model in bundle["models"].items():
        true = [row[target] for row in test]
        pred = model.predict(matrices[target])
        labels = model.classes_.tolist()
        scores[target] = {
            "accuracy": round(float(accuracy_score(true,pred)),4),
            "correct":int((pred == true).sum()),
            "macro_f1":round(float(f1_score(true,pred,average="macro",zero_division=0)),4),
            "labels":labels,
            "matrix":confusion_matrix(true,pred,labels=labels).tolist(),
            "per_class":classification_report(true,pred,output_dict=True,zero_division=0)
        }
    return scores

def fingerprint():
    files = [Path(__file__), ROOT/"features.py", ROOT/"training_data.py", DATA,
             DATA.parent/"scenarios.txt", DATA.parent/"challenge.txt"]
    digest = hashlib.sha256((sklearn.__version__+sys.implementation.cache_tag).encode())
    for path in files:
        digest.update(path.read_bytes())
    return digest.hexdigest()

def train():
    originals = labeled("examples.txt")
    extra = training_variants()
    challenge = labeled("challenge.txt")
    train_rows,holdout = train_test_split(originals,test_size=.25,random_state=42,
                                       stratify=[row["category"] for row in originals])
    def keys(records):
        return {"".join(c for c in r["text"].casefold() if c.isalnum()) for r in records}
    if keys(extra) & keys(originals) or keys(originals+extra) & keys(challenge):
        raise ValueError("A training example duplicates a held-out example.")
    if len(keys(extra))!=len(extra):
        raise ValueError("Duplicate training variants detected.")
    # Keep all generated variants on the training side. Never train on the challenge file.
    with threadpool_limits(limits=1):
        baseline = evaluate(fit(train_rows,legacy=True),holdout)
        revised = evaluate(fit(train_rows+extra,original_count=len(train_rows)),holdout)
        baseline_new = evaluate(fit(originals,legacy=True),challenge)
        deployed = fit(originals+extra,original_count=len(originals))
        deployed_new = evaluate(deployed,challenge)
    key = fingerprint()
    metrics = {
        "version":VERSION,"fingerprint": key,"dataset_size":len(originals+extra),
        "training_size":len(train_rows+extra),"validation_size":len(holdout),
        "generated":len(extra),"originals":len(originals),
        "dataset_type":"Synthetic English support tickets",
        "algorithm":"Word and character TF-IDF, vocabulary indicators and logistic regression",
        "results":revised,"baseline":baseline,
        "challenge":{"size":len(challenge),"baseline":baseline_new,"results":deployed_new}
    }
    MODEL_DIR.mkdir(parents=True,exist_ok=True)
    tmp = MODEL_FILE.with_suffix(".tmp")
    joblib.dump({"version":VERSION,"fingerprint":key,"models":deployed},tmp,compress=3)
    tmp.replace(MODEL_FILE)
    pending = METRICS_FILE.with_suffix(".tmp")
    pending.write_text(json.dumps(metrics,indent=2),encoding="utf-8")
    pending.replace(METRICS_FILE)
    return deployed,metrics

def load_or_train():
    try:
        metrics = json.loads(METRICS_FILE.read_text(encoding="utf-8"))
        if metrics["fingerprint"] == fingerprint():
            saved = joblib.load(MODEL_FILE)
            if saved["version"] == VERSION and saved["fingerprint"] == metrics["fingerprint"]:
                return saved["models"],metrics
    except (OSError, ValueError, KeyError, EOFError, ImportError):
        pass
    print("Training SupportIQ 2 locally and comparing both model versions...",flush=True)
    return train()

def predict(models, description):
    result, confidence = {}, {}
    matrices = matrices_for(models,[description])
    for target, model in models["models"].items():
        scores = model.predict_proba(matrices[target])[0]
        index = int(scores.argmax())
        result[target] = str(model.classes_[index])
        confidence[target] = round(float(scores[index]),4)
    result["department"] = DEPARTMENTS[result["category"]]
    result["confidence"] = confidence
    result["suggested_reply"] = suggested_reply(result["category"], result["priority"], result["sentiment"])
    return result

def suggested_reply(category, priority, sentiment):
    prefix = "We're sorry for the inconvenience. " if sentiment == "Negative" else "Hello! "
    urgent = "We have flagged your ticket for priority review. " if priority == "High" else ""
    return prefix + urgent + REPLIES[category]


if __name__ == "__main__":
    _, metrics = train()
    for run in (metrics,metrics["challenge"]):
        for key in TARGETS:
            print(key,run["baseline"][key]["accuracy"],"->",run["results"][key]["accuracy"])
