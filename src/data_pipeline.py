import pandas as pd
import numpy as np

from paths import DATA_PROCESSED_DIR, MACHINE_USAGE_RAW, PROCESSED_MACHINE

MACHINE_USAGE_PATH = MACHINE_USAGE_RAW
DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

print("1. Loading dataset...")
# Load Machine Usage Data
# Columns available: cpu_util_percent, mem_util_percent, net_in, net_out, disk_io_percent
df_machine = pd.read_csv(MACHINE_USAGE_PATH)

print("2. Mapping Cloud Metrics to Cloud Machinery Features...")
# Map network load to 'SessionLoad'
df_machine['SessionLoad'] = df_machine['net_in'] + df_machine['net_out']

# Proxy Active Workloads based on memory and cpu usage
df_machine['ActiveWorkloads'] = (df_machine['mem_util_percent'] * 0.5 + df_machine['cpu_util_percent'] * 0.5).astype(int)

# Simulate Task Priority (1.0 = critical, 0.3 = routine)
np.random.seed(42)
df_machine['TaskPriority'] = np.random.choice([0.3, 0.5, 0.8, 1.0], size=len(df_machine), p=[0.5, 0.3, 0.15, 0.05])

# Simulate Latency based on net_in and disk_io
df_machine['Latency'] = df_machine['net_in'] * 0.1 + df_machine['disk_io_percent'] * 0.2 + np.random.normal(0, 0.5, len(df_machine))
df_machine['Latency'] = df_machine['Latency'].clip(lower=0)


print("3. Engineering SLA Violation Labels...")
# Define SLA breach: cpu_util > 90% AND latency > threshold OR random network drop
LATENCY_THRESHOLD = df_machine['Latency'].quantile(0.95) # Top 5% latency
CPU_THRESHOLD = 85.0 # Adjusted slightly for the dataset distribution

df_machine['SLA_Violation'] = np.where(
    (df_machine['cpu_util_percent'] > CPU_THRESHOLD) & (df_machine['Latency'] > LATENCY_THRESHOLD), 
    1, 
    0
)

# Infuse ~0.5% random task failure SLA violations to match rare event distribution
random_failures = np.random.choice([0, 1], size=len(df_machine), p=[0.995, 0.005])
df_machine['SLA_Violation'] = np.maximum(df_machine['SLA_Violation'], random_failures)

violation_count = df_machine['SLA_Violation'].sum()
print(f"-> Total SLA Violations: {violation_count} out of {len(df_machine)} ({violation_count/len(df_machine)*100:.2f}%)")


print("4. Applying Time-Series Feature Engineering...")
# The dataset is already grouped by 300 seconds (5 min windows)
# Rolling statistics using a 3-row window (15 mins)
df_machine['CPU_Rolling_Mean'] = df_machine['cpu_util_percent'].rolling(window=3, min_periods=1).mean()
df_machine['CPU_Rolling_Std'] = df_machine['cpu_util_percent'].rolling(window=3, min_periods=1).std().fillna(0)

# Latency Trend Slope (Difference from previous row)
df_machine['Latency_Trend_Slope'] = df_machine['Latency'].diff().fillna(0)

# Session Density Ratio
df_machine['Session_Density_Ratio'] = df_machine['ActiveWorkloads'] / (df_machine['SessionLoad'] + 1e-5)

# Lag features (t-1, t-2, t-3)
df_machine['CPU_Lag_1'] = df_machine['cpu_util_percent'].shift(1).fillna(0)
df_machine['CPU_Lag_2'] = df_machine['cpu_util_percent'].shift(2).fillna(0)
df_machine['CPU_Lag_3'] = df_machine['cpu_util_percent'].shift(3).fillna(0)

# Time-of-day encoding (Assuming 288 intervals of 5-min per day)
df_machine['TimeOfDay'] = (df_machine.index % 288) / 288.0

# Drop any accidental NaNs created by rolling windows
df_machine = df_machine.fillna(0)

print("\nData Preprocessing Complete! First 5 rows:")
print(df_machine[['cpu_util_percent', 'Latency', 'TaskPriority', 'SLA_Violation']].head())

# Save the explicitly processed dataset for the modeling stage
OUTPUT_FILE = PROCESSED_MACHINE
df_machine.to_csv(OUTPUT_FILE, index=False)
print(f"\nFinal dataset saved to: {OUTPUT_FILE}")
