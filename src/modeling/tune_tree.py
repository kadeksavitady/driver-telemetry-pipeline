from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.tree import DecisionTreeClassifier

from src.modeling.train_model import (
    FEATURES,
    RANDOM_STATE,
    TARGET,
    load_data,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = PROJECT_ROOT / "reports"

DEPTH_OPTIONS = [2, 3, 4, 5, 6, 8, None]
LEAF_OPTIONS = [1, 10, 30]


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    dataframe = load_data()

    # Mengeluarkan reaction_time dari fitur.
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

    results = []

    print("=== DECISION TREE PRUNING EXPERIMENT ===")

    for depth in DEPTH_OPTIONS:
        for leaf in LEAF_OPTIONS:

            model = DecisionTreeClassifier(
                max_depth=depth,
                min_samples_leaf=leaf,
                random_state=RANDOM_STATE,
            )

            scores = cross_validate(
                model,
                X,
                y,
                cv=cv,
                scoring="f1_macro",
                return_train_score=True,
                return_estimator=True,
                n_jobs=1,
            )

            estimators = scores["estimator"]

            results.append({
                "max_depth": (
                    "unlimited" if depth is None else depth
                ),
                "min_samples_leaf": leaf,
                "train_f1_mean": scores["train_score"].mean(),
                "cv_f1_mean": scores["test_score"].mean(),
                "cv_f1_std": scores["test_score"].std(),
                "mean_tree_depth": sum(
                    estimator.get_depth()
                    for estimator in estimators
                ) / len(estimators),
                "mean_leaf_nodes": sum(
                    estimator.get_n_leaves()
                    for estimator in estimators
                ) / len(estimators),
            })

            print(
                f"Depth={depth}, leaf={leaf}, "
                f"CV F1={scores['test_score'].mean():.4f}"
            )

    result_df = pd.DataFrame(results)

    result_df = result_df.sort_values(
        ["cv_f1_mean", "mean_tree_depth"],
        ascending=[False, True],
    )

    result_df.to_csv(
        REPORT_DIR / "model_tree_tuning.csv",
        index=False,
    )

    print("\n=== HASIL PERBANDINGAN ===")
    print(result_df.round(4).to_string(index=False))

    print("\nHasil disimpan di reports/model_tree_tuning.csv")


if __name__ == "__main__":
    main()
