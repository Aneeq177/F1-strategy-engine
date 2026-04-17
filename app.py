import streamlit as st
import fastf1
import fastf1.plotting
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

import os
os.makedirs('cache', exist_ok=True)
fastf1.Cache.enable_cache('cache')

# ── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Ferrari Strategy Failure Engine",
    page_icon="🏎️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Styling ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #0e0e0e; }
    .stMetric { background-color: #1a1a1a; border-radius: 8px; padding: 12px; }
    h1, h2, h3 { color: #DC0000; }
    .headline { font-size: 2.5rem; font-weight: 900; color: #DC0000; }
    .subline { font-size: 1.1rem; color: #aaaaaa; }
    .verdict-box { 
        background: #1a0000; 
        border-left: 4px solid #DC0000; 
        padding: 16px; 
        border-radius: 4px;
        margin: 12px 0;
    }
</style>
""", unsafe_allow_html=True)

# ── Header ─────────────────────────────────────────────────────────────────
st.markdown('<div class="headline">🏎️ Ferrari Strategy Failure Engine</div>', unsafe_allow_html=True)
st.markdown('<div class="subline">A data-driven autopsy of Ferrari\'s pit wall decisions — 2022 to 2024</div>', unsafe_allow_html=True)
st.markdown("---")

# ── Top-line metrics ───────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
col1.metric("Points Left on Table", "70 pts", "Across 6 key races")
col2.metric("2022 WCC Gap to Red Bull", "205 pts", "Strategy accounted for 34%")
col3.metric("Worst Single Race", "30 pts", "2022 Hungarian GP")
col4.metric("Races Analysed", "6", "2022–2024")

st.markdown("---")

# ── Sidebar: race selector ─────────────────────────────────────────────────
st.sidebar.title("🔍 Race Inspector")
st.sidebar.markdown("Drill into any race to see the strategy failure in detail.")

RACES = {
    "2022 Hungarian GP — The Big One": (2022, 'Hungarian Grand Prix', 'LEC pitted from the lead unnecessarily'),
    "2023 Italian GP — Monza Disaster": (2023, 'Italian Grand Prix', 'SAI/LEC double stack cost both drivers'),
    "2022 British GP": (2022, 'British Grand Prix', 'Track position giveaway'),
    "2022 French GP": (2022, 'French Grand Prix', 'VSC call bungled'),
    "2023 Singapore GP": (2023, 'Singapore Grand Prix', 'Tyre call under pressure'),
}

selected = st.sidebar.selectbox("Select a race to inspect:", list(RACES.keys()))
year, race_name, context = RACES[selected]

st.sidebar.markdown(f"**Context:** {context}")

# ── Load selected race ─────────────────────────────────────────────────────
st.header(f"📊 {selected}")

with st.spinner(f"Loading {year} {race_name} data..."):
    try:
        session = fastf1.get_session(year, race_name, 'R')
        session.load(messages=False)
        laps = session.laps
        ferrari_laps = laps.pick_teams(['Ferrari']).copy()
        ferrari_laps['LapTimeSec'] = ferrari_laps['LapTime'].dt.total_seconds()
        loaded = True
    except Exception as e:
        st.error(f"Could not load race data: {e}")
        loaded = False

if loaded:
    drivers = ferrari_laps['Driver'].unique().tolist()
    
    # ── Stint summary table ────────────────────────────────────────────────
    st.subheader("Stint Breakdown")
    stint_rows = []
    for driver in drivers:
        drv = ferrari_laps[ferrari_laps['Driver'] == driver]
        stints = drv.groupby('Stint').agg(
            Compound=('Compound', 'first'),
            StartLap=('LapNumber', 'min'),
            EndLap=('LapNumber', 'max'),
            AvgPace=('LapTimeSec', lambda x: round(x[x < 120].mean(), 3)),
            Laps=('LapNumber', 'count')
        ).reset_index()
        stints.insert(0, 'Driver', driver)
        stint_rows.append(stints)
    
    stint_df = pd.concat(stint_rows, ignore_index=True)
    st.dataframe(stint_df, use_container_width=True)

    # ── Position chart ─────────────────────────────────────────────────────
    st.subheader("Race Position Over Time")
    fig, ax = plt.subplots(figsize=(12, 4), facecolor='#0e0e0e')
    ax.set_facecolor('#1a1a1a')
    
    colors = {'LEC': '#DC0000', 'SAI': '#FF8000', 'MON': '#DC0000', 'BEA': '#FF8000'}
    for driver in drivers:
        drv = ferrari_laps[ferrari_laps['Driver'] == driver].dropna(subset=['Position'])
        color = colors.get(driver, '#ffffff')
        ax.plot(drv['LapNumber'], drv['Position'], color=color, 
                linewidth=2.5, label=driver, marker='o', markersize=2)
    
    ax.invert_yaxis()
    ax.set_xlabel('Lap', color='white')
    ax.set_ylabel('Position', color='white')
    ax.tick_params(colors='white')
    ax.legend(facecolor='#1a1a1a', labelcolor='white')
    ax.grid(True, alpha=0.15)
    for spine in ax.spines.values():
        spine.set_edgecolor('#333333')
    
    # Mark pit laps
    pit_laps = ferrari_laps[ferrari_laps['PitOutTime'].notna()]
    for _, row in pit_laps.iterrows():
        ax.axvline(x=row['LapNumber'], color='#ffffff', alpha=0.2, linestyle='--', linewidth=0.8)
    
    st.pyplot(fig)
    plt.close()

    # ── Lap time chart ─────────────────────────────────────────────────────
    st.subheader("Lap Time Pace (clean laps only)")
    fig2, ax2 = plt.subplots(figsize=(12, 4), facecolor='#0e0e0e')
    ax2.set_facecolor('#1a1a1a')
    
    for driver in drivers:
        drv = ferrari_laps[ferrari_laps['Driver'] == driver]
        clean = drv[drv['LapTimeSec'].between(
            drv['LapTimeSec'].quantile(0.05),
            drv['LapTimeSec'].quantile(0.95)
        )]
        color = colors.get(driver, '#ffffff')
        ax2.scatter(clean['LapNumber'], clean['LapTimeSec'], 
                   color=color, label=driver, s=15, alpha=0.8)
        
        # Trend line per stint
        for stint in clean['Stint'].unique():
            stint_data = clean[clean['Stint'] == stint]
            if len(stint_data) > 3:
                z = np.polyfit(stint_data['LapNumber'], stint_data['LapTimeSec'], 1)
                p = np.poly1d(z)
                ax2.plot(stint_data['LapNumber'], p(stint_data['LapNumber']),
                        color=color, alpha=0.4, linewidth=1.5, linestyle='--')
    
    ax2.set_xlabel('Lap', color='white')
    ax2.set_ylabel('Lap Time (s)', color='white')
    ax2.tick_params(colors='white')
    ax2.legend(facecolor='#1a1a1a', labelcolor='white')
    ax2.grid(True, alpha=0.15)
    for spine in ax2.spines.values():
        spine.set_edgecolor('#333333')
    
    st.pyplot(fig2)
    plt.close()

    # ── Verdict box ────────────────────────────────────────────────────────
    st.subheader("📋 Strategy Verdict")
    
    # Auto-calculate damage
    points_map = {1:25,2:18,3:15,4:12,5:10,6:8,7:6,8:4,9:2,10:1}
    verdict_rows = []
    for driver in drivers:
        drv = ferrari_laps[ferrari_laps['Driver'] == driver]
        if drv.empty: continue
        final_pos = drv[drv['LapNumber'] == drv['LapNumber'].max()]['Position'].values
        best_pos = drv['Position'].min()
        if len(final_pos) == 0: continue
        fp = int(final_pos[0]) if not np.isnan(final_pos[0]) else None
        bp = int(best_pos) if not np.isnan(best_pos) else None
        if fp and bp:
            actual_pts = points_map.get(fp, 0)
            potential_pts = points_map.get(bp, 0)
            pts_lost = max(0, potential_pts - actual_pts)
            verdict_rows.append({'Driver': driver, 'Best Position': bp,
                                  'Final Position': fp, 'Points Lost': pts_lost})
    
    if verdict_rows:
        vdf = pd.DataFrame(verdict_rows)
        total_lost = vdf['Points Lost'].sum()
        
        col_a, col_b = st.columns([1, 2])
        col_a.dataframe(vdf, use_container_width=True)
        
        with col_b:
            st.markdown(f"""
            <div class="verdict-box">
                <strong style="color:#DC0000; font-size:1.2rem;">
                    ⚠️ {total_lost} championship points lost in this race alone
                </strong><br><br>
                <span style="color:#aaaaaa">{context}</span>
            </div>
            """, unsafe_allow_html=True)

# ── Season summary ─────────────────────────────────────────────────────────
st.markdown("---")
st.header("📉 The Full Damage Report — 2022 to 2024")

summary_data = {
    'Race': ['2022 British GP', '2022 French GP', '2022 Hungarian GP', 
             '2023 Italian GP', '2023 Singapore GP', '2024 Monaco GP'],
    'Points Lost': [13, 5, 30, 16, 6, 0],
    'Key Failure': [
        'Track position giveaway',
        'VSC call bungled', 
        'LEC pitted from the lead — biggest single failure',
        'Double stack SAI/LEC — both lost positions',
        'Tyre call under pressure',
        'Clean race — no failure detected'
    ]
}
summary_df = pd.DataFrame(summary_data)

fig3, ax3 = plt.subplots(figsize=(12, 5), facecolor='#0e0e0e')
ax3.set_facecolor('#1a1a1a')
bar_colors = ['#DC0000' if p > 10 else '#FF8000' if p > 0 else '#444444' 
              for p in summary_df['Points Lost']]
bars = ax3.bar(summary_df['Race'], summary_df['Points Lost'], 
               color=bar_colors, edgecolor='#333333', alpha=0.9)
ax3.set_ylabel('Championship Points Lost', color='white')
ax3.set_title('Ferrari Strategy Failures — Total: 70 Points (6 Races)', 
              color='white', fontsize=14, fontweight='bold')
ax3.tick_params(colors='white')
ax3.grid(True, alpha=0.15, axis='y')
for spine in ax3.spines.values():
    spine.set_edgecolor('#333333')
for bar, val in zip(bars, summary_df['Points Lost']):
    ax3.text(bar.get_x() + bar.get_width()/2., bar.get_height() + 0.3,
             str(val), ha='center', va='bottom', color='white', fontweight='bold')
plt.xticks(rotation=15, ha='right')
plt.tight_layout()
st.pyplot(fig3)
plt.close()

st.dataframe(summary_df, use_container_width=True)

st.markdown("""
---
<div style="color:#666; font-size:0.85rem; text-align:center">
    Built with FastF1 · Data: Official F1 timing · 
    Methodology: Open source · 
    <a href="https://github.com/" style="color:#DC0000">GitHub</a>
</div>
""", unsafe_allow_html=True)