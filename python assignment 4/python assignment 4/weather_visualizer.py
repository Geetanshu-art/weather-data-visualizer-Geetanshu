"""
weather_visualizer.py

Assignment: Weather Data Visualizer
"""
import matplotlib
matplotlib.use('Agg')

import os
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

DATA_PATH = Path("data/weather.csv")
OUT_DIR = Path("outputs")
PLOTS_DIR = OUT_DIR / "plots"
CLEANED_CSV = OUT_DIR / "cleaned_weather.csv"
REPORT_MD = OUT_DIR / "report.md"


for d in (OUT_DIR, PLOTS_DIR):
    d.mkdir(parents=True, exist_ok=True)

def load_and_inspect(path: Path) -> pd.DataFrame:
    print(f"Loading data from {path}")
    df = pd.read_csv(path)
    print("\n--- head() ---")
    print(df.head())
    print("\n--- info() ---")
    print(df.info())
    print("\n--- describe() ---")
    print(df.describe(include='all'))
    return df


def standardize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns=lambda c: c.strip().lower().replace(' ', '_'))
    return df


def find_date_column(df: pd.DataFrame):
    date_candidates = [c for c in df.columns if 'date' in c or 'day' in c or 'time' in c]
    if date_candidates:
        return date_candidates[0]
    return df.columns[0]


def clean_and_process(df: pd.DataFrame) -> pd.DataFrame:
    df = standardize_column_names(df)
    date_col = find_date_column(df)
    print(f"Using `{date_col}` as date column")

    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')

    colmap = {}
    for col in df.columns:
        if 'temp' in col:
            colmap[col] = 'temperature'
        if 'precip' in col or 'rain' in col:
            colmap[col] = 'rainfall'
        if 'humid' in col:
            colmap[col] = 'humidity'
        if 'tmax' in col:
            colmap[col] = 'tmax'
        if 'tmin' in col:
            colmap[col] = 'tmin'
    df = df.rename(columns=colmap)
    
    if 'temperature' not in df.columns and 'tmax' in df.columns and 'tmin' in df.columns:
        df['temperature'] = df[['tmax', 'tmin']].mean(axis=1)

    keep = [date_col]
    for c in ['temperature', 'tmax', 'tmin', 'rainfall', 'humidity']:
        if c in df.columns:
            keep.append(c)
    df = df[keep]

    df = df.dropna(subset=[date_col])
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if num_cols:
        df[num_cols] = df[num_cols].interpolate(method='time', limit_direction='both')
        for c in num_cols:
            df[c] = df[c].fillna(df[c].median())

    df = df.sort_values(by=date_col).reset_index(drop=True)
    df = df.rename(columns={date_col: 'date'})
    df = df.set_index('date')
    return df


def compute_statistics(df: pd.DataFrame):
    numeric = df.select_dtypes(include=[np.number])
    stats = {}
    stats['daily'] = numeric.describe()
    monthly = numeric.resample('M').agg([np.mean, np.min, np.max, np.std])
    stats['monthly'] = monthly
    yearly = numeric.resample('Y').agg([np.mean, np.min, np.max, np.std])
    stats['yearly'] = yearly
    return stats


def plot_and_save(df: pd.DataFrame):
    if 'temperature' in df.columns:
        plt.figure(figsize=(12, 4))
        plt.plot(df.index, df['temperature'])
        plt.title('Daily Temperature')
        plt.xlabel('Date')
        plt.ylabel('Temperature')
        plt.tight_layout()
        path = PLOTS_DIR / 'daily_temperature_line.png'
        plt.savefig(path, dpi=150)
        plt.close()
        print('Saved', path)

    if 'rainfall' in df.columns:
        monthly_rain = df['rainfall'].resample('M').sum()
        plt.figure(figsize=(10, 4))
        plt.bar(monthly_rain.index, monthly_rain.values)
        plt.title('Monthly Rainfall Totals')
        plt.xlabel('Month')
        plt.ylabel('Rainfall')
        plt.tight_layout()
        path = PLOTS_DIR / 'monthly_rainfall_bar.png'
        plt.savefig(path, dpi=150)
        plt.close()
        print('Saved', path)

    if 'humidity' in df.columns and 'temperature' in df.columns:
        plt.figure(figsize=(6, 6))
        plt.scatter(df['temperature'], df['humidity'], alpha=0.5)
        plt.title('Humidity vs Temperature')
        plt.xlabel('Temperature')
        plt.ylabel('Humidity')
        plt.tight_layout()
        path = PLOTS_DIR / 'humidity_vs_temperature_scatter.png'
        plt.savefig(path, dpi=150)
        plt.close()
        print('Saved', path)

    fig, ax = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    if 'temperature' in df.columns:
        ax[0].plot(df.index, df['temperature'])
        ax[0].set_title('Daily Temperature')
        ax[0].set_ylabel('Temperature')
    if 'rainfall' in df.columns:
        monthly_rain = df['rainfall'].resample('M').sum()
        ax[1].bar(monthly_rain.index, monthly_rain.values)
        ax[1].set_title('Monthly Rainfall Totals')
        ax[1].set_ylabel('Rainfall')
    plt.tight_layout()
    path = PLOTS_DIR / 'combined_temperature_rainfall.png'
    plt.savefig(path, dpi=150)
    plt.close()
    print('Saved', path)


def grouping_and_aggregation(df: pd.DataFrame):
    numeric = df.select_dtypes(include=[np.number])
    month_group = numeric.groupby(df.index.month).agg(['mean', 'min', 'max', 'std'])

    seasons = {'Winter': [12, 1, 2], 'Spring': [3, 4, 5],
               'Summer': [6, 7, 8], 'Autumn': [9, 10, 11]}
    df_month = df.copy()
    df_month['month'] = df_month.index.month
    df_month['season'] = df_month['month'].map(lambda m: next((s for s, months in seasons.items() if m in months), 'Unknown'))
    season_group = df_month.groupby('season').agg(['mean', 'min', 'max', 'std'])
    return month_group, season_group


def export_cleaned_and_report(df: pd.DataFrame, stats: dict, month_group, season_group):
    CLEANED_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEANED_CSV)
    print('Exported cleaned data to', CLEANED_CSV)

    with open(REPORT_MD, 'w', encoding='utf-8') as f:
        f.write('# Weather Data Summary Report\n\n')
        f.write('## Dataset and cleaning\n')
        f.write(f'- Rows after cleaning: {len(df)}\n\n')
        f.write('## Key insights\n')
        if 'temperature' in df.columns:
            f.write(f"- Temperature (mean): {df['temperature'].mean():.2f}\n")
            f.write(f"- Temperature (min): {df['temperature'].min():.2f}\n")
            f.write(f"- Temperature (max): {df['temperature'].max():.2f}\n")
        if 'rainfall' in df.columns:
            f.write(f"- Total rainfall: {df['rainfall'].sum():.2f}\n\n")
        f.write('## Monthly aggregate (sample)\n')
        f.write(month_group.head().to_markdown())
        f.write('\n\n## Seasonal aggregates\n')
        f.write(season_group.to_markdown())
    print('Wrote report to', REPORT_MD)

def main():
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Please download a weather CSV and place it at {DATA_PATH}")

    df = load_and_inspect(DATA_PATH)
    df_clean = clean_and_process(df)
    stats = compute_statistics(df_clean)
    plot_and_save(df_clean)
    month_group, season_group = grouping_and_aggregation(df_clean)
    export_cleaned_and_report(df_clean, stats, month_group, season_group)
    print('\nAll done. Check the outputs/ directory for cleaned CSV, plots, and report.')


if __name__ == '__main__':
    main()



