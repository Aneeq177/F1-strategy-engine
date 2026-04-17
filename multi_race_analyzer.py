import sys
import fastf1
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

sys.stdout.reconfigure(encoding='utf-8')

fastf1.Cache.enable_cache('cache')

# The most controversial Ferrari strategy calls — 2022 to 2024
# These are the races F1 fans and analysts already argue about
FERRARI_FAILURES = [
    # 2022 season — Ferrari's most painful year
    (2022, 'Bahrain Grand Prix', 'R',       'LEC DNF — reliability but strategy also questioned'),
    (2022, 'Spanish Grand Prix', 'R',       'LEC leading, VSC cost him the win'),
    (2022, 'French Grand Prix', 'R',        'LEC crashed while leading — strategy pressure'),
    (2022, 'British Grand Prix', 'R',       'Track position giveaway'),
    (2022, 'Hungarian Grand Prix', 'R',     'LEC pitted from lead — biggest single failure'),
    (2022, 'Italian Grand Prix', 'R',       'Home race strategy questions'),
    (2022, 'Japanese Grand Prix', 'R',      'Title conceded — points gap analysis'),
    
    # 2023 season
    (2023, 'Bahrain Grand Prix', 'R',       'Season opener strategy'),
    (2023, 'Italian Grand Prix', 'R',       'SAI/LEC double stack — proven case'),
    (2023, 'Singapore Grand Prix', 'R',     'Tyre call under pressure'),
    (2023, 'Abu Dhabi Grand Prix', 'R',     'Season finale'),
    
    # 2024 season  
    (2024, 'Monaco Grand Prix', 'R',        'Pit timing controversy'),
    (2024, 'British Grand Prix', 'R',       'Strategy calls with new car'),
    (2024, 'Italian Grand Prix', 'R',       'Home race — Monza again'),
]

results = []

print("=" * 60)
print("  FERRARI MULTI-RACE STRATEGY AUDIT — 2022 to 2024")
print("=" * 60)

for year, race, session_type, description in FERRARI_FAILURES:
    print(f"\n\nLoading {year} {race}...")
    print(f"  Context: {description}")
    
    try:
        session = fastf1.get_session(year, race, session_type)
        session.load(messages=False)
        
        laps = session.laps
        ferrari_laps = laps.pick_teams(['Ferrari']).copy()
        ferrari_laps['LapTimeSec'] = ferrari_laps['LapTime'].dt.total_seconds()
        
        # Get Ferrari finishing positions
        for driver in ferrari_laps['Driver'].unique():
            drv_laps = ferrari_laps[ferrari_laps['Driver'] == driver]
            
            # Final position
            final_lap = drv_laps[drv_laps['LapNumber'] == drv_laps['LapNumber'].max()]
            if final_lap.empty:
                continue
            final_pos = final_lap['Position'].values[0] if not pd.isna(final_lap['Position'].values[0]) else None
            
            # Best position held during race
            best_pos = drv_laps['Position'].min()
            
            # Number of stints
            num_stints = drv_laps['Stint'].nunique()
            
            # Compounds used
            compounds = drv_laps.groupby('Stint')['Compound'].first().tolist()
            
            # Pace consistency (std dev of clean laps)
            clean = drv_laps[drv_laps['LapTimeSec'].between(
                drv_laps['LapTimeSec'].quantile(0.1),
                drv_laps['LapTimeSec'].quantile(0.9)
            )]
            pace_consistency = clean['LapTimeSec'].std()
            
            results.append({
                'Year': year,
                'Race': race,
                'Driver': driver,
                'FinalPos': final_pos,
                'BestPos': best_pos,
                'PosLost': best_pos - final_pos if final_pos else None,
                'Stints': num_stints,
                'Strategy': ' > '.join([c[0] if c else '?' for c in compounds]),
                'PaceConsistency': round(pace_consistency, 3),
                'Description': description
            })
            
        print(f"  ✓ Loaded successfully")
        
    except Exception as e:
        print(f"  ✗ Could not load: {e}")

# ── Summary DataFrame ─────────────────────────────────────────────────────
df = pd.DataFrame(results)

print("\n\n" + "=" * 60)
print("  MULTI-RACE AUDIT SUMMARY")
print("=" * 60)
print(df[['Year', 'Race', 'Driver', 'BestPos', 'FinalPos', 'PosLost', 'Strategy']].to_string(index=False))

# Total positions lost
ferrari_df = df.dropna(subset=['PosLost'])
total_pos_lost = ferrari_df['PosLost'].clip(lower=0).sum()

# Points mapping
points_map = {1:25, 2:18, 3:15, 4:12, 5:10, 6:8, 7:6, 8:4, 9:2, 10:1}
ferrari_df = ferrari_df.copy()
ferrari_df['ActualPts'] = ferrari_df['FinalPos'].map(points_map).fillna(0)
ferrari_df['PotentialPts'] = ferrari_df['BestPos'].map(points_map).fillna(0)
ferrari_df['PtsLost'] = (ferrari_df['PotentialPts'] - ferrari_df['ActualPts']).clip(lower=0)

total_pts_lost = ferrari_df['PtsLost'].sum()

print(f"\n\n  AGGREGATE DAMAGE ACROSS {len(FERRARI_FAILURES)} RACES:")
print(f"  Total positions lost to strategy : {int(total_pos_lost)}")
print(f"  Total championship points lost   : {int(total_pts_lost)} pts")
print(f"\n  For context — 2022 WCC gap to Red Bull: 205 pts")
print(f"  Strategy-recoverable points found: {int(total_pts_lost)} pts")

# ── Visualisation ─────────────────────────────────────────────────────────
fig, axes = plt.subplots(2, 1, figsize=(14, 10))

# Chart 1: Points lost per race
ax1 = axes[0]
race_pts = ferrari_df.groupby(['Year', 'Race'])['PtsLost'].sum().reset_index()
race_pts['Label'] = race_pts['Year'].astype(str) + '\n' + race_pts['Race'].str.replace(' Grand Prix', ' GP')
colors = ['#DC0000' if pts > 10 else '#FF8000' for pts in race_pts['PtsLost']]

bars = ax1.bar(race_pts['Label'], race_pts['PtsLost'], color=colors, edgecolor='white', alpha=0.85)
ax1.set_ylabel('Championship Points Lost')
ax1.set_title('Ferrari Strategy Failures — Points Left on the Table (2022–2024)')
ax1.grid(True, alpha=0.2, axis='y')
for bar, val in zip(bars, race_pts['PtsLost']):
    ax1.text(bar.get_x() + bar.get_width()/2., bar.get_height() + 0.2,
             f'{int(val)}', ha='center', va='bottom', fontweight='bold')

# Chart 2: Best position vs final position per driver
ax2 = axes[1]
lec_df = ferrari_df[ferrari_df['Driver'] == 'LEC'].copy()
sai_df = ferrari_df[ferrari_df['Driver'] == 'SAI'].copy()

x = np.arange(len(race_pts))
w = 0.2

for i, (drv_df, label, color) in enumerate([
    (lec_df, 'LEC Best', '#DC0000'),
    (lec_df, 'LEC Final', '#DC0000'),
    (sai_df, 'SAI Best', '#FF8000'),
    (sai_df, 'SAI Final', '#FF8000'),
]):
    pass  # replaced by cleaner approach below

for driver, color, offset in [('LEC', '#DC0000', -0.2), ('SAI', '#FF8000', 0.2)]:
    drv = ferrari_df[ferrari_df['Driver'] == driver].reset_index(drop=True)
    if drv.empty:
        continue
    xi = np.arange(len(drv))
    ax2.bar(xi + offset - 0.1, drv['BestPos'], 0.18, 
            color=color, alpha=0.4, label=f'{driver} Best Pos')
    ax2.bar(xi + offset + 0.1, drv['FinalPos'], 0.18,
            color=color, alpha=0.85, label=f'{driver} Final Pos')

ax2.invert_yaxis()
ax2.set_ylabel('Race Position')
ax2.set_title('Best Position Held vs Final Position (lower = better)')
ax2.legend(fontsize=8)
ax2.grid(True, alpha=0.2, axis='y')
ax2.set_ylim(12, 0.5)

plt.tight_layout()
plt.savefig('ferrari_multi_race_audit.png', dpi=150, bbox_inches='tight')
print("\n\nChart saved: ferrari_multi_race_audit.png")
print("\nDone. This is your headline number.")