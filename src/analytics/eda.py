from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DB_PATH = PROJECT_ROOT / "warehouse" / "driver_telemetry.duckdb"
REPORT_DIR = PROJECT_ROOT / "reports"
FIGURE_DIR = REPORT_DIR / "figures"

BEHAVIOR_ORDER = [
    "Safe",
    "Aggressive",
    "Distracted",
]

SPEED_ORDER = [
    "Rendah",
    "Sedang",
    "Tinggi",
]

FEATURES = {
    "speed_kmph": "Kecepatan (km/jam)",
    "total_g_force": "Total G-Force",
    "brake_pressure": "Tekanan Rem",
    "lane_deviation": "Lane Deviation",
    "reaction_time": "Waktu Reaksi (detik)",
    "headway_distance": "Headway Distance",
}


def load_data() -> pd.DataFrame:
    """Membaca data observasi dari DuckDB."""

    if not DB_PATH.is_file():
        raise FileNotFoundError(
            f"Database tidak ditemukan: {DB_PATH}"
        )

    connection = duckdb.connect(
        str(DB_PATH),
        read_only=True,
    )

    try:
        dataframe = connection.execute("""
            SELECT
                f.*,
                b.behavior_label,
                s.speed_category
            FROM fact_driving_observation f
            JOIN dim_behavior b
                ON f.behavior_key = b.behavior_key
            JOIN dim_speed_category s
                ON f.speed_category_key = s.speed_category_key
        """).fetchdf()
    finally:
        connection.close()

    if dataframe.empty:
        raise ValueError("Tidak ada data untuk dianalisis.")

    return dataframe


def create_summaries(
    dataframe: pd.DataFrame,
) -> None:
    """Membuat ringkasan statistik dan distribusi."""

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # Distribusi perilaku
    counts = (
        dataframe["behavior_label"]
        .value_counts()
        .reindex(BEHAVIOR_ORDER, fill_value=0)
    )

    behavior_summary = pd.DataFrame({
        "behavior_label": counts.index,
        "total_observations": counts.values,
        "percentage": (
            counts.values / len(dataframe) * 100
        ).round(2),
    })

    behavior_summary.to_csv(
        REPORT_DIR / "eda_behavior_distribution.csv",
        index=False,
    )

    # Distribusi kategori kecepatan
    speed_summary = (
        pd.crosstab(
            dataframe["behavior_label"],
            dataframe["speed_category"],
            normalize="index",
        )
        .mul(100)
        .reindex(
            index=BEHAVIOR_ORDER,
            columns=SPEED_ORDER,
            fill_value=0,
        )
        .round(2)
    )

    speed_summary.to_csv(
        REPORT_DIR / "eda_speed_category.csv"
    )

    # Distribusi penggunaan telepon
    phone_summary = (
        pd.crosstab(
            dataframe["behavior_label"],
            dataframe["phone_usage"],
            normalize="index",
        )
        .mul(100)
        .reindex(
            index=BEHAVIOR_ORDER,
            columns=[0, 1],
            fill_value=0,
        )
        .round(2)
    )

    phone_summary.to_csv(
        REPORT_DIR / "eda_phone_usage.csv"
    )

    # Statistik fitur numerik
    feature_summary = (
        dataframe.groupby("behavior_label")[
            list(FEATURES.keys())
        ]
        .agg(["mean", "median", "std"])
        .reindex(BEHAVIOR_ORDER)
    )

    feature_summary.columns = [
        f"{feature}_{statistic}"
        for feature, statistic in feature_summary.columns
    ]

    feature_summary.to_csv(
        REPORT_DIR / "eda_feature_summary.csv"
    )


def plot_behavior_distribution(
    dataframe: pd.DataFrame,
) -> None:
    counts = (
        dataframe["behavior_label"]
        .value_counts()
        .reindex(BEHAVIOR_ORDER, fill_value=0)
    )

    fig, ax = plt.subplots(figsize=(8, 5))

    bars = ax.bar(counts.index, counts.values)

    ax.set_title("Distribusi Perilaku Pengemudi")
    ax.set_xlabel("Kategori Perilaku")
    ax.set_ylabel("Jumlah Observasi")

    for bar, value in zip(bars, counts.values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value:,}",
            ha="center",
            va="bottom",
        )

    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()

    fig.savefig(
        FIGURE_DIR / "behavior_distribution.png",
        dpi=150,
    )

    plt.close(fig)


def plot_speed_category(
    dataframe: pd.DataFrame,
) -> None:
    percentages = (
        pd.crosstab(
            dataframe["behavior_label"],
            dataframe["speed_category"],
            normalize="index",
        )
        .mul(100)
        .reindex(
            index=BEHAVIOR_ORDER,
            columns=SPEED_ORDER,
            fill_value=0,
        )
    )

    fig, ax = plt.subplots(figsize=(9, 5))

    left = pd.Series(0.0, index=BEHAVIOR_ORDER)

    for category in SPEED_ORDER:
        values = percentages[category]

        ax.barh(
            BEHAVIOR_ORDER,
            values,
            left=left,
            label=category,
        )

        left += values

    ax.set_title(
        "Distribusi Kategori Kecepatan berdasarkan Perilaku"
    )
    ax.set_xlabel("Persentase Observasi (%)")
    ax.set_ylabel("Kategori Perilaku")
    ax.set_xlim(0, 100)
    ax.legend(title="Kategori Kecepatan")

    fig.tight_layout()

    fig.savefig(
        FIGURE_DIR / "speed_category_by_behavior.png",
        dpi=150,
    )

    plt.close(fig)


def plot_feature_boxplots(
    dataframe: pd.DataFrame,
) -> None:
    fig, axes = plt.subplots(
        2,
        3,
        figsize=(16, 9),
    )

    for ax, (feature, label) in zip(
        axes.flatten(),
        FEATURES.items(),
    ):
        values = [
            dataframe.loc[
                dataframe["behavior_label"] == behavior,
                feature,
            ].dropna()
            for behavior in BEHAVIOR_ORDER
        ]

        ax.boxplot(
            values,
            tick_labels=BEHAVIOR_ORDER,
            showfliers=False,
        )

        ax.set_title(label)
        ax.set_ylabel("Nilai")
        ax.grid(axis="y", alpha=0.25)

    fig.suptitle(
        "Perbandingan Karakteristik Berkendara berdasarkan Perilaku",
        fontsize=14,
    )

    fig.tight_layout()

    fig.savefig(
        FIGURE_DIR / "driving_feature_boxplots.png",
        dpi=150,
    )

    plt.close(fig)


def plot_phone_usage(
    dataframe: pd.DataFrame,
) -> None:
    percentages = (
        pd.crosstab(
            dataframe["behavior_label"],
            dataframe["phone_usage"],
            normalize="index",
        )
        .mul(100)
        .reindex(
            index=BEHAVIOR_ORDER,
            columns=[0, 1],
            fill_value=0,
        )
    )

    fig, ax = plt.subplots(figsize=(9, 5))

    left = pd.Series(0.0, index=BEHAVIOR_ORDER)

    for phone_value, label in [
        (0, "Tidak menggunakan"),
        (1, "Menggunakan"),
    ]:
        values = percentages[phone_value]

        ax.barh(
            BEHAVIOR_ORDER,
            values,
            left=left,
            label=label,
        )

        left += values

    ax.set_title("Penggunaan Telepon berdasarkan Perilaku")
    ax.set_xlabel("Persentase Observasi (%)")
    ax.set_ylabel("Kategori Perilaku")
    ax.set_xlim(0, 100)
    ax.legend(title="Phone Usage")

    fig.tight_layout()

    fig.savefig(
        FIGURE_DIR / "phone_usage_by_behavior.png",
        dpi=150,
    )

    plt.close(fig)


def main() -> None:
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    print("Memuat data dari DuckDB...")
    dataframe = load_data()

    print(f"Jumlah observasi: {len(dataframe):,}")

    create_summaries(dataframe)

    plot_behavior_distribution(dataframe)
    plot_speed_category(dataframe)
    plot_feature_boxplots(dataframe)
    plot_phone_usage(dataframe)

    print("\nEDA berhasil dijalankan.")

    print("\nFile visualisasi:")
    for path in sorted(FIGURE_DIR.glob("*.png")):
        print(f"- {path.relative_to(PROJECT_ROOT)}")

    print("\nFile ringkasan:")
    for path in sorted(REPORT_DIR.glob("eda_*.csv")):
        print(f"- {path.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
