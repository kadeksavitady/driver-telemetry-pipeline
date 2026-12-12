from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_validate

from src.modeling.train_model import (
    FEATURES,
    RANDOM_STATE,
    TARGET,
    build_models,
    load_data,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = PROJECT_ROOT / "reports"


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    dataframe = load_data()

    selected_features = [
        feature for feature in FEATURES
        if feature != "reaction_time"
    ]

    X = dataframe[selected_features]
    y = dataframe[TARGET]

    cv = StratifiedKFold(
        n_splits=5,
        shuffle=True,
        random_state=RANDOM_STATE,
    )

    scoring = [
        "accuracy",
        "balanced_accuracy",
        "precision_macro",
        "recall_macro",
        "f1_macro",
    ]

    results = []

    print("=== MODEL COMPARISON WITHOUT REACTION_TIME ===")
    print(f"Features: {len(selected_features)}")
    print(f"Observations: {len(dataframe):,}")

    for name, model in build_models().items():
        print(f"\nEvaluating {name}...")

        scores = cross_validate(
            model,
            X,
            y,
            cv=cv,
            scoring=scoring,
            return_train_score=True,
            n_jobs=1,
        )

        results.append({
            "model": name,
            "train_f1_mean": scores["train_f1_macro"].mean(),
            "test_accuracy_mean": scores["test_accuracy"].mean(),
            "test_f1_mean": scores["test_f1_macro"].mean(),
            "test_f1_std": scores["test_f1_macro"].std(),
            "test_balanced_accuracy_mean": (
                scores["test_balanced_accuracy"].mean()
            ),
        })

    result_df = pd.DataFrame(results)

    result_df = result_df.sort_values(
        "test_f1_mean",
        ascending=False,
    )

    result_df.to_csv(
        REPORT_DIR / "model_comparison_without_reaction_time.csv",
        index=False,
    )

    print("\n=== HASIL PERBANDINGAN ===")
    print(result_df.round(4).to_string(index=False))

    print("\nHasil disimpan di:")
    print("reports/model_comparison_without_reaction_time.csv")


if __name__ == "__main__":
    main()
