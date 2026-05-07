"""Monte Carlo Simulation Engine (Digital Twin) for KLAR."""

import logging
import random
from typing import Dict, List, Tuple
from collections import defaultdict
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class SimulationResult(BaseModel):
    baseline_avg_delay: float
    simulated_avg_delay: float
    baseline_cost: float
    simulated_cost: float
    bottleneck_risk_nodes: List[Dict]
    confidence_interval: Tuple[float, float]


def run_process_simulation(
    nodes: List[Dict], 
    edges: List[Dict], 
    modifications: Dict[str, Dict] = None, 
    iterations: int = 1000,
    daily_rate: float = 350.0
) -> SimulationResult:
    """
    Run a Monte Carlo simulation on the process graph.
    
    Args:
        nodes: List of process nodes (dicts)
        edges: List of process edges (dicts)
        modifications: Map of node_id to modification overrides (e.g., {"node_1": {"delay_multiplier": 0.5}})
        iterations: Number of simulation loops
        daily_rate: Average cost per day of friction
        
    Returns:
        SimulationResult comparing baseline vs simulated.
    """
    if not modifications:
        modifications = {}
        
    baseline_delays = []
    simulated_delays = []
    
    # Calculate baseline total delay
    base_total_delay = sum(n.get("avg_delay_days", 0) for n in nodes)
    
    for _ in range(iterations):
        sim_delay = 0
        base_delay = 0
        
        for node in nodes:
            node_id = str(node.get("id"))
            
            # Use Gamma distribution for delay modeling (right-skewed, positive only)
            # We approximate with normal for simplicity here, bounded at 0
            mean_delay = float(node.get("avg_delay_days", 0))
            if mean_delay <= 0:
                continue
                
            # Baseline sample
            sample_base = max(0, random.gauss(mean_delay, mean_delay * 0.3))
            base_delay += sample_base
            
            # Simulated sample
            sim_mean = mean_delay
            if node_id in modifications:
                mods = modifications[node_id]
                if "delay_multiplier" in mods:
                    sim_mean *= mods["delay_multiplier"]
                if "fixed_delay" in mods:
                    sim_mean = mods["fixed_delay"]
                    
            sample_sim = max(0, random.gauss(sim_mean, sim_mean * 0.3))
            sim_delay += sample_sim
            
        baseline_delays.append(base_delay)
        simulated_delays.append(sim_delay)
        
    avg_base_delay = sum(baseline_delays) / iterations
    avg_sim_delay = sum(simulated_delays) / iterations
    
    # Calculate costs (simplified)
    # Assumes every delay day costs `daily_rate` across the affected employees
    base_cost = avg_base_delay * daily_rate
    sim_cost = avg_sim_delay * daily_rate
    
    # Sort simulated delays to find 95% CI
    simulated_delays.sort()
    ci_lower = simulated_delays[int(iterations * 0.025)]
    ci_upper = simulated_delays[int(iterations * 0.975)]
    
    return SimulationResult(
        baseline_avg_delay=round(avg_base_delay, 2),
        simulated_avg_delay=round(avg_sim_delay, 2),
        baseline_cost=round(base_cost, 0),
        simulated_cost=round(sim_cost, 0),
        bottleneck_risk_nodes=[],  # In full version, track nodes exceeding thresholds
        confidence_interval=(round(ci_lower, 2), round(ci_upper, 2))
    )
