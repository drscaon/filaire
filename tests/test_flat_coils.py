"""Flat cables are not coiled flat on the ground: that bends them edgewise (generator.coils). And a
check fails when MuJoCo resets an unstable simulation (sim/checks.py, _finite)."""

import mujoco
import pytest

from filaire import catalog, generate_scene
from filaire.generator import coils


def test_coils_refuses_wide_flat_cables():
    assert coils(("round", 4.0))
    assert coils(catalog.PRESETS["servo_lead"]["profile"])  # 3.2 x 1.05 mm, 9 times stiffer edgewise
    assert not coils(catalog.PRESETS["sata_data"]["profile"])  # 8.4 x 1.6 mm, 28 times
    assert not coils(catalog.PRESETS["ribbon_idc"]["profile"])


@pytest.mark.parametrize("key", sorted(catalog.PRESETS))
def test_no_preset_coils_a_cable_that_cannot_coil(key):
    pr = catalog.PRESETS[key]
    assert "coil" not in pr["layouts"] or coils(pr["profile"]), key


def test_a_coil_asked_of_a_wide_flat_cable_is_refused():
    with pytest.raises(ValueError, match="edgewise"):
        generate_scene("sata_data", count=1, seed=0, layout="coil")


def test_a_check_sees_mujoco_reset_an_unstable_simulation():
    from filaire.sim.checks import _finite

    xml = """<mujoco><option timestep="0.01"/><worldbody><body><joint type="slide" stiffness="1e12"/>
    <geom size="0.01" mass="1e-6"/></body></worldbody></mujoco>"""
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    data.qpos[0] = 0.1
    for _ in range(50):
        mujoco.mj_step(model, data)
    assert data.warning[mujoco.mjtWarning.mjWARN_BADQACC].number > 0
    assert not _finite(data)
