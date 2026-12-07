from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'results'
FIG = ROOT / 'figures'
FIG.mkdir(exist_ok=True)

summary = pd.read_csv(RES / 'summary_results.csv')
training = pd.read_csv(RES / 'training_history.csv')
timeline = pd.read_csv(RES / 'sample_timeline.csv')

order_ctrl = ['Rule-based', 'Fixed curtailment', 'Pure Q-learning', 'Standard hybrid', 'Crisis-aware hybrid']
order_scen = ['Normal', 'Conservation alert', 'Severe restriction', 'Emergency restriction']

# 1 Energy consumption grouped chart
p = summary[summary.controller.isin(order_ctrl)].copy()
p['controller'] = pd.Categorical(p['controller'], order_ctrl, ordered=True)
p['scenario'] = pd.Categorical(p['scenario'], order_scen, ordered=True)
p = p.sort_values(['scenario','controller'])
fig, ax = plt.subplots(figsize=(9.2, 5.2))
x = np.arange(len(order_scen))
width = 0.16
for j, c in enumerate(order_ctrl):
    vals = [p[(p.scenario==s)&(p.controller==c)].energy_kwh_mean.iloc[0] for s in order_scen]
    ax.bar(x + (j-2)*width, vals, width, label=c)
ax.set_xticks(x, order_scen)
ax.set_ylabel('Mean daily lighting energy (kWh)')
ax.set_title('Lighting Energy Consumption by Controller and Scenario')
ax.legend(fontsize=8, ncol=2)
ax.grid(axis='y', alpha=0.25)
fig.tight_layout()
fig.savefig(FIG/'energy_by_scenario.png', dpi=220)
plt.close(fig)

# 2 Energy saving vs rule-based for proposed and fixed
p2 = summary[(summary.controller.isin(['Fixed curtailment','Crisis-aware hybrid'])) & (summary.scenario.isin(order_scen))].copy()
fig, ax = plt.subplots(figsize=(8.4, 4.8))
x = np.arange(len(order_scen))
for j, c in enumerate(['Fixed curtailment','Crisis-aware hybrid']):
    vals = [p2[(p2.scenario==s)&(p2.controller==c)].energy_saving_vs_rule_pct.iloc[0] for s in order_scen]
    ax.bar(x + (j-0.5)*0.32, vals, 0.32, label=c)
ax.axhline(0, linewidth=0.8)
ax.set_xticks(x, order_scen)
ax.set_ylabel('Energy saving relative to rule-based (%)')
ax.set_title('Energy Saving Relative to the Rule-Based Baseline')
ax.legend()
ax.grid(axis='y', alpha=0.25)
fig.tight_layout()
fig.savefig(FIG/'energy_saving.png', dpi=220)
plt.close(fig)

# 3 Critical zone compliance under severe/emergency
p3 = summary[(summary.scenario.isin(['Severe restriction','Emergency restriction'])) & summary.controller.isin(order_ctrl)]
fig, ax = plt.subplots(figsize=(8.8, 4.8))
x = np.arange(2)
width = 0.16
for j, c in enumerate(order_ctrl):
    vals = [p3[(p3.scenario==s)&(p3.controller==c)].critical_compliance_pct.iloc[0] for s in ['Severe restriction','Emergency restriction']]
    ax.bar(x+(j-2)*width, vals, width, label=c)
ax.set_xticks(x, ['Severe restriction','Emergency restriction'])
ax.set_ylim(94, 100.2)
ax.set_ylabel('Critical-zone compliance (%)')
ax.set_title('Critical-Zone Lighting Compliance')
ax.legend(fontsize=8, ncol=2)
ax.grid(axis='y', alpha=0.25)
fig.tight_layout()
fig.savefig(FIG/'critical_compliance.png', dpi=220)
plt.close(fig)

# 4 Switching behaviour
p4 = summary[summary.controller.isin(order_ctrl)].copy()
fig, ax = plt.subplots(figsize=(9.0, 5.0))
x = np.arange(len(order_scen))
width = 0.16
for j, c in enumerate(order_ctrl):
    vals = [p4[(p4.scenario==s)&(p4.controller==c)].switches_mean.iloc[0] for s in order_scen]
    ax.bar(x+(j-2)*width, vals, width, label=c)
ax.set_xticks(x, order_scen)
ax.set_ylabel('Mean switches per simulated day')
ax.set_title('Lighting Switching Behaviour')
ax.legend(fontsize=8, ncol=2)
ax.grid(axis='y', alpha=0.25)
fig.tight_layout()
fig.savefig(FIG/'switching_behavior.png', dpi=220)
plt.close(fig)

# 5 Training moving average
fig, ax = plt.subplots(figsize=(8.8, 4.8))
window=100
for c in ['Pure Q-learning','Standard hybrid','Crisis-aware hybrid']:
    ax.plot(training.episode, training[c].rolling(window, min_periods=1).mean(), label=c)
ax.set_xlabel('Training episode')
ax.set_ylabel(f'{window}-episode moving average reward')
ax.set_title('Reinforcement-Learning Training Progress')
ax.legend()
ax.grid(alpha=0.25)
fig.tight_layout()
fig.savefig(FIG/'training_reward.png', dpi=220)
plt.close(fig)

# 6 Timeline for workspace, emergency scenario, selected controllers
sel = timeline[(timeline.scenario=='Emergency restriction') & (timeline.zone=='Open-plan workspace') & timeline.controller.isin(['Rule-based','Fixed curtailment','Crisis-aware hybrid'])]
fig, ax = plt.subplots(figsize=(9.0, 5.0))
for c in ['Rule-based','Fixed curtailment','Crisis-aware hybrid']:
    q = sel[sel.controller==c]
    ax.step(q.hour, q.total_lux, where='post', label=c)
# daylight as reference from one controller (same profile)
q = sel[sel.controller=='Rule-based']
ax.plot(q.hour, q.daylight_lux, linestyle='--', label='Daylight')
ax.set_xlabel('Time of day')
ax.set_ylabel('Illuminance (lux)')
ax.set_title('Emergency-Scenario Workspace Illuminance')
ax.legend()
ax.grid(alpha=0.25)
fig.tight_layout()
fig.savefig(FIG/'workspace_timeline.png', dpi=220)
plt.close(fig)
