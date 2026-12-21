"""Evaluation cohorts and development slices for OVERRULING and HEADLINES.

Upstream draws the OVERRULING test split with train_test_split(test_size=.4) and no seed; here the same call
gets seed=0 so the 960-row cohort is fixed. HEADLINES uses the first 1,000 rows of the test split, as upstream
inference_cascade does. Development slices come only from the training portions, so they never overlap a cohort.
"""
import hashlib
import os

import datasets
import pandas as pd

DATA_DIR = "../../cache/datasets/hf-abc-cascade"
FILES = {
    "overruling.csv": "17a083b8375d7a800b8da7577b269b5517a3503af80d22ded489db1d5113742a",
    "headlines-train.parquet": "18b5692cfe73996c955c3eb37d817b77f1edb76374976750ecd3f3071b36d033",
    "headlines-test.parquet": "bd12846a29dcd91cf29350d6ffe68cc18b0a6201dbec75a54da832d97f40bbcb",
}
SPLIT_SEED = 0
DEV_SEED = 20261209
LABEL_REGEX = {"overruling": r"Answer:\s*(\b[01]\b)", "headlines": r"Answer:\s*(\b(?:Negative|Positive|Neutral)\b)"}


def data_dir():
    return os.environ.get("ABC_DATA_DIR", DATA_DIR)


def verify_files():
    bad = []
    for name, digest in FILES.items():
        path = os.path.join(data_dir(), name)
        with open(path, "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != digest:
                bad.append(name)
    return bad


def _rows(df, text_col, label_col, prefix):
    return [{"id": f"{prefix}-{i}", "text": str(t), "label": str(lab)}
            for i, t, lab in zip(df["_row"], df[text_col], df[label_col])]


def overruling():
    df = pd.read_csv(os.path.join(data_dir(), "overruling.csv"))
    df["_row"] = range(len(df))
    split = datasets.Dataset.from_pandas(df, preserve_index=False).train_test_split(test_size=.4, seed=SPLIT_SEED)
    return split["train"].to_pandas(), split["test"].to_pandas()


def headlines():
    out = []
    for s in ("train", "test"):
        df = pd.read_parquet(os.path.join(data_dir(), f"headlines-{s}.parquet"))
        df["_row"] = range(len(df))
        out.append(df)
    return out[0], out[1]


def cohort(task):
    """The evaluation cohort: OVERRULING seeded test split (960 rows), HEADLINES test rows 0 to 999."""
    if task == "overruling":
        return _rows(overruling()[1], "sentence1", "label", "ovr-test")
    if task == "headlines":
        return _rows(headlines()[1].iloc[:1000], "Headlines", "sentiment_label", "hl-test")
    raise ValueError(task)


def dev_slice(task, n=40):
    """n rows from the training portion, drawn with DEV_SEED; disjoint from the cohort by construction."""
    if task == "overruling":
        train = overruling()[0]
        return _rows(train.sample(n=n, random_state=DEV_SEED), "sentence1", "label", "ovr-train")
    if task == "headlines":
        train = headlines()[0]
        return _rows(train.sample(n=n, random_state=DEV_SEED), "Headlines", "sentiment_label", "hl-train")
    raise ValueError(task)
