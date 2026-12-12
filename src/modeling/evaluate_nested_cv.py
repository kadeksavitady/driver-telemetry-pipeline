from pathlib import Path

import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedKFold,
)
from sklearn.tree import DecisionTreeClassifier

from src.modeling.train_model import (
    FEATURES,
    RANDOM_STATE,
    TARGET,
    load_data,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = PROJECT_ROOT / "reports"

LABELS = ["Aggressive", "Distracted", "Safe"]

PARAM_GRID = {
    "max_depth": [2, 3, 4, 5, 6, 8, None],
    "min_samples_leaf": [1, 10, 30],
}


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    dataframe = load_data()

    # Tidak menggunakan reaction_time.
    selected_features = [
        feature for feature in FEATURES
        if feature != "reaction_time"
    ]

    X = dataframe[selected_features]
    y = dataframe[TARGET]

    outer_cv = StratifiedKFold(
        n_splits=5,
        shuffle=True,
        random_state=RANDOM_STATE,
    )

    inner_cv = StratifiedKFold(
        n_splits=5,
        shuffle=True,
        random_state=43,
    )

    fold_results = []

    oof_predictions = pd.Series(
        index=dataframe.index,
        dtype="object",
    )

    print("=== NESTED 5-FOLD CROSS-VALIDATION ===")

    for fold, (train_idx, test_idx) in enumerate(
        outer_cv.split(X, y),
        start=1,
    ):
        X_train = X.iloc[train_idx]
        X_test = X.iloc[test_idx]

        y_train = y.iloc[train_idx]
        y_test = y.iloc[test_idx]

        search = GridSearchCV(
            estimator=DecisionTreeClassifier(
                random_state=RANDOM_STATE,
            ),
            param_grid=PARAM_GRID,
            scoring="f1_macro",
            cv=inner_cv,
            n_jobs=1,
            refit=True,
        )

        search.fit(X_train, y_train)

        predictions = search.predict(X_test)

        oof_predictions.iloc[test_idx] = predictions

        metrics = {
            "fold": fold,
            "accuracy": accuracy_score(
                y_test, predictions
            ),
            "balanced_accuracy": balanced_accuracy_score(
                y_test, predictions
            ),
            "f1_macro": f1_score(
                y_test,
                predictions,
                average="macro",
            ),
            "best_max_depth": str(
                search.best_params_["max_depth"]
            ),
            "best_min_samples_leaf": (
                search.best_params_["min_samples_leaf"]
            ),
            "tree_depth": search.best_estimator_.get_depth(),
            "leaf_nodes": search.best_estimator_.get_n_leaves(),
        }

        fold_results.append(metrics)

        print(
            f"Fold {fold}: "
            f"F1={metrics['f1_macro']:.4f} | "
            f"Accuracy={metrics['accuracy']:.4f} | "
            f"Best params={search.best_params_}"
        )

    results = pd.DataFrame(fold_results)

    results.to_csv(
        REPORT_DIR / "model_nested_cv_folds.csv",
        index=False,
    )

    summary = pd.DataFrame({
        "metric": ["accuracy", "balanced_accuracy", "f1_macro"],
        "mean": [
            results["accuracy"].mean(),
            results["balanced_accuracy"].mean(),
            results["f1_macro"].mean(),
        ],
        "std": [
            results["accuracy"].std(),
            results["balanced_accuracy"].std(),
            results["f1_macro"].std(),
        ],
    })

    summary.to_csv(
        REPORT_DIR / "model_nested_cv_summary.csv",
        index=False,
    )

    matrix = confusion_matrix(
        y,
        oof_predictions,
        labels=LABELS,
    )

    pd.DataFrame(
        matrix,
        index=LABELS,
        columns=LABELS,
    ).to_csv(
        REPORT_DIR / "model_nested_cv_confusion_matrix.csv"
    )

    print("\n=== RINGKASAN NESTED CV ===")
    print(summary.round(4).to_string(index=False))

    print("\n=== CONFUSION MATRIX ===")
    print(pd.DataFrame(
        matrix,
        index=LABELS,
        columns=LABELS,
    ).to_string())

    print("\nHasil disimpan di folder reports/.")


if __name__ == "__main__":
    main()
