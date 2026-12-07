from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

out = Path(__file__).resolve().parents[1] / 'figures' / 'system_architecture.png'
fig, ax = plt.subplots(figsize=(10, 5.6))
ax.set_xlim(0, 10)
ax.set_ylim(0, 6)
ax.axis('off')

boxes = [
    (0.4, 3.8, 2.2, 1.1, 'Mauritian Office\nSimulation'),
    (3.0, 4.5, 2.2, 0.9, 'Context Sensing\nOccupancy • Daylight • Time'),
    (3.0, 2.8, 2.2, 0.9, 'Energy-Security Signal\nNormal • Alert • Severe • Emergency'),
    (5.8, 3.8, 1.8, 1.1, 'Hybrid Controller\nRules + Q-Learning'),
    (8.0, 3.8, 1.6, 1.1, 'Dimmable\nLighting Actions'),
    (5.8, 1.2, 3.8, 1.1, 'Evaluation\nEnergy • Comfort • Safety • Switching'),
]
for x,y,w,h,text in boxes:
    p = FancyBboxPatch((x,y), w,h, boxstyle='round,pad=0.03,rounding_size=0.08',
                       linewidth=1.2, facecolor='white')
    ax.add_patch(p)
    ax.text(x+w/2, y+h/2, text, ha='center', va='center', fontsize=10)

arrows = [
    ((2.6,4.35),(3.0,4.95)),
    ((2.6,4.2),(3.0,3.25)),
    ((5.2,4.95),(5.8,4.45)),
    ((5.2,3.25),(5.8,4.15)),
    ((7.6,4.35),(8.0,4.35)),
    ((8.8,3.8),(8.2,2.3)),
    ((5.8,1.75),(2.0,3.8)),
]
for a,b in arrows:
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=12,linewidth=1.1,
                                 connectionstyle='arc3,rad=0.0'))
ax.text(5,5.75,'Crisis-Aware Smart Office Lighting Architecture',ha='center',va='center',fontsize=14,fontweight='bold')
fig.tight_layout()
fig.savefig(out,dpi=220,bbox_inches='tight')
