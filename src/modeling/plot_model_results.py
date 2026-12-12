from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORT_DIR = PROJECT_ROOT / "reports"
FIGURE_DIR = REPORT_DIR / "figures"


def plot_feature_importance():
    input_path = REPORT_DIR / "model_final_feature_importance.csv"

    if not input_path.is_file():
        raise FileNotFoundError(
            f"File tidak ditemukan: {input_path}"
        )

    dataframe = pd.read_csv(input_path)

    required_columns = {"feature", "importance"}

    if not required_columns.issubset(dataframe.columns):
        raise ValueError("Struktur CSV feature importance tidak sesuai.")

    dataframe = dataframe.sort_values(
        "importance",
        ascending=True,
    )

    percentages = dataframe["importance"] * 100

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.barh(
        dataframe["feature"],
        percentages,
    )

    ax.bar_label(
        bars,
        fmt="%.2f%%",
        padding=4,
    )

    ax.set_title(
        "Feature Importance - Final Random Forest Model",
        fontsize=13,
    )
    ax.set_xlabel("Importance (%)")
    ax.set_ylabel("Features")
    ax.set_xlim(0, max(percentages) * 1.18)
    ax.grid(axis="x", alpha=0.25)

    fig.tight_layout()

    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    output_path = (
        FIGURE_DIR / "model_final_feature_importance.png"
    )

    fig.savefig(output_path, dpi=200)
    plt.close(fig)

    print("Feature importance visualization berhasil dibuat.")
    print(f"Output: {output_path}")


if __name__ == "__main__":
    plot_feature_importance()
