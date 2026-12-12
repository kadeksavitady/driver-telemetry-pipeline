from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.tree import DecisionTreeClassifier

from src.modeling.train_model import (
    FEATURES,
    TARGET,
    build_models,
    load_data,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = PROJECT_ROOT / "reports"

RANDOM_STATE = 42

SCORING = {
    "accuracy": "accuracy",
    "balanced_accuracy": "balanced_accuracy",
    "precision_macro": "precision_macro",
    "recall_macro": "recall_macro",
    "f1_macro": "f1_macro",
}


def run_cross_validation(X, y, model, cv):
    """Menjalankan cross-validation dan merangkum hasilnya."""

    scores = cross_validate(
        model,
        X,
        y,
        cv=cv,
        scoring=SCORING,
        return_train_score=True,
        n_jobs=1,
    )

    result = {}

    for metric in SCORING:
        result[f"train_{metric}_mean"] = np.mean(
            scores[f"train_{metric}"]
        )
        result[f"test_{metric}_mean"] = np.mean(
            scores[f"test_{metric}"]
        )
        result[f"test_{metric}_std"] = np.std(
            scores[f"test_{metric}"]
        )

    return result


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    dataframe = load_data()

    X = dataframe[FEATURES]
    y = dataframe[TARGET]

    cv = StratifiedKFold(
        n_splits=5,
        shuffle=True,
        random_state=RANDOM_STATE,
    )

    # 1. Membandingkan seluruh kandidat model.
    print("=== 5-FOLD CROSS-VALIDATION ===")

    model_results = []

    for model_name, model in build_models().items():
        print(f"Mengevaluasi {model_name}...")

        metrics = run_cross_validation(X, y, model, cv)

        model_results.append({
            "model": model_name,
            **metrics,
        })

    model_comparison = pd.DataFrame(model_results)

    model_comparison.to_csv(
        REPORT_DIR / "model_cross_validation.csv",
        index=False,
    )

    print("\n=== HASIL CROSS-VALIDATION ===")
    print(model_comparison.round(4).to_string(index=False))

    # 2. Menguji ketergantungan Decision Tree pada reaction_time.
    print("\n=== FEATURE ABLATION: DECISION TREE ===")

    feature_scenarios = {
        "All features": FEATURES,
        "Without reaction_time": [
            feature for feature in FEATURES
            if feature != "reaction_time"
        ],
        "reaction_time only": ["reaction_time"],
    }

    ablation_results = []

    for scenario, selected_features in feature_scenarios.items():
        print(f"Menguji: {scenario}")

        model = DecisionTreeClassifier(
            random_state=RANDOM_STATE,
        )

        metrics = run_cross_validation(
            dataframe[selected_features],
            y,
            model,
            cv,
        )

        ablation_results.append({
            "scenario": scenario,
            "feature_count": len(selected_features),
            **metrics,
        })

    ablation_comparison = pd.DataFrame(ablation_results)

    ablation_comparison.to_csv(
        REPORT_DIR / "model_feature_ablation.csv",
        index=False,
    )

    print("\n=== HASIL FEATURE ABLATION ===")
    print(ablation_comparison.round(4).to_string(index=False))

    print("\nHasil evaluasi berhasil disimpan:")
    print("- reports/model_cross_validation.csv")
    print("- reports/model_feature_ablation.csv")


if __name__ == "__main__":
    main()
