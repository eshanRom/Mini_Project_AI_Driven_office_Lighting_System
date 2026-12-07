from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

ACTIONS = np.array([0, 200, 400, 600], dtype=int)  # artificial illuminance (lux)
POWER_LEVELS = np.array([0.0, 0.33, 0.67, 1.0], dtype=float)  # normalized luminaire power
ZONE_NAMES = ["Open-plan workspace", "Meeting room", "Reception/corridor", "Decorative/display"]
ZONE_PRIORITY = np.array([3, 2, 1, 0], dtype=int)  # 3 critical, 0 non-essential
TARGET_NORMAL = np.array([500, 400, 250, 100], dtype=float)
MIN_SAFE = np.array([300, 250, 120, 0], dtype=float)
MAX_COMFORT = np.array([700, 600, 400, 250], dtype=float)
MAX_POWER_KW = np.array([0.24, 0.16, 0.10, 0.08], dtype=float)
STEP_HOURS = 0.25
STEPS_PER_DAY = 40  # 08:00 to 18:00 in 15-min intervals

SCENARIOS: Dict[str, Dict[str, float]] = {
    "Normal": {"stress": 0, "cloud": 1.00, "late": 0.00},
    "Conservation alert": {"stress": 1, "cloud": 0.90, "late": 0.05},
    "Severe restriction": {"stress": 2, "cloud": 0.75, "late": 0.10},
    "Emergency restriction": {"stress": 3, "cloud": 0.55, "late": 0.15},
}


def daylight_bin(value: float) -> int:
    if value < 100:
        return 0
    if value < 250:
        return 1
    if value < 450:
        return 2
    return 3


def time_bin(step: int) -> int:
    # four office periods
    return min(3, step // 10)


def encode_state(occupied: int, daylight: float, step: int, prev_action: int,
                 stress: int, priority: int) -> Tuple[int, int, int, int, int, int]:
    return (int(occupied), daylight_bin(daylight), time_bin(step), int(prev_action), int(stress), int(priority))


@dataclass
class DayProfile:
    occupancy: np.ndarray  # shape (steps, zones)
    daylight: np.ndarray   # shape (steps, zones)
    stress: np.ndarray     # shape (steps,)
    scenario: str


def generate_profile(rng: np.random.Generator, scenario: str) -> DayProfile:
    cfg = SCENARIOS[scenario]
    steps = np.arange(STEPS_PER_DAY)
    # Smooth tropical daylight curve peaking around 13:00, then zone attenuation.
    base = 650 * np.sin(np.pi * (steps + 2) / (STEPS_PER_DAY + 4))
    base = np.maximum(0, base)
    cloud_noise = np.clip(rng.normal(cfg["cloud"], 0.12, STEPS_PER_DAY), 0.2, 1.15)
    daylight_base = base * cloud_noise
    zone_factors = np.array([0.85, 0.65, 0.45, 1.0])
    daylight = np.outer(daylight_base, zone_factors)
    daylight += rng.normal(0, 18, daylight.shape)
    daylight = np.maximum(0, daylight)

    occupancy = np.zeros((STEPS_PER_DAY, 4), dtype=int)
    # Workspace: high occupancy with lunch dip and occasional absence.
    for t in range(STEPS_PER_DAY):
        hour = 8 + t * STEP_HOURS
        p = 0.88
        if 12 <= hour < 13.5:
            p = 0.28
        elif hour < 8.5 or hour >= 17.0:
            p = 0.45
        occupancy[t, 0] = rng.random() < p

        # Meeting room: bursts.
        meeting_window = (10 <= hour < 11.5) or (14 <= hour < 15.5)
        p_meeting = 0.65 if meeting_window else 0.12
        occupancy[t, 1] = rng.random() < p_meeting

        # Reception/corridor: occupied/used often during office hours.
        occupancy[t, 2] = rng.random() < (0.75 if 8.5 <= hour < 17.0 else 0.35)

        # Decorative display is not an occupied task zone; occupancy remains 0.
        occupancy[t, 3] = 0

    # Persistence smoothing to avoid unrealistic isolated occupancy flips.
    for z in range(3):
        for t in range(1, STEPS_PER_DAY - 1):
            if occupancy[t - 1, z] == occupancy[t + 1, z] and rng.random() < 0.7:
                occupancy[t, z] = occupancy[t - 1, z]

    # Late-work probability under crisis scenarios.
    if rng.random() < cfg["late"]:
        occupancy[-4:, 0] = 1

    stress = np.full(STEPS_PER_DAY, int(cfg["stress"]), dtype=int)
    # Alert ramps in after 10:00 for non-normal scenarios, avoiding unrealistic full-day emergency.
    if cfg["stress"] > 0:
        stress[:8] = max(0, int(cfg["stress"]) - 1)
    return DayProfile(occupancy=occupancy, daylight=daylight, stress=stress, scenario=scenario)


class QAgent:
    def __init__(self, seed: int = 7, alpha: float = 0.18, gamma: float = 0.95,
                 epsilon: float = 1.0, epsilon_min: float = 0.04, epsilon_decay: float = 0.997):
        self.rng = np.random.default_rng(seed)
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        self.q: Dict[Tuple[int, int, int, int, int, int], np.ndarray] = {}

    def values(self, state: Tuple[int, int, int, int, int, int]) -> np.ndarray:
        if state not in self.q:
            self.q[state] = np.zeros(len(ACTIONS), dtype=float)
        return self.q[state]

    def act(self, state: Tuple[int, int, int, int, int, int], allowed: Iterable[int] | None = None,
            explore: bool = True) -> int:
        allowed_idx = np.array(list(allowed) if allowed is not None else range(len(ACTIONS)), dtype=int)
        if explore and self.rng.random() < self.epsilon:
            return int(self.rng.choice(allowed_idx))
        vals = self.values(state)[allowed_idx]
        best = allowed_idx[np.flatnonzero(vals == vals.max())]
        return int(self.rng.choice(best))

    def update(self, state, action: int, reward: float, next_state, allowed_next: Iterable[int] | None = None):
        q_vals = self.values(state)
        next_vals = self.values(next_state)
        if allowed_next is None:
            max_next = float(next_vals.max())
        else:
            idx = np.array(list(allowed_next), dtype=int)
            max_next = float(next_vals[idx].max())
        q_vals[action] += self.alpha * (reward + self.gamma * max_next - q_vals[action])

    def end_episode(self):
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)


def allowed_actions(occupied: int, stress: int, priority: int, hybrid: bool, daylight: float = 0.0, zone: int | None = None) -> List[int]:
    if not hybrid:
        return [0, 1, 2, 3]
    if occupied == 0 and priority > 0:
        return [0]
    if priority == 0 and stress >= 1:
        return [0]

    candidates = [0, 1, 2, 3]
    if occupied and zone is not None:
        # Rule layer: critical and medium-priority occupied zones must meet a safe floor.
        floor = MIN_SAFE[zone] if priority >= 2 else 80.0
        safe = [a for a in candidates if daylight + ACTIONS[a] >= floor]
        if safe:
            candidates = safe
        # Avoid clearly unnecessary over-lighting when daylight is already strong.
        comfortable = [a for a in candidates if daylight + ACTIONS[a] <= MAX_COMFORT[zone] + 100]
        if comfortable:
            candidates = comfortable

    if priority == 2 and stress >= 3:
        candidates = [a for a in candidates if a <= 2] or candidates
    if priority == 1 and stress >= 2:
        candidates = [a for a in candidates if a <= 2] or candidates
    return candidates


def operating_target(zone: int, stress: int) -> float:
    """Scenario-adjusted operational target, bounded by the minimum safe level."""
    if zone == 3:
        return 100.0 if stress == 0 else 0.0
    factors = {0: 1.00, 1: 0.90, 2: 0.82, 3: 0.74}
    return max(MIN_SAFE[zone], TARGET_NORMAL[zone] * factors[int(stress)])


def reward_for(zone: int, occupied: int, daylight: float, action_idx: int,
               prev_action: int, stress: int, crisis_aware: bool) -> float:
    total_lux = daylight + ACTIONS[action_idx]
    energy = POWER_LEVELS[action_idx]

    if occupied:
        target = operating_target(zone, stress) if crisis_aware else TARGET_NORMAL[zone]
        under = max(0.0, (target - total_lux) / max(target, 1.0))
        over = max(0.0, (total_lux - MAX_COMFORT[zone]) / max(MAX_COMFORT[zone], 1.0))
        discomfort = 1.5 * under + 0.45 * over
    else:
        discomfort = 0.0

    switch = abs(action_idx - prev_action) / 3.0
    violation = 0.0
    if occupied and ZONE_PRIORITY[zone] >= 2 and total_lux < MIN_SAFE[zone]:
        violation += 1.0
    if stress >= 2 and ZONE_PRIORITY[zone] == 0 and action_idx > 0:
        violation += 1.0

    energy_weight = 0.38
    if crisis_aware:
        energy_weight = 0.38 * (1.0 + 0.32 * stress)
    # Negative cost reward. Safety dominates, then comfort, energy, switching.
    return -(energy_weight * energy + 2.8 * discomfort + 0.15 * switch + 4.0 * violation)


def train_agent(seed: int, crisis_aware: bool, hybrid: bool, episodes: int = 1500) -> Tuple[QAgent, List[float]]:
    agent = QAgent(seed=seed)
    rng = np.random.default_rng(seed + 100)
    history: List[float] = []
    scenario_names = list(SCENARIOS)
    for ep in range(episodes):
        scenario = str(rng.choice(scenario_names, p=[0.35, 0.25, 0.25, 0.15]))
        prof = generate_profile(rng, scenario)
        prev = np.zeros(4, dtype=int)
        total_reward = 0.0
        for t in range(STEPS_PER_DAY):
            for z in range(4):
                stress = int(prof.stress[t]) if crisis_aware else 0
                occ = int(prof.occupancy[t, z])
                dl = float(prof.daylight[t, z])
                state = encode_state(occ, dl, t, int(prev[z]), stress, int(ZONE_PRIORITY[z]))
                allowed = allowed_actions(occ, stress, int(ZONE_PRIORITY[z]), hybrid, dl, z)
                act = agent.act(state, allowed=allowed, explore=True)
                rew = reward_for(z, occ, dl, act, int(prev[z]), stress, crisis_aware)
                if t < STEPS_PER_DAY - 1:
                    next_occ = int(prof.occupancy[t + 1, z])
                    next_dl = float(prof.daylight[t + 1, z])
                    next_stress = int(prof.stress[t + 1]) if crisis_aware else 0
                    next_state = encode_state(next_occ, next_dl, t + 1, act, next_stress, int(ZONE_PRIORITY[z]))
                    next_allowed = allowed_actions(next_occ, next_stress, int(ZONE_PRIORITY[z]), hybrid, next_dl, z)
                else:
                    next_state = state
                    next_allowed = allowed
                agent.update(state, act, rew, next_state, next_allowed)
                prev[z] = act
                total_reward += rew
        agent.end_episode()
        history.append(total_reward)
    return agent, history


def rule_action(zone: int, occupied: int, daylight: float) -> int:
    if zone == 3:  # decorative lighting on during office hours under conventional operation
        return 1
    if not occupied:
        return 0
    required = max(0, TARGET_NORMAL[zone] - daylight)
    return int(np.argmin(np.abs(ACTIONS - required)))


def fixed_curtailment_action(zone: int, occupied: int, daylight: float, stress: int) -> int:
    base = rule_action(zone, occupied, daylight)
    if stress == 0:
        return base
    if zone == 3:
        return 0
    if not occupied:
        return 0
    cap = {1: 2, 2: 1, 3: 1}[stress]
    if ZONE_PRIORITY[zone] == 3 and stress <= 2:
        cap = max(cap, 2)
    return min(base, cap)


def agent_action(agent: QAgent, zone: int, occupied: int, daylight: float, step: int,
                 prev_action: int, stress: int, hybrid: bool, crisis_aware: bool) -> int:
    state_stress = stress if crisis_aware else 0
    state = encode_state(occupied, daylight, step, prev_action, state_stress, int(ZONE_PRIORITY[zone]))
    allowed = allowed_actions(occupied, state_stress, int(ZONE_PRIORITY[zone]), hybrid, daylight, zone)
    q_action = agent.act(state, allowed=allowed, explore=False)
    if not hybrid:
        return q_action

    # Hybrid rule layer: retain the learned suggestion only when it satisfies the
    # applicable operational target; otherwise use the minimum safe/comfortable action.
    target = operating_target(zone, state_stress) if crisis_aware else TARGET_NORMAL[zone]
    feasible = [a for a in allowed if daylight + ACTIONS[a] >= target]
    rule_action_idx = min(feasible, key=lambda a: ACTIONS[a]) if feasible else max(allowed)
    if daylight + ACTIONS[q_action] >= 0.95 * target:
        return min(q_action, rule_action_idx) if q_action in allowed else rule_action_idx
    return rule_action_idx


def evaluate_controller(controller: str, profiles: List[DayProfile], agents: Dict[str, QAgent]) -> Tuple[pd.DataFrame, pd.DataFrame]:
    daily_rows = []
    timeline_rows = []
    for day_idx, prof in enumerate(profiles):
        prev = np.zeros(4, dtype=int)
        energy_kwh = 0.0
        discomforts: List[float] = []
        switches = 0
        critical_ok = 0
        critical_total = 0
        nonessential_off = 0
        nonessential_total = 0
        peak_kw = 0.0

        for t in range(STEPS_PER_DAY):
            step_kw = 0.0
            for z in range(4):
                occ = int(prof.occupancy[t, z])
                dl = float(prof.daylight[t, z])
                stress = int(prof.stress[t])

                if controller == "Always-on":
                    act = 3 if z < 3 else 1
                elif controller == "Rule-based":
                    act = rule_action(z, occ, dl)
                elif controller == "Fixed curtailment":
                    act = fixed_curtailment_action(z, occ, dl, stress)
                elif controller == "Pure Q-learning":
                    act = agent_action(agents["pure"], z, occ, dl, t, int(prev[z]), stress,
                                       hybrid=False, crisis_aware=True)
                elif controller == "Standard hybrid":
                    act = agent_action(agents["standard"], z, occ, dl, t, int(prev[z]), stress,
                                       hybrid=True, crisis_aware=False)
                elif controller == "Crisis-aware hybrid":
                    # Normal mode retains the proven rule-based policy. During a
                    # conservation alert, non-essential lighting is removed. The
                    # learned crisis policy is activated for severe/emergency stress.
                    if stress == 0:
                        act = rule_action(z, occ, dl)
                    elif stress == 1:
                        act = 0 if z == 3 else rule_action(z, occ, dl)
                    else:
                        act = agent_action(agents["crisis"], z, occ, dl, t, int(prev[z]), stress,
                                           hybrid=True, crisis_aware=True)
                else:
                    raise ValueError(controller)

                total_lux = dl + ACTIONS[act]
                p_kw = MAX_POWER_KW[z] * POWER_LEVELS[act]
                e = p_kw * STEP_HOURS
                step_kw += p_kw
                energy_kwh += e

                if occ:
                    eval_target = operating_target(z, stress)
                    discomfort = abs(total_lux - eval_target) / max(eval_target, 1.0)
                    discomforts.append(float(discomfort))
                if act != prev[z]:
                    switches += 1

                if occ and ZONE_PRIORITY[z] >= 2:
                    critical_total += 1
                    if total_lux >= MIN_SAFE[z]:
                        critical_ok += 1
                if stress >= 2 and ZONE_PRIORITY[z] == 0:
                    nonessential_total += 1
                    if act == 0:
                        nonessential_off += 1

                if day_idx == 0:
                    timeline_rows.append({
                        "controller": controller,
                        "scenario": prof.scenario,
                        "step": t,
                        "hour": 8 + t * STEP_HOURS,
                        "zone": ZONE_NAMES[z],
                        "occupied": occ,
                        "daylight_lux": dl,
                        "artificial_lux": int(ACTIONS[act]),
                        "total_lux": float(total_lux),
                        "action": int(act),
                        "stress": stress,
                    })
                prev[z] = act
            peak_kw = max(peak_kw, step_kw)

        daily_rows.append({
            "controller": controller,
            "scenario": prof.scenario,
            "day": day_idx,
            "energy_kwh": energy_kwh,
            "mean_discomfort": float(np.mean(discomforts)) if discomforts else 0.0,
            "switches": switches,
            "peak_kw": peak_kw,
            "critical_compliance_pct": 100.0 * critical_ok / critical_total if critical_total else 100.0,
            "nonessential_compliance_pct": 100.0 * nonessential_off / nonessential_total if nonessential_total else np.nan,
        })
    return pd.DataFrame(daily_rows), pd.DataFrame(timeline_rows)


def run_experiment(output_dir: str | Path, seed: int = 42):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    agents_dir = out / "agents"
    agents_dir.mkdir(exist_ok=True)

    pure, hist_pure = train_agent(seed=seed + 1, crisis_aware=True, hybrid=False)
    standard, hist_standard = train_agent(seed=seed + 2, crisis_aware=False, hybrid=True)
    crisis, hist_crisis = train_agent(seed=seed + 3, crisis_aware=True, hybrid=True)
    agents = {"pure": pure, "standard": standard, "crisis": crisis}

    training = pd.DataFrame({
        "episode": np.arange(1, len(hist_pure) + 1),
        "Pure Q-learning": hist_pure,
        "Standard hybrid": hist_standard,
        "Crisis-aware hybrid": hist_crisis,
    })
    training.to_csv(out / "training_history.csv", index=False)

    controllers = ["Always-on", "Rule-based", "Fixed curtailment", "Pure Q-learning", "Standard hybrid", "Crisis-aware hybrid"]
    all_daily = []
    all_timelines = []
    rng_master = np.random.default_rng(seed + 1000)
    for scenario in SCENARIOS:
        # Common random profiles for fair paired comparison.
        profiles = [generate_profile(np.random.default_rng(int(rng_master.integers(0, 2**31 - 1))), scenario)
                    for _ in range(80)]
        for controller in controllers:
            daily, timeline = evaluate_controller(controller, profiles, agents)
            all_daily.append(daily)
            all_timelines.append(timeline)

    daily_df = pd.concat(all_daily, ignore_index=True)
    timeline_df = pd.concat(all_timelines, ignore_index=True)
    daily_df.to_csv(out / "daily_results.csv", index=False)
    timeline_df.to_csv(out / "sample_timeline.csv", index=False)

    summary = (daily_df.groupby(["scenario", "controller"], as_index=False)
               .agg(energy_kwh_mean=("energy_kwh", "mean"),
                    energy_kwh_std=("energy_kwh", "std"),
                    discomfort_mean=("mean_discomfort", "mean"),
                    switches_mean=("switches", "mean"),
                    peak_kw_mean=("peak_kw", "mean"),
                    critical_compliance_pct=("critical_compliance_pct", "mean"),
                    nonessential_compliance_pct=("nonessential_compliance_pct", "mean")))

    # Energy savings vs rule-based in each scenario.
    rule_energy = summary[summary["controller"] == "Rule-based"].set_index("scenario")["energy_kwh_mean"]
    summary["energy_saving_vs_rule_pct"] = summary.apply(
        lambda r: 100.0 * (rule_energy[r["scenario"]] - r["energy_kwh_mean"]) / rule_energy[r["scenario"]], axis=1)
    summary.to_csv(out / "summary_results.csv", index=False)

    with open(out / "experiment_metadata.json", "w", encoding="utf-8") as f:
        json.dump({
            "seed": seed,
            "training_episodes": 1500,
            "evaluation_days_per_scenario": 80,
            "steps_per_day": STEPS_PER_DAY,
            "time_step_hours": STEP_HOURS,
            "actions_lux": ACTIONS.tolist(),
        }, f, indent=2)
    return summary, daily_df, training, timeline_df


if __name__ == "__main__":
    run_experiment(Path(__file__).resolve().parents[1] / "results")
