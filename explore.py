import fastf1
import fastf1.plotting
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
import numpy as np

fastf1.Cache.enable_cache('cache')

session = fastf1.get_session(2023, 'Monza', 'R')
session.load()

laps = session.laps

# ── ALL drivers for position context ──────────────────────────────────────
all_laps = laps.copy()
all_laps['LapTimeSec'] = all_laps['LapTime'].dt.total_seconds()

# ── Ferrari only ───────────────────────────────────────────────────────────
ferrari_laps = laps.pick_team('Ferrari').copy()
ferrari_laps['LapTimeSec'] = ferrari_laps['LapTime'].dt.total_seconds()

# ── Pit stop summary ───────────────────────────────────────────────────────
print("\n========================================")
print("   FERRARI STRATEGY — 2023 MONZA GP")
print("========================================")

for driver in ['LEC', 'SAI']:
    drv = ferrari_laps[ferrari_laps['Driver'] == driver].copy()
    stints = drv.groupby('Stint').agg(
        Compound=('Compound', 'first'),
        StartLap=('LapNumber', 'min'),
        EndLap=('LapNumber', 'max'),
        AvgPace=('LapTimeSec', 'mean'),
        Laps=('LapNumber', 'count')
    ).reset_index()
    print(f"\n  {driver} Stints:")
    print(stints.to_string(index=False))

# ── Race positions over time ───────────────────────────────────────────────
print("\n\n  POSITIONS AT KEY MOMENTS:")
for driver in ['LEC', 'SAI']:
    drv = ferrari_laps[ferrari_laps['Driver'] == driver]
    for lap in [1, 10, 20, 30, 40, 50]:
        row = drv[drv['LapNumber'] == lap]
        if not row.empty:
            pos = row['Position'].values[0]
            compound = row['Compound'].values[0]
            print(f"  {driver} | Lap {lap:2d} | P{int(pos)} | {compound}")

# ── Strategy timeline chart ────────────────────────────────────────────────
compound_colors = {
    'SOFT': '#FF3333',
    'MEDIUM': '#FFD700',
    'HARD': '#EEEEEE',
    'INTERMEDIATE': '#39B54A',
    'WET': '#0067FF'
}

fig, axes = plt.subplots(3, 1, figsize=(14, 12))
fastf1.plotting.setup_mpl()

# Plot 1: Lap times with stint shading
ax1 = axes[0]
for driver, color in [('LEC', '#DC0000'), ('SAI', '#FF8000')]:
    drv = ferrari_laps[ferrari_laps['Driver'] == driver]
    clean = drv[drv['LapTimeSec'] < 120]  # filter out pit laps
    ax1.plot(clean['LapNumber'], clean['LapTimeSec'], 
             color=color, label=driver, linewidth=2, marker='o', markersize=3)

ax1.set_ylabel('Lap Time (s)')
ax1.set_title('Ferrari Lap Times — 2023 Monza (pit laps excluded)')
ax1.legend()
ax1.grid(True, alpha=0.3)

# Plot 2: Tyre compound per stint (Gantt-style)
ax2 = axes[1]
for i, driver in enumerate(['LEC', 'SAI']):
    drv = ferrari_laps[ferrari_laps['Driver'] == driver]
    stints = drv.groupby('Stint').agg(
        Compound=('Compound', 'first'),
        StartLap=('LapNumber', 'min'),
        EndLap=('LapNumber', 'max')
    ).reset_index()
    for _, stint in stints.iterrows():
        color = compound_colors.get(stint['Compound'], '#999999')
        ax2.barh(y=i, 
                 width=stint['EndLap'] - stint['StartLap'] + 1,
                 left=stint['StartLap'],
                 color=color, edgecolor='black', height=0.4, alpha=0.85)
        ax2.text(stint['StartLap'] + 1, i, stint['Compound'][0], 
                va='center', fontsize=8, fontweight='bold')

ax2.set_yticks([0, 1])
ax2.set_yticklabels(['LEC', 'SAI'])
ax2.set_xlabel('Lap Number')
ax2.set_title('Tyre Strategy — Stint by Stint')
ax2.grid(True, alpha=0.3, axis='x')

# Plot 3: Race position over time
ax3 = axes[2]
for driver, color in [('LEC', '#DC0000'), ('SAI', '#FF8000')]:
    drv = ferrari_laps[ferrari_laps['Driver'] == driver].dropna(subset=['Position'])
    ax3.plot(drv['LapNumber'], drv['Position'], 
             color=color, label=driver, linewidth=2, marker='o', markersize=3)

ax3.invert_yaxis()
ax3.set_ylabel('Position')
ax3.set_xlabel('Lap Number')
ax3.set_title('Race Position Over Time')
ax3.legend()
ax3.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('ferrari_monza_strategy.png', dpi=150)
print("\n\nChart saved: ferrari_monza_strategy.png")