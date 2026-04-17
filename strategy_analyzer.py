import fastf1
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

fastf1.Cache.enable_cache('cache')

session = fastf1.get_session(2023, 'Monza', 'R')
session.load()

laps = session.laps
all_laps = laps.copy()
all_laps['LapTimeSec'] = all_laps['LapTime'].dt.total_seconds()

ferrari_laps = laps.pick_team('Ferrari').copy()
ferrari_laps['LapTimeSec'] = ferrari_laps['LapTime'].dt.total_seconds()

# ── Pit loss time (how long a pit stop costs) ─────────────────────────────
# Standard Monza pit loss ~22-23 seconds
PIT_LOSS = 22.5

# ── Undercut model ────────────────────────────────────────────────────────
# At Monza, fresher tyres give roughly 0.3-0.5s per lap advantage
# We'll derive it from the actual data
print("=" * 55)
print("  STRATEGY FAILURE ANALYSIS — 2023 MONZA")
print("=" * 55)

# ── Analyse SAI's lost victory ────────────────────────────────────────────
print("\n[1] SAI WAS LEADING — DID FERRARI NEED TO PIT HIM LAP 19?")
print("-" * 55)

sai_laps = ferrari_laps[ferrari_laps['Driver'] == 'SAI'].copy()
lec_laps = ferrari_laps[ferrari_laps['Driver'] == 'LEC'].copy()

# Tyre age at pit: SAI pitted after 19 laps on Medium
# Hard tyre at Monza degrades very slowly — long stint viable
# Let's find who was behind SAI at lap 19 and on what tyre age
lap19_positions = all_laps[all_laps['LapNumber'] == 19][['Driver', 'Position', 'Compound', 'TyreLife']].copy()
lap19_positions = lap19_positions.sort_values('Position')
print("\n  Full race order at Lap 19 (SAI's pit lap):")
print(lap19_positions.to_string(index=False))

# ── Pace delta between compounds at Monza ────────────────────────────────
print("\n\n[2] PACE ANALYSIS — MEDIUM vs HARD AT MONZA 2023")
print("-" * 55)

for driver in ['LEC', 'SAI']:
    drv = ferrari_laps[ferrari_laps['Driver'] == driver].copy()
    med = drv[(drv['Compound'] == 'MEDIUM') & (drv['LapTimeSec'] < 120)]
    hard = drv[(drv['Compound'] == 'HARD') & (drv['LapTimeSec'] < 120)]
    
    med_avg = med['LapTimeSec'].mean()
    hard_avg = hard['LapTimeSec'].mean()
    delta = med_avg - hard_avg
    
    print(f"\n  {driver}:")
    print(f"    Medium avg pace : {med_avg:.3f}s")
    print(f"    Hard avg pace   : {hard_avg:.3f}s")
    print(f"    Delta (M-H)     : {delta:+.3f}s per lap")

# ── What if SAI stayed out? ───────────────────────────────────────────────
print("\n\n[3] COUNTERFACTUAL: WHAT IF SAI STAYED OUT UNTIL LAP 26?")
print("-" * 55)

# SAI's Medium pace in laps 15-19 (late stint)
sai_late_med = sai_laps[
    (sai_laps['Compound'] == 'MEDIUM') & 
    (sai_laps['LapNumber'] >= 15) & 
    (sai_laps['LapTimeSec'] < 120)
]['LapTimeSec'].mean()

# SAI's Hard pace in laps 25-35 (representative)
sai_hard_mid = sai_laps[
    (sai_laps['Compound'] == 'HARD') & 
    (sai_laps['LapNumber'] >= 25) & 
    (sai_laps['LapNumber'] <= 35) & 
    (sai_laps['LapTimeSec'] < 120)
]['LapTimeSec'].mean()

print(f"\n  SAI late-stint Medium pace (laps 15-19): {sai_late_med:.3f}s")
print(f"  SAI mid-stint Hard pace (laps 25-35):   {sai_hard_mid:.3f}s")
print(f"  Degradation on Medium (extra laps):     ~+0.15s per lap estimate")

# Time cost of pitting lap 19 vs staying to lap 26
# Pit lap 19: lose pit_loss, gain fresher hard tyre for 32 laps
# Stay to lap 26: lose 7 more laps on aging medium (+0.15s/lap deg),
#                 gain 7 fewer laps needed on hard tyre
extra_deg_cost = 7 * 0.15  # 7 extra laps on aging medium
hard_tyre_saving = 7 * 0.2  # 7 fewer laps on hard = less hard deg at end

net_time_if_stayed = extra_deg_cost - hard_tyre_saving
print(f"\n  If SAI stayed to lap 26:")
print(f"    Extra degradation cost  : +{extra_deg_cost:.2f}s total")
print(f"    Hard tyre saving (end)  : -{hard_tyre_saving:.2f}s total")
print(f"    Net time cost of staying: {net_time_if_stayed:+.2f}s")
print(f"    Pit stop time loss saved: +{PIT_LOSS:.1f}s (stayed out!)")
print(f"\n  >>> VERDICT: Staying out saves ~{PIT_LOSS - net_time_if_stayed:.1f}s net")
print(f"  >>> SAI had a {PIT_LOSS - net_time_if_stayed:.1f}s buffer to STAY P1")

# ── Championship damage ───────────────────────────────────────────────────
print("\n\n[4] CHAMPIONSHIP POINTS DAMAGE")
print("-" * 55)
points = {1: 25, 2: 18, 3: 15, 4: 12, 5: 10}
sai_actual = 15    # P3
sai_potential = 25 # P1
lec_actual = 12    # P4
lec_potential = 15 # P3

print(f"\n  SAI: Finished P3 ({sai_actual} pts) | Could have been P1 ({sai_potential} pts)")
print(f"       Points lost: {sai_potential - sai_actual} pts")
print(f"\n  LEC: Finished P4 ({lec_actual} pts) | Could have been P3 ({lec_potential} pts)")
print(f"       Points lost: {lec_potential - lec_actual} pts")
print(f"\n  TOTAL FERRARI POINTS LEFT ON TABLE: {(sai_potential - sai_actual) + (lec_potential - lec_actual)} pts")
print(f"  (In a season decided by <20 pts, this is enormous)")

# ── Visualisation ─────────────────────────────────────────────────────────
fig, axes = plt.subplots(2, 1, figsize=(14, 10))

# Chart 1: Actual vs Counterfactual position
ax1 = axes[0]
sai_pos = sai_laps.dropna(subset=['Position'])
lec_pos = lec_laps.dropna(subset=['Position'])

ax1.plot(sai_pos['LapNumber'], sai_pos['Position'], 
         color='#FF8000', linewidth=2.5, label='SAI (actual)', marker='o', markersize=3)
ax1.plot(lec_pos['LapNumber'], lec_pos['Position'], 
         color='#DC0000', linewidth=2.5, label='LEC (actual)', marker='o', markersize=3)

# Counterfactual — SAI stays P1 if he stays out
cf_laps = list(range(1, 20))
cf_positions = [1] * 19
ax1.plot(cf_laps, cf_positions, color='#FF8000', linewidth=2, 
         linestyle='--', alpha=0.6, label='SAI (if stayed out)')

ax1.axvline(x=19, color='white', linestyle=':', alpha=0.5, linewidth=1.5)
ax1.text(19.3, 7.5, 'SAI pits\n(lap 19)', color='white', fontsize=9, alpha=0.8)
ax1.axvline(x=20, color='#DC0000', linestyle=':', alpha=0.5, linewidth=1.5)
ax1.text(20.3, 6.5, 'LEC pits\n(lap 20)', color='#DC0000', fontsize=9, alpha=0.8)

ax1.invert_yaxis()
ax1.set_ylabel('Race Position')
ax1.set_title('Actual vs Counterfactual — Ferrari 2023 Monza Strategy')
ax1.legend(loc='lower right')
ax1.grid(True, alpha=0.2)
ax1.set_ylim(10, 0.5)

# Chart 2: Points damage bar chart
ax2 = axes[1]
drivers = ['SAI', 'LEC']
actual_pts = [15, 12]
potential_pts = [25, 15]
x = np.arange(len(drivers))
width = 0.35

bars1 = ax2.bar(x - width/2, actual_pts, width, label='Actual Points', 
                color=['#FF8000', '#DC0000'], alpha=0.85, edgecolor='white')
bars2 = ax2.bar(x + width/2, potential_pts, width, label='Potential Points',
                color=['#FF8000', '#DC0000'], alpha=0.4, edgecolor='white', linestyle='--')

ax2.set_ylabel('Championship Points')
ax2.set_title(f'Points Left on the Table — 2023 Monza\nTotal lost: {(sai_potential - sai_actual) + (lec_potential - lec_actual)} points')
ax2.set_xticks(x)
ax2.set_xticklabels(drivers)
ax2.legend()
ax2.grid(True, alpha=0.2, axis='y')

for bar in bars1:
    ax2.text(bar.get_x() + bar.get_width()/2., bar.get_height() + 0.3,
             f'{int(bar.get_height())}', ha='center', va='bottom', fontweight='bold')
for bar in bars2:
    ax2.text(bar.get_x() + bar.get_width()/2., bar.get_height() + 0.3,
             f'{int(bar.get_height())}', ha='center', va='bottom', fontweight='bold', alpha=0.7)

plt.tight_layout()
plt.savefig('strategy_failure_monza.png', dpi=150, bbox_inches='tight')
print("\n\nChart saved: strategy_failure_monza.png")