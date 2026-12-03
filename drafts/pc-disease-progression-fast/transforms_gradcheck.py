"""Gradient-check adapter for transforms_impl.ClinicalReadouts (validation artifact only)."""

from types import SimpleNamespace

import torch
from torch.func import functional_call

from transforms_impl import ClinicalReadouts
from turin_kernel import Trajectory, TrajectorySet

NAMES = ["systemic.Androgen", "systemic.PSA_tumor", "tumor.Local_burden",
         "tumor.Distant_burden", "tumor.Total_burden"]
OUTPUTS = ["Net_regrowth_rate", "Cancer_hazard_score", "Death_hazard",
           "Arm_cum_hazard", "OS_survival", "MFS_survival", "Target_diameter"]


def build_cases():
    torch.manual_seed(0)
    transform = ClinicalReadouts(1.0, 1.73, 21.0, 28.0).double().eval()
    parameter_names = tuple(name for name, _ in transform.named_parameters())
    parameters = tuple(v.detach().clone().requires_grad_(True) for v in transform.parameters())
    times = torch.tensor([0.0, 28.0, 56.0, 84.0, 112.0], dtype=torch.float64)

    def Inputs(local, distant):
        # Burdens away from the detection threshold and from Local == Distant ties.
        local = torch.tensor(local, dtype=torch.float64, requires_grad=True)
        distant = torch.tensor(distant, dtype=torch.float64, requires_grad=True)
        return local, distant

    def Evaluate(stage_name, prior_set):
        def evaluate(local, distant, *parameter_values):
            pop, n_t = local.shape
            androgen = torch.full_like(local, 1.0)
            psa = 5.0 * (local + distant)
            Y = torch.stack([androgen, psa, local, distant, local + distant], -1)
            traj = Trajectory(
                NAMES, times, Y, torch.ones(pop, n_t, dtype=torch.bool), Y[:, -1],
                torch.ones(pop, dtype=torch.bool), torch.zeros(pop, dtype=torch.long),
                torch.full((pop,), float("nan"), dtype=torch.float64),
            )
            out = functional_call(
                transform, dict(zip(parameter_names, parameter_values)),
                (SimpleNamespace(name=stage_name), None, traj, prior_set),
            )
            return tuple(out.Lookup([name]) for name in OUTPUTS) + tuple(
                out.LookupFinal([name]) for name in OUTPUTS
            )
        return evaluate

    growing = Inputs([[1.0, 1.2, 1.5, 1.9, 2.4], [2.0, 1.6, 1.3, 1.1, 0.9]],
                     [[0.3, 0.35, 0.4, 0.5, 0.6], [0.5, 0.45, 0.4, 0.35, 0.3]])
    return [
        {"name": "arm start stage", "fn": Evaluate("mcrpc_ADT_enza", TrajectorySet()),
         "inputs": (*growing, *parameters)},
    ]
