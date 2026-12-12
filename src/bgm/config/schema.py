"""Run configuration: YAML + pydantic (decision 3). One file per experiment; ``--set a.b=c`` overrides; the resolved
configuration is saved with every run."""

from __future__ import annotations

import copy
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

TAM, CDS = "timed-analog-measurement", "clocked-digital-stream"  # the two hardware backends (renamed 2026-12-12)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Component(_Strict):
    name: str
    params: dict[str, Any] = Field(default_factory=dict)


class Budget(_Strict):
    generations: int | None = None
    evaluations: int | None = None
    wall_hours: float | None = None
    stop_when_solved: bool = False

    @model_validator(mode="after")
    def _some(self):
        if self.generations is None and self.evaluations is None and self.wall_hours is None:
            raise ValueError("budget: set generations, evaluations and/or wall_hours")
        return self


class Boards(_Strict):
    """Board serials, or board letters of the local lab (``lab/<lab>/boards.yaml``, see ``bgm.config.lab``)."""

    serials: list[str] = Field(default_factory=list)
    strategy: Literal["pool", "per_board"] = "pool"

    @model_validator(mode="after")
    def _resolve_letters(self):
        from bgm.config.lab import resolve_serial

        self.serials = [resolve_serial(s) for s in self.serials]
        return self


class Oscillation(_Strict):
    """Genomes whose output cone does not settle in the model (oscillating combinational loops; sim backend only).
    ``keep``: use the model's (order-dependent) output; ``penalize``: fitness = ``value`` (sim-to-hardware transfer)."""

    policy: Literal["keep", "penalize"] = "keep"
    value: float = 0.0


class Recorder(_Strict):
    root: str = "runs"
    checkpoint_every: int = 1
    record_evaluations: bool = True


class RunConfig(_Strict):
    name: str
    seed: int = 1
    mode: Component
    task: Component
    algorithm: Component
    backend: Component = Field(default_factory=lambda: Component(name="sim"))
    budget: Budget
    descriptors: list[str] = Field(default_factory=list)
    clocked: bool = True
    seed_references: bool = False
    seed_genomes: list[str] = Field(
        default_factory=list
    )  # run dirs / best.json files whose best genome starts the population
    seed_mutants: int = 0  # extra mutated copies of every seed genome (up to the population size)
    seed_flips: float = 2.0  # expected flipped bits per mutated copy
    validate_every: int = 10
    schedule: Literal["sync", "async"] = "sync"
    boards: Boards = Field(default_factory=Boards)
    recorder: Recorder = Field(default_factory=Recorder)
    oscillation: Oscillation = Field(default_factory=Oscillation)
    notes: str = ""

    @model_validator(mode="after")
    def _combinations(self):
        from bgm.backends import canonical_backend

        self.backend.name = canonical_backend(self.backend.name)  # former names ("tone", "stream") still load
        from bgm.algorithms import ALGORITHMS
        from bgm.backends import BACKENDS
        from bgm.descriptors import DESCRIPTORS, get_descriptors
        from bgm.modes import MODES
        from bgm.tasks import TASKS

        for kind, comp, reg in (
            ("mode", self.mode, MODES),
            ("task", self.task, TASKS),
            ("algorithm", self.algorithm, ALGORITHMS),
            ("backend", self.backend, BACKENDS),
        ):
            if comp.name not in reg:
                raise ValueError(f"unknown {kind} {comp.name!r}; known: {sorted(reg)}")
        unknown = [d for d in self.descriptors if d not in DESCRIPTORS]
        if unknown:
            raise ValueError(f"unknown descriptors {unknown}; known: {sorted(DESCRIPTORS)}")
        alg = ALGORITHMS[self.algorithm.name]
        if alg.uses_measures and not self.descriptors:
            raise ValueError(f"{self.algorithm.name} needs descriptors")
        if self.backend.name != "sim" and any("trace" in d.needs for d in get_descriptors(self.descriptors)):
            raise ValueError("descriptors needing node traces are sim-only")
        if (
            self.task.name == "pulse-counter"
            and self.task.params.get("scoring") == "joint"
            and self.backend.name != "sim"
        ):
            raise ValueError("pulse-counter joint scoring is sim-only (decision 10: pin-only on hardware)")
        from bgm.tasks import TASKS as _T

        if _T[self.task.name].kind == "analog" and any(
            set(d.needs) & {"outs", "trace"} for d in get_descriptors(self.descriptors)
        ):
            raise ValueError("analog tasks have no output stream: use genome-based descriptors only")
        if (
            _T[self.task.name].kind != "freq"
            and (_T[self.task.name].kind == "varmax") != (self.backend.name == "varmax")
            and not (_T[self.task.name].kind == "varmax" and self.backend.name == TAM)
        ):
            raise ValueError("the varmax task runs on the timed-analog-measurement or varmax backend only")
        if _T[self.task.name].kind == "varmax" and any(
            set(d.needs) & {"outs", "trace"} for d in get_descriptors(self.descriptors)
        ):
            raise ValueError("varmax has no output stream: use genome-based descriptors only")
        if _T[self.task.name].kind == "analog" and self.backend.name == CDS:
            raise ValueError("analog tasks need the timed-analog-measurement backend (or sim)")
        if _T[self.task.name].kind == "varmax" and self.clocked and self.backend.name == TAM:
            import warnings

            warnings.warn("varmax with clocked: true is for testing only", stacklevel=2)
        if _T[self.task.name].kind == "freq":
            if self.backend.name != TAM:
                raise ValueError(
                    "the pulsecount task runs on the timed-analog-measurement backend only (hardware-timed counter)"
                )
            if any(set(d.needs) & {"outs", "trace"} for d in get_descriptors(self.descriptors)):
                raise ValueError("pulsecount has no output stream: use genome-based descriptors only")
        if _T[self.task.name].kind == "digital" and self.backend.name == TAM:
            raise ValueError("digital tasks need the clocked-digital-stream backend (or sim)")
        if self.schedule == "async" and not alg.uses_measures:
            raise ValueError("async scheduling is for QD algorithms only (decision 14)")
        if self.backend.name != "sim" and not self.boards.serials:
            raise ValueError("hardware backends need boards.serials")
        return self


def _set(d: dict, dotted: str, value):
    keys = dotted.split(".")
    for k in keys[:-1]:
        d = d.setdefault(k, {})
    d[keys[-1]] = value


def load_config(path: str, overrides=()) -> RunConfig:
    with open(path) as f:
        raw = yaml.safe_load(f) or {}
    raw = copy.deepcopy(raw)
    for o in overrides:
        k, _, v = o.partition("=")
        if not _:
            raise ValueError(f"override {o!r}: expected key=value")
        _set(raw, k.strip(), yaml.safe_load(v))
    return RunConfig.model_validate(raw)


def dump_config(cfg: RunConfig) -> str:
    return yaml.safe_dump(cfg.model_dump(mode="json"), sort_keys=False)
