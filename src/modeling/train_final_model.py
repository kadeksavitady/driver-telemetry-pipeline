import json
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold

from src.modeling.train_model import (
    RANDOM_STATE,
    TARGET,
    load_data,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORT_DIR = PROJECT_ROOT / "reports"
FIGURE_DIR = REPORT_DIR / "figures"
MODEL_DIR = PROJECT_ROOT / "models"

LABELS = ["Aggressive", "Distracted", "Safe"]

FEATURES = [
    "speed_kmph",
    "accel_x",
    "accel_y",
    "brake_pressure",
    "steering_angle",
    "throttle",
    "lane_deviation",
    "headway_distance",
]


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    dataframe = load_data()

    X = dataframe[FEATURES]
    y = dataframe[TARGET]

    if X.isna().any().any():
        raise ValueError("Fitur memiliki missing value.")

    if y.isna().any():
        raise ValueError("Target memiliki missing value.")

    base_model = RandomForestClassifier(
        n_estimators=300,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )

    cv = StratifiedKFold(
        n_splits=5,
        shuffle=True,
        random_state=RANDOM_STATE,
    )

    # 1. Out-of-fold evaluation
    print("=== FINAL MODEL EVALUATION ===")

    oof_predictions = np.empty(len(y), dtype=object)
    fold_results = []

    for fold, (train_idx, test_idx) in enumerate(
        cv.split(X, y),
        start=1,
    ):
        model = clone(base_model)

        model.fit(
            X.iloc[train_idx],
            y.iloc[train_idx],
        )

        predictions = model.predict(X.iloc[test_idx])

        oof_predictions[test_idx] = predictions

        fold_f1 = f1_score(
            y.iloc[test_idx],
            predictions,
            average="macro",
        )

        fold_accuracy = accuracy_score(
            y.iloc[test_idx],
            predictions,
        )

        fold_results.append({
            "fold": fold,
            "accuracy": fold_accuracy,
            "f1_macro": fold_f1,
        })

        print(
            f"Fold {fold}: "
            f"Accuracy={fold_accuracy:.4f} | "
            f"F1 Macro={fold_f1:.4f}"
        )

    fold_df = pd.DataFrame(fold_results)

    fold_df.to_csv(
        REPORT_DIR / "model_final_cv_folds.csv",
        index=False,
    )

    # 2. Aggregate out-of-fold evaluation
    summary = {
        "accuracy": accuracy_score(y, oof_predictions),
        "balanced_accuracy": balanced_accuracy_score(
            y, oof_predictions
        ),
        "precision_macro": precision_score(
            y, oof_predictions, average="macro"
        ),
        "recall_macro": recall_score(
            y, oof_predictions, average="macro"
        ),
        "f1_macro": f1_score(
            y, oof_predictions, average="macro"
        ),
    }

    pd.DataFrame([summary]).to_csv(
        REPORT_DIR / "model_final_cv_summary.csv",
        index=False,
    )

    # 3. Classification report
    report = classification_report(
        y,
        oof_predictions,
        labels=LABELS,
        output_dict=True,
        zero_division=0,
    )

    pd.DataFrame(report).transpose().to_csv(
        REPORT_DIR / "model_final_classification_report.csv"
    )

    # 4. Confusion matrix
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
        REPORT_DIR / "model_final_confusion_matrix.csv"
    )

    fig, ax = plt.subplots(figsize=(7, 6))

    image = ax.imshow(matrix)

    ax.set_xticks(range(len(LABELS)))
    ax.set_yticks(range(len(LABELS)))
    ax.set_xticklabels(LABELS)
    ax.set_yticklabels(LABELS)

    ax.set_xlabel("Predicted Label")
    ax.set_ylabel("Actual Label")
    ax.set_title("Random Forest - Out-of-Fold Confusion Matrix")

    for row in range(len(LABELS)):
        for column in range(len(LABELS)):
            ax.text(
                column,
                row,
                str(matrix[row, column]),
                ha="center",
                va="center",
            )

    fig.colorbar(image, ax=ax)
    fig.tight_layout()

    fig.savefig(
        FIGURE_DIR / "model_final_confusion_matrix.png",
        dpi=150,
    )

    plt.close(fig)

    # 5. Train final model using all observations
    print("\nMelatih model final dengan seluruh data...")

    base_model.fit(X, y)

    joblib.dump(
        base_model,
        MODEL_DIR / "driver_behavior_classifier.joblib",
    )

    # 6. Feature importance
    importance = pd.DataFrame({
        "feature": FEATURES,
        "importance": base_model.feature_importances_,
    }).sort_values(
        "importance",
        ascending=False,
    )

    importance.to_csv(
        REPORT_DIR / "model_final_feature_importance.csv",
        index=False,
    )

    # 7. Model metadata
    metadata = {
        "model_name": "Random Forest",
        "target": TARGET,
        "features": FEATURES,
        "excluded_features": [
            "reaction_time",
            "phone_usage",
            "speed_category",
            "time_headway_sec",
            "total_g_force",
        ],
        "n_estimators": 300,
        "random_state": RANDOM_STATE,
        "training_observations": len(dataframe),
        "evaluation_method": "Stratified 5-Fold Out-of-Fold Evaluation",
        "evaluation_metrics": {
            key: float(value)
            for key, value in summary.items()
        },
    }

    with open(
        MODEL_DIR / "model_metadata.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(metadata, file, indent=4)

    print("\n=== HASIL EVALUASI FINAL ===")
    print(pd.DataFrame([summary]).round(4).to_string(index=False))

    print("\n=== FEATURE IMPORTANCE ===")
    print(importance.to_string(index=False))

    print("\nModel final tersimpan:")
    print("models/driver_behavior_classifier.joblib")
    print("models/model_metadata.json")


if __name__ == "__main__":
    main()
