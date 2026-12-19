"""Run the bgm GLaDOS zip through GLaDOS's own runner code, without the GLaDOS backend or database.

    docker run ... <runner image> python /harness/runner_harness.py /harness/bgm_glados.zip <params.json>

Why (WORKLOG item 20): the real test of the package is GLaDOS's runner — its Python 3.9 image, its safe zip
extraction, its file-type detection, its handling of ``userProvidedFileReqs.txt``, its config-file writer and its
trial loop (``modules.runner.conduct_experiment``: ``python ../glados_main.py ../configFiles/<n>.ini`` in
``trial<n>/``, any standard error = failed trial, the result line read from the CSV). This script does what the
runner's ``run_batch`` does after downloading the experiment, with the database writes replaced by prints (the same
patch the runner's own unit tests use). ``params.json``: a list of trials, each a dict of parameters
(``{"config": "sim_example.yaml"}``); the result CSV is ``bgm_result.csv``, line 1. Runs inside the runner image with
``/app`` (the runner code) as working directory; the experiment is unpacked into ``ExperimentFiles/harness``."""

import json
import os
import shutil
import sys
from unittest import mock

sys.path.insert(0, "/app")
from modules import runner  # noqa: E402
from modules.archive import safe_extract_zip  # noqa: E402
from modules.data.configData import ConfigData  # noqa: E402
from modules.data.experiment import ExperimentData  # noqa: E402
from modules.data.parameters import parseRawHyperparameterData  # noqa: E402


def main():
    """Unpack, install the (empty) requirements, write configs, run the trials; print the results."""
    zip_path, params = sys.argv[1], json.load(open(sys.argv[2]))
    work = os.path.abspath(os.path.join("ExperimentFiles", "harness"))
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    os.chdir(work)
    os.makedirs("ResCsvs")  # the runner creates it when it downloads the experiment; trial logs go here
    shutil.copy(zip_path, "userProvidedFile.zip")
    safe_extract_zip("userProvidedFile.zip", ".")  # the runner's checked extraction
    from runner import determine_experiment_file_type  # the top-level runner.py (libmagic)

    kind = determine_experiment_file_type("glados_main.py")
    print("detected experiment type:", kind)
    if os.path.exists("userProvidedFileReqs.txt"):  # the runner runs this unconditionally when the file exists
        print("pip install -r userProvidedFileReqs.txt ->", os.system("pip install -q -r userProvidedFileReqs.txt"))
    hyper = parseRawHyperparameterData([{"name": "x", "default": "1", "min": "1", "max": "2", "step": "1",
                                         "type": "integer", "useDefault": False}])  # fmt: skip
    configs = {f"config{n}": ConfigData(data={k: str(v) for k, v in p.items()}) for n, p in enumerate(params)}
    exp = ExperimentData(expId="harness", creator="harness", creatorRole="user", creatorEmail="h@example.com",
                         trialExtraFile="", trialResult="bgm_result.csv", trialResultLineNumber=1, timeout=3600,
                         sendEmail=False, scatter=True, scatterIndVar="x", scatterDepVar="best_train",
                         dumbTextArea="", configFileFormat="ini", hyperparameters=hyper, configs=configs,
                         experimentType=kind, totalExperimentRuns=len(params))  # fmt: skip
    exp.file = "glados_main.py"
    with mock.patch.object(runner, "update_exp_value", lambda e, f, v: print(f"[db] {f} = {v}")):
        runner.conduct_experiment(exp)
    print("status:", exp.status, "passes:", exp.passes, "fails:", exp.fails)
    if os.path.exists("results.csv"):
        print(open("results.csv").read())
    for n in range(len(params)):
        log = os.path.join("ResCsvs", f"log{n}.txt")
        if os.path.exists(log):
            print(f"--- trial {n} log (last lines) ---")
            print("".join(open(log).readlines()[-6:]))
    return 0 if exp.status == "COMPLETED" and exp.fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
