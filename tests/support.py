"""Shared builders for tests: UI units in, SI models out."""

from fet_analyzer.bias import CASES
from fet_analyzer.device import DeviceParams
from fet_analyzer.solver import CircuitInput


def make_device(family, *, idss_ma=0.0, vp_v=0.0, vt_v=0.0, k_ma_v2=0.0):
    return DeviceParams(family=family, idss_a=idss_ma * 1e-3, vp_v=vp_v,
                        vt_v=vt_v, k_a_v2=k_ma_v2 * 1e-3)


def make_circuit(case_id, **ui):
    family = CASES[case_id].family
    dev = make_device(family, idss_ma=ui.pop("idss", 0.0), vp_v=ui.pop("vp", 0.0),
                      vt_v=ui.pop("vt", 0.0), k_ma_v2=ui.pop("k", 0.0))
    return CircuitInput(case_id=case_id, vdd_v=ui.pop("vdd", 0.0), device=dev,
                        vg_v=ui.pop("vg", 0.0), rd_ohm=ui.pop("rd", 0.0) * 1e3,
                        rs_ohm=ui.pop("rs", 0.0) * 1e3, rg_ohm=ui.pop("rg", 0.0) * 1e3,
                        r1_ohm=ui.pop("r1", 0.0) * 1e3,
                        r2_ohm=ui.pop("r2", 0.0) * 1e3)
