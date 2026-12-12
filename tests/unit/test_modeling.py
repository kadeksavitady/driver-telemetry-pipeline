import pandas as pd
from sklearn.model_selection import StratifiedKFold
from sklearn.tree import DecisionTreeClassifier

from src.modeling import plot_model_results
from src.modeling.evaluate_cv import run_cross_validation
from src.modeling.train_model import (
    build_models,
    evaluate_model,
)


def sample_model_data():
    dataframe = pd.DataFrame({
        "feature_a": [
            1, 2, 3, 4, 5, 6,
            11, 12, 13, 14, 15, 16,
            21, 22, 23, 24, 25, 26,
        ],
        "feature_b": [
            2, 3, 2, 4, 3, 4,
            12, 13, 12, 14, 13, 14,
            22, 23, 22, 24, 23, 24,
        ],
        "behavior_label": [
            "Safe", "Safe", "Safe",
            "Safe", "Safe", "Safe",
            "Aggressive", "Aggressive", "Aggressive",
            "Aggressive", "Aggressive", "Aggressive",
            "Distracted", "Distracted", "Distracted",
            "Distracted", "Distracted", "Distracted",
        ],
    })

    return dataframe


def test_build_models_returns_three_candidates():
    models = build_models()

    assert set(models.keys()) == {
        "Logistic Regression",
        "Decision Tree",
        "Random Forest",
    }


def test_evaluate_model_returns_valid_metrics():
    dataframe = sample_model_data()

    X = dataframe[["feature_a", "feature_b"]]
    y = dataframe["behavior_label"]

    model = DecisionTreeClassifier(random_state=42)
    model.fit(X, y)

    metrics, predictions = evaluate_model(
        model,
        X,
        y,
    )

    assert metrics["accuracy"] == 1.0
    assert metrics["f1_macro"] == 1.0
    assert metrics["balanced_accuracy"] == 1.0
    assert len(predictions) == len(y)


def test_run_cross_validation_returns_valid_scores():
    dataframe = sample_model_data()

    X = dataframe[["feature_a", "feature_b"]]
    y = dataframe["behavior_label"]

    model = DecisionTreeClassifier(random_state=42)

    cv = StratifiedKFold(
        n_splits=3,
        shuffle=True,
        random_state=42,
    )

    result = run_cross_validation(
        X,
        y,
        model,
        cv,
    )

    assert "test_f1_macro_mean" in result
    assert "test_f1_macro_std" in result
    assert "train_f1_macro_mean" in result

    assert 0 <= result["test_f1_macro_mean"] <= 1
    assert result["test_f1_macro_std"] >= 0


def test_plot_feature_importance_creates_image(
    tmp_path,
    monkeypatch,
):
    report_dir = tmp_path / "reports"
    figure_dir = tmp_path / "figures"

    report_dir.mkdir()
    figure_dir.mkdir()

    importance = pd.DataFrame({
        "feature": [
            "brake_pressure",
            "accel_x",
            "throttle",
        ],
        "importance": [
            0.4,
            0.35,
            0.25,
        ],
    })

    importance.to_csv(
        report_dir / "model_final_feature_importance.csv",
        index=False,
    )

    monkeypatch.setattr(
        plot_model_results,
        "REPORT_DIR",
        report_dir,
    )

    monkeypatch.setattr(
        plot_model_results,
        "FIGURE_DIR",
        figure_dir,
    )

    plot_model_results.plot_feature_importance()

    output = figure_dir / "model_final_feature_importance.png"

    assert output.is_file()
    assert output.stat().st_size > 0
