"""Illustrative, uncalibrated exploration using the native Turin model RHS.

Run from the workspace root:
    .venv/Scripts/python.exe drafts/current/explore_dynamics.py
No fit, optimizer, clinical stage classifier, or trial replication is implied.
"""

import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import platform

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
from scipy.integrate import solve_ivp
from scipy.special import expit
import torch

from turin_kernel.core import (
    Basis, ODEModel, StructuredRHS, TemperatureState, TrajectorySet,
)
from design_impl import DesignImplementation


# Every number below is an illustrative exploration choice, not a KB estimate.
DEFAULTS = {
    "seed": 7,
    "initial_local_gigacell": 1.0,
    "initial_D_fraction": 0.8,
    "initial_H_fraction": 0.7,
    "untreated_testosterone_nM": 20.0,
    "capacity_per_population_gigacell": 100.0,
    "detection_gigacell": 0.1,
    "pre_ADT_max_days": 1800.0,
    "post_ADT_days": 730.0,
    "delayed_JNJ_days": 180.0,
    "ADT_exposure": 1.0,
    "JNJ_exposure": 1.0,
    "rtol": 1e-7,
    "atol": 1e-10,
    "rates": {
        "androgen_clearance": 0.15,
        "PSA_clearance": 0.2,
        "growth_D": 0.006,
        "growth_B": 0.003,
        "zero_drug_death": 0.004,
        "PSA_production": 0.4,
        "dissemination": 0.0001,
        "local_androgen_production": 0.0002,
        "local_androgen_clearance": 0.1,
    },
    "explicit": {
        "systemic.Androgen_scale": 20.0,
        "tumor.K_signal": 0.2,
        "tumor.ligand_independent_drive": 0.01,
        "tumor.EC50_engagement": 0.5,
        "tumor.availability_ratio": 0.1,
    },
    "modulation": {
        "ADT_source_bias": 4.0,
        "ADT_weight": 12.0,
        "D_growth_bias": -3.0,
        "D_AR_weight": 10.0,
        "D_burden_weight": 0.15,
        "B_growth_bias": 2.0,
        "B_burden_weight": 0.3,
        "death_bias": -4.0,
        "engagement_weight": 6.0,
        "PSA_bias": -2.0,
        "PSA_AR_weight": 5.0,
    },
}


def validate_settings(s):
    for key, value in s.items():
        if isinstance(value, dict):
            if not all(np.isfinite(v) for v in value.values()):
                raise ValueError(f"Nonfinite settings in {key}")
        elif not np.isfinite(value):
            raise ValueError(f"Nonfinite setting: {key}")
    positive = [
        "initial_local_gigacell", "untreated_testosterone_nM",
        "capacity_per_population_gigacell", "detection_gigacell",
        "pre_ADT_max_days", "post_ADT_days", "rtol", "atol",
    ]
    if any(s[k] <= 0 for k in positive):
        raise ValueError("Burden, capacity, thresholds, times and tolerances must be positive")
    if not 0 < s["delayed_JNJ_days"] < s["post_ADT_days"]:
        raise ValueError("JNJ delay must lie strictly within the post-ADT interval")
    for key in ["initial_D_fraction", "initial_H_fraction"]:
        if not 0 < s[key] < 1:
            raise ValueError(f"{key} must lie strictly between zero and one")
    if any(v <= 0 for v in s["rates"].values()):
        raise ValueError("All illustrative rates must be positive")
    if any(v <= 0 for v in s["explicit"].values()):
        raise ValueError("Explicit parameters must be positive")
    if s["explicit"]["tumor.availability_ratio"] > 1:
        raise ValueError("Availability ratio must not exceed one")
    for key, value in s["modulation"].items():
        if key.endswith("weight") and value <= 0:
            raise ValueError(f"{key} must be positive")
    if min(s["ADT_exposure"], s["JNJ_exposure"]) < 0:
        raise ValueError("Exposures must be nonnegative")


class Exploration:
    def __init__(self, settings):
        self.s = settings
        validate_settings(settings)
        torch.set_default_dtype(torch.float64)
        torch.manual_seed(int(settings["seed"]))
        self.design = DesignImplementation()._DefineDesign()
        d = self.design
        self.rhs = StructuredRHS(d, Basis(d.state_names, d.algebraic_names))
        self.model = ODEModel(d, self.rhs, {"integrator": "dopri"})
        self.idx = {n: i for i, n in enumerate(d.state_names)}
        self.local = [i for n, i in self.idx.items() if n.startswith("tumor.local_")]
        self.distant = [i for n, i in self.idx.items() if n.startswith("tumor.distant_")]
        self.cells = self.local + self.distant
        self.bypass = [i for n, i in self.idx.items() if "_B_" in n]
        self.high = [i for n, i in self.idx.items() if n.endswith("_H")]
        self.drugs = [self.idx["systemic.ADT"], self.idx["tumor.JNJ_6143"]]
        pop = self.model.SamplePopulation(1)
        r, m = settings["rates"], settings["modulation"]
        rates = {
            "systemic.rate(systemic_androgen_production)":
                r["androgen_clearance"] * settings["untreated_testosterone_nM"]
                / expit(m["ADT_source_bias"]),
            "systemic.rate(systemic_androgen_clearance)": r["androgen_clearance"],
            "systemic.rate(PSA_clearance)": r["PSA_clearance"],
            "tumor.growth_D": r["growth_D"],
            "tumor.growth_B": r["growth_B"],
            "tumor.basal_loss": r["zero_drug_death"] / expit(m["death_bias"]),
            "tumor.PSA_production": r["PSA_production"],
            "tumor.dissemination": r["dissemination"],
            "tumor.rate(intratumoral_androgen_support)": r["local_androgen_production"],
            "tumor.rate(local_androgen_turnover)": r["local_androgen_clearance"],
        }
        with torch.no_grad():
            pop.latent_Y0.zero_()
            pop.log_rate_pars.fit_values.copy_(torch.tensor(
                [[np.log(rates[n]) for n in d.individual_rate_par_names]]))
            pop.log_explicit_pars.fit_values.copy_(torch.tensor(
                [[np.log(settings["explicit"][n]) for n in d.explicit_par_names]]))
            pop.log_growth_capacity_pars.fit_values.zero_()
            self._set_modulation()
            self.namespace = self.model.CreateNamespace(pop, TrajectorySet())
            # Native Gompertz K=(1+capacity_factor)*initial_Y0. Use a fixed
            # reference of one gigacell, independent of actual stage-start Y.
            self.namespace.GetTensor("initial_Y0").values[:, self.cells] = 1.0
            self.namespace.GetTensor("growth_capacity_pars").values[:, self.cells] = (
                settings["capacity_per_population_gigacell"] - 1.0)
            if settings["capacity_per_population_gigacell"] <= 1:
                # Any positive capacity is representable by changing reference.
                self.namespace.GetTensor("initial_Y0").values[:, self.cells] = (
                    settings["capacity_per_population_gigacell"] / 2)
                self.namespace.GetTensor("growth_capacity_pars").values[:, self.cells] = 1
            self.design.algebraic_calculator.Update(0, self.namespace)
            self.model._PrepareForEvaluation(self.namespace, TemperatureState())
        self.rates = rates

    def _set_modulation(self):
        m, rhs, d = self.s["modulation"], self.rhs, self.design
        rhs.modulation_normalizer.log_scale.zero_()
        rhs.additive_modulation_normalizer.non_state_normalizer.log_scale.zero_()
        rhs.additive_modulation_calculator.linear.weight.zero_()
        rhs.additive_modulation_biases.zero_()
        for i, rule in enumerate(d.reaction_rules):
            name = rule.name
            bias, weights = 0.0, {}
            if name == "systemic.systemic_androgen_production":
                bias, weights = m["ADT_source_bias"], {"systemic.ADT": m["ADT_weight"]}
            elif name.endswith("_growth"):
                dependent = "_D_" in name
                phenotype = "D" if dependent else "B"
                bias = m[phenotype + "_growth_bias"]
                burden = "Local" if ".local_" in name else "Distant"
                weights["tumor." + burden + "_burden"] = m[phenotype + "_burden_weight"]
                if dependent:
                    weights["tumor.AR_signal"] = m["D_AR_weight"]
            elif name.endswith("_death"):
                bias = m["death_bias"]
                availability = "H" if "_H_death" in name else "L"
                weights["tumor.Engagement_" + availability] = m["engagement_weight"]
            elif name.endswith("_PSA"):
                bias, weights = m["PSA_bias"], {"tumor.AR_signal": m["PSA_AR_weight"]}
            index = d.modulation_bias_names.index(rule.modulation_bias_name)
            rhs.additive_modulation_biases[index] = bias
            for element, weight in weights.items():
                j = rhs.basis.modulation_element_names.index(element)
                rhs.additive_modulation_calculator.linear.weight[i, j] = np.log(weight)

    def initial_state(self):
        s, r = self.s, self.s["rates"]
        y = np.zeros(self.design.num_states)
        y[self.idx["systemic.Androgen"]] = s["untreated_testosterone_nM"]
        for phenotype in ["D", "B"]:
            f = s["initial_D_fraction"] if phenotype == "D" else 1 - s["initial_D_fraction"]
            for availability in ["H", "L"]:
                h = s["initial_H_fraction"] if availability == "H" else 1 - s["initial_H_fraction"]
                y[self.idx[f"tumor.local_{phenotype}_{availability}"]] = s["initial_local_gigacell"] * f * h
        y[self.idx["tumor.Local_androgen"]] = (
            r["local_androgen_production"] * s["initial_local_gigacell"] / r["local_androgen_clearance"])
        # Initialize tumor-derived PSA at its instantaneous untreated equilibrium.
        with torch.inference_mode():
            dy = self.derivative(0, y)
        y[self.idx["systemic.PSA_tumor"]] = dy[self.idx["systemic.PSA_tumor"]] / r["PSA_clearance"]
        return y

    def derivative(self, t, y):
        self.namespace.GetTensor("Y").values = torch.as_tensor(y.copy()).unsqueeze(0)
        return self.rhs(t, self.namespace).squeeze(0).detach().numpy()

    def integrate(self, y, start, end, event=None, tighter=False):
        with torch.inference_mode():
            result = solve_ivp(
                self.derivative, (start, end), y, method="DOP853", dense_output=True,
                events=event, rtol=self.s["rtol"] / (10 if tighter else 1),
                atol=self.s["atol"] / (10 if tighter else 1), max_step=5.0,
            )
        if not result.success:
            raise RuntimeError(result.message)
        return result

    def frame(self, result, scenario, shift=0):
        times = np.linspace(result.t[0], result.t[-1], max(2, int(np.ceil((result.t[-1] - result.t[0]) / 2)) + 1))
        y = result.sol(times).T
        with torch.inference_mode():
            algebraics = self.design.algebraic_calculator.Evaluate(
                0, torch.as_tensor(y)).numpy()
        frame = pd.DataFrame(y, columns=self.design.state_names)
        for j, name in enumerate(self.design.algebraic_names):
            frame[name] = algebraics[:, j]
        frame.insert(0, "days_from_ADT", times + shift)
        frame.insert(0, "scenario", scenario)
        total = y[:, self.cells].sum(axis=1)
        frame["bypass_fraction"] = y[:, self.bypass].sum(axis=1) / total
        frame["high_availability_fraction"] = y[:, self.high].sum(axis=1) / total
        return frame

    def run(self):
        def detection(t, y):
            return y[self.distant].sum() - self.s["detection_gigacell"]
        detection.terminal, detection.direction = True, 1
        initial = self.initial_state()
        pre = self.integrate(initial, 0, self.s["pre_ADT_max_days"], detection)
        detected = bool(len(pre.t_events[0]))
        frames = [self.frame(pre, "Pre-ADT", -pre.t[-1] if detected else 0)]
        checks = {"metastatic_threshold_reached": detected,
                  "death_modulation": self.check_death_modulation(initial)}
        summaries = {}
        if detected:
            handoff = pre.y[:, -1].copy()
            checks["ADT_entry_day"] = float(pre.t[-1])
            checks["threshold_error_gigacell"] = float(abs(detection(0, handoff)))
            for label, delay in [("ADT alone", None), ("ADT + JNJ at entry", 0),
                                 ("ADT + delayed JNJ", self.s["delayed_JNJ_days"])]:
                y = handoff.copy()
                y[self.drugs[0]] = self.s["ADT_exposure"]
                y[self.drugs[1]] = self.s["JNJ_exposure"] if delay == 0 else 0
                biological = [i for i in range(len(y)) if i not in self.drugs]
                assert np.array_equal(y[biological], handoff[biological])
                if delay:
                    first = self.integrate(y, 0, delay)
                    frames.append(self.frame(first, label))
                    y = first.y[:, -1].copy()
                    y[self.drugs[1]] = self.s["JNJ_exposure"]
                result = self.integrate(y, delay or 0, self.s["post_ADT_days"])
                frames.append(self.frame(result, label))
                summaries[label] = {
                    "final_total_gigacell": float(result.y[self.cells, -1].sum()),
                    "final_distant_gigacell": float(result.y[self.distant, -1].sum()),
                    "final_tumor_PSA_ug_L": float(result.y[self.idx["systemic.PSA_tumor"], -1]),
                }
                if delay is None:
                    tighter = self.integrate(y, 0, self.s["post_ADT_days"], tighter=True)
                    error = np.max(abs(result.y[:, -1] - tighter.y[:, -1]) /
                                   (1 + abs(tighter.y[:, -1])))
                    checks["ADT_endpoint_scaled_convergence_error"] = float(error)
                    assert error < 1e-5
            checks["biological_state_carried_without_reset"] = True
        # Mechanistic control: no dissemination + zero distant cells stays zero.
        rates = self.namespace.GetTensor("rate_pars").values
        j = self.design.fit_rate_par_names.index("tumor.dissemination")
        original = rates[0, j].item()
        rates[0, j] = 0
        with torch.inference_mode():
            self.model._PrepareForEvaluation(self.namespace, TemperatureState())
        control = self.integrate(initial, 0, 120)
        rates[0, j] = original
        with torch.inference_mode():
            self.model._PrepareForEvaluation(self.namespace, TemperatureState())
        checks["no_seeding_control_max_distant_gigacell"] = float(abs(control.y[self.distant]).max())
        assert checks["no_seeding_control_max_distant_gigacell"] < 1e-12
        data = pd.concat(frames, ignore_index=True)
        values = data[self.design.state_names].to_numpy()
        checks["finite_states"] = bool(np.isfinite(values).all())
        checks["minimum_state"] = float(values.min())
        assert checks["finite_states"] and checks["minimum_state"] >= -1e-9
        assert not self.rhs.relax_D_input
        return data, {"scope": "Illustrative and uncalibrated; no clinical efficacy inference",
                      "checks": checks, "scenario_endpoints": summaries}

    def check_death_modulation(self, initial):
        coefficients = {}
        with torch.inference_mode():
            for exposure in [0, self.s["JNJ_exposure"]]:
                y = initial.copy()
                y[self.drugs[1]] = exposure
                self.derivative(0, y)
                tensors = {n: nt.values for n, nt in self.namespace.map_named_tensors.items()}
                tensors["algebraics"] = self.design.algebraic_calculator.Evaluate(
                    0, tensors["Y"])
                basis = self.rhs.basis.MakeBasisMatrixFromTensors(
                    0, tensors["Y"], tensors, True, K=self.rhs.cache_K)
                modulation = self.rhs.additive_modulation_calculator(
                    self.rhs._MakeModulationBasis(basis),
                    self.rhs.cache_additive_expected_influence_signs,
                    self.rhs.cache_additive_modulation_biases)
                coefficients[str(exposure)] = {
                    rule.name: float(modulation[0, j] * self.rhs.cache_raw_rates[0, j])
                    for j, rule in enumerate(self.design.reaction_rules)
                    if rule.name.endswith("_death")
                }
        baseline = coefficients["0"]
        assert np.allclose(list(baseline.values()), self.s["rates"]["zero_drug_death"])
        on = coefficients[str(self.s["JNJ_exposure"])]
        for availability in ["H", "L"]:
            values = [v for n, v in on.items() if f"_{availability}_death" in n]
            assert np.allclose(values, values[0])
        assert on["tumor.local_D_H_death"] >= on["tumor.local_D_L_death"]
        assert all(on[n] >= baseline[n] for n in on)
        return {"zero_drug_death_per_day": float(next(iter(baseline.values()))),
                "on_drug_H_death_per_day": on["tumor.local_D_H_death"],
                "on_drug_L_death_per_day": on["tumor.local_D_L_death"],
                "same_availability_same_death_across_AR_dependence_and_location": True}


def plot(data, outdir, settings):
    fig, axes = plt.subplots(2, 3, figsize=(14, 8), constrained_layout=True)
    panels = [
        ("tumor.Total_burden", "Total tumor burden (gigacell)"),
        ("tumor.Distant_burden", "Distant burden (gigacell)"),
        ("systemic.Androgen", "Circulating testosterone (nM)"),
        ("systemic.PSA_tumor", "Tumor-derived PSA (microgram/L)"),
        ("bypass_fraction", "AR-bypass fraction"),
        ("high_availability_fraction", "High bindable-AR fraction"),
    ]
    colors = {"Pre-ADT": "#777777", "ADT alone": "#2266aa",
              "ADT + JNJ at entry": "#16845b", "ADT + delayed JNJ": "#ce7035"}
    has_adt = (data.scenario != "Pre-ADT").any()
    for ax, (column, title) in zip(axes.flat, panels):
        for scenario, group in data.groupby("scenario", sort=False):
            ax.plot(group.days_from_ADT, group[column], label=scenario, color=colors[scenario])
        if has_adt:
            ax.axvline(0, color="black", lw=0.8, ls=":")
            ax.axvline(settings["delayed_JNJ_days"], color=colors["ADT + delayed JNJ"], lw=0.8, ls=":")
        ax.set(title=title, xlabel="Days from ADT entry" if has_adt else "Days from baseline (ADT not entered)")
        ax.grid(alpha=0.2)
        if column.endswith("fraction"):
            ax.set_ylim(0, 1)
    axes[0, 0].legend(fontsize=8)
    fig.suptitle("Prostate progression: illustrative dynamics, uncalibrated parameters", fontsize=15)
    fig.savefig(outdir / "dynamics.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--settings", type=Path, help="JSON overrides for illustrative defaults")
    parser.add_argument("--outdir", type=Path, help="New output directory (must not exist)")
    args = parser.parse_args()
    settings = json.loads(json.dumps(DEFAULTS))
    if args.settings:
        for key, value in json.loads(args.settings.read_text()).items():
            if key not in settings:
                raise ValueError(f"Unknown setting: {key}")
            if isinstance(settings[key], dict):
                if not set(value).issubset(settings[key]):
                    raise ValueError(f"Unknown nested setting in {key}")
                settings[key].update(value)
            else:
                settings[key] = value
    outdir = args.outdir or Path(__file__).resolve().parent / "exploration" / datetime.now().strftime("%Y%m%d-%H%M%S")
    outdir.mkdir(parents=True, exist_ok=False)
    exploration = Exploration(settings)
    data, report = exploration.run()
    for name in ["design.approved.md", "design_impl.py", "explore_dynamics.py"]:
        path = Path(__file__).resolve().parent / name
        report.setdefault("source_sha256", {})[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    report["versions"] = {"python": platform.python_version(), "torch": torch.__version__,
                          "numpy": np.__version__, "scipy": scipy.__version__}
    report["decoded_rate_parameters"] = exploration.rates
    data.to_csv(outdir / "trajectories.csv", index=False)
    (outdir / "settings.json").write_text(json.dumps(settings, indent=2))
    (outdir / "summary.json").write_text(json.dumps(report, indent=2))
    plot(data, outdir, settings)
    print(json.dumps({"output_directory": str(outdir), **report}, indent=2))


if __name__ == "__main__":
    main()
