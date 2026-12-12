import json
from pathlib import Path

import duckdb
import joblib
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DB_PATH = PROJECT_ROOT / "warehouse" / "driver_telemetry.duckdb"
REPORT_DIR = PROJECT_ROOT / "reports"
MODEL_DIR = PROJECT_ROOT / "models"
FIGURE_DIR = REPORT_DIR / "figures"

TARGET = "behavior_label"

FEATURES = [
    "speed_kmph",
    "accel_x",
    "accel_y",
    "brake_pressure",
    "steering_angle",
    "throttle",
    "lane_deviation",
    "headway_distance",
    "reaction_time",
]

LABEL_ORDER = ["Safe", "Aggressive", "Distracted"]

RANDOM_STATE = 42


def load_data() -> pd.DataFrame:
    """Mengambil data modeling dari DuckDB."""

    connection = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        query = """
            SELECT
                f.speed_kmph,
                f.accel_x,
                f.accel_y,
                f.brake_pressure,
                f.steering_angle,
                f.throttle,
                f.lane_deviation,
                f.headway_distance,
                f.reaction_time,
                b.behavior_label
            FROM fact_driving_observation f
            JOIN dim_behavior b
                ON f.behavior_key = b.behavior_key
        """

        dataframe = connection.execute(query).fetchdf()
    finally:
        connection.close()

    return dataframe


def build_models() -> dict:
    """Membuat tiga kandidat model klasifikasi."""

    return {
        "Logistic Regression": Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(
                max_iter=2000,
                random_state=RANDOM_STATE,
            )),
        ]),

        "Decision Tree": DecisionTreeClassifier(
            random_state=RANDOM_STATE,
        ),

        "Random Forest": RandomForestClassifier(
            n_estimators=300,
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
    }


def evaluate_model(
    model,
    X_test: pd.DataFrame,
    y_test: pd.Series,
) -> tuple[dict, pd.Series]:
    """Menghitung metrik evaluasi model."""

    predictions = model.predict(X_test)

    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test,
        predictions,
        average="macro",
        zero_division=0,
    )

    metrics = {
        "accuracy": accuracy_score(y_test, predictions),
        "balanced_accuracy": balanced_accuracy_score(
            y_test, predictions
        ),
        "precision_macro": precision,
        "recall_macro": recall,
        "f1_macro": f1,
    }

    return metrics, predictions


def save_feature_importance(
    trained_models: dict,
) -> None:
    """Menyimpan feature importance kandidat model."""

    rows = []

    for model_name, fitted_model in trained_models.items():
        if isinstance(fitted_model, Pipeline):
            estimator = fitted_model.named_steps["classifier"]
        else:
            estimator = fitted_model

        if hasattr(estimator, "feature_importances_"):
            importances = estimator.feature_importances_

        elif hasattr(estimator, "coef_"):
            importances = abs(estimator.coef_).mean(axis=0)

        else:
            continue

        for feature, importance in zip(FEATURES, importances):
            rows.append({
                "model": model_name,
                "feature": feature,
                "importance": float(importance),
            })

    importance_df = pd.DataFrame(rows)

    importance_df.to_csv(
        REPORT_DIR / "model_feature_importance.csv",
        index=False,
    )


def save_best_model(
    best_name: str,
    best_model,
    y_test: pd.Series,
    predictions: pd.Series,
    best_metrics: dict,
) -> None:
    """Menyimpan model terpilih dan hasil evaluasi."""

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        best_model,
        MODEL_DIR / "driver_behavior_classifier.joblib",
    )

    report = classification_report(
        y_test,
        predictions,
        labels=LABEL_ORDER,
        target_names=LABEL_ORDER,
        output_dict=True,
        zero_division=0,
    )

    pd.DataFrame(report).transpose().to_csv(
        REPORT_DIR / "model_classification_report.csv"
    )

    matrix = confusion_matrix(
        y_test,
        predictions,
        labels=LABEL_ORDER,
    )

    pd.DataFrame(
        matrix,
        index=LABEL_ORDER,
        columns=LABEL_ORDER,
    ).to_csv(
        REPORT_DIR / "model_confusion_matrix.csv"
    )

    fig, ax = plt.subplots(figsize=(7, 6))

    image = ax.imshow(matrix)

    ax.set_xticks(range(len(LABEL_ORDER)))
    ax.set_yticks(range(len(LABEL_ORDER)))
    ax.set_xticklabels(LABEL_ORDER)
    ax.set_yticklabels(LABEL_ORDER)

    ax.set_xlabel("Predicted Label")
    ax.set_ylabel("Actual Label")
    ax.set_title(f"Confusion Matrix - {best_name}")

    for row in range(len(LABEL_ORDER)):
        for column in range(len(LABEL_ORDER)):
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
        FIGURE_DIR / "model_confusion_matrix.png",
        dpi=150,
    )

    plt.close(fig)

    metadata = {
        "model_name": best_name,
        "target": TARGET,
        "features": FEATURES,
        "random_state": RANDOM_STATE,
        "test_size": 0.20,
        "metrics": {
            key: float(value)
            for key, value in best_metrics.items()
        },
    }

    with open(
        MODEL_DIR / "model_metadata.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(metadata, file, indent=4)


def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    print("=== DRIVER BEHAVIOR MODELING ===")

    dataframe = load_data()

    print(f"Total observasi: {len(dataframe):,}")

    if dataframe.empty:
        raise ValueError("Dataset modeling kosong.")

    X = dataframe[FEATURES]
    y = dataframe[TARGET]

    if X.isna().any().any():
        raise ValueError("Ditemukan missing value pada fitur.")

    if not set(y.unique()).issubset(LABEL_ORDER):
        raise ValueError("Ditemukan label target tidak dikenal.")

    print("\nDistribusi target:")
    print(y.value_counts().to_string())

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    print(f"\nData training: {len(X_train):,}")
    print(f"Data testing : {len(X_test):,}")

    models = build_models()

    trained_models = {}
    results = {}
    predictions_by_model = {}

    for name, model in models.items():
        print(f"\nMelatih {name}...")

        model.fit(X_train, y_train)

        metrics, predictions = evaluate_model(
            model,
            X_test,
            y_test,
        )

        trained_models[name] = model
        results[name] = metrics
        predictions_by_model[name] = predictions

        print(f"Accuracy : {metrics['accuracy']:.4f}")
        print(f"F1 Macro : {metrics['f1_macro']:.4f}")

    comparison = (
        pd.DataFrame(results).transpose()
        .sort_values("f1_macro", ascending=False)
    )

    comparison.to_csv(
        REPORT_DIR / "model_comparison.csv"
    )

    best_name = comparison.index[0]
    best_model = trained_models[best_name]
    best_metrics = results[best_name]
    best_predictions = predictions_by_model[best_name]

    save_feature_importance(trained_models)

    save_best_model(
        best_name,
        best_model,
        y_test,
        best_predictions,
        best_metrics,
    )

    print("\n=== PERBANDINGAN MODEL ===")
    print(comparison.round(4).to_string())

    print(f"\nModel terbaik berdasarkan F1 Macro: {best_name}")

    print("\nModel dan laporan evaluasi berhasil disimpan.")


if __name__ == "__main__":
    main()
