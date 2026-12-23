"""The web page's JavaScript must agree with the Python model, and the stored results must be current."""
import json
import pathlib
import shutil
import subprocess

import pytest

from guia.cars import CARS
from guia.sim import simulate
from tests.test_model import GUIA

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = json.loads((ROOT / "docs/results.json").read_text())
JS = """const {simulate}=require('./docs/sim.js'),T=require('./docs/track.json'),R=require('./docs/results.json');
console.log(JSON.stringify(Object.fromEntries(Object.entries(R.cars).map(([k,c])=>[k,simulate(T,c).time]))))"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_javascript_matches_python():
    js = json.loads(subprocess.check_output(["node", "-e", JS], cwd=ROOT))
    for key, car in CARS.items():
        assert js[key] == pytest.approx(simulate(GUIA, car)[1].sum(), abs=1e-3)


def test_stored_results_are_current():
    for key, car in CARS.items():
        assert RESULTS["laps"][key]["sim"] == pytest.approx(simulate(GUIA, car)[1].sum(), abs=1e-6)
