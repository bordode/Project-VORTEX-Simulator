"""Test the winding number calculation on the Rb-87 vortex state.

The repository stores no simulation output, so this test generates the
state with the simulator itself: it reproduces Phase 1 of
gpe_vortex_sim.run_simulation() (vortex imprint, then 50 split-step
Fourier steps in the harmonic trap) and the Phase 2 trap release (100
free-expansion steps), and checks the topological charge at each stage.

Run with plain Python, no test framework needed:

    python test_winding_number.py

Expected result: the imprinted vortex carries winding number l = 1,
and that charge survives trap stabilization and the free expansion.
"""

import matplotlib
matplotlib.use("Agg")  # Headless: the simulator imports pyplot, no display needed.

import numpy as np

import gpe_vortex_sim as sim
from winding_number import (
    circulation_around_core,
    total_winding,
    vortex_cores,
)


def relaxed_vortex_state():
    """Phase 1 of run_simulation(): imprint + 50 trap steps."""
    N, L, dx, dt, steps, X, Y, R, Theta, psi, g = sim.initialize_simulation()
    V_trap = sim.calculate_potential(X, Y, trap_on=True)
    for _ in range(50):
        psi = sim.split_step_fourier(psi, V_trap, g, dx, dt)
    return X, Y, psi, g, dx, dt


def main():
    # 1. Freshly imprinted state, before any evolution.
    N, L, dx, dt, steps, X, Y, R, Theta, psi0, g = sim.initialize_simulation()
    w0 = total_winding(psi0)
    print(f"Imprinted state: total winding = {w0}")
    assert w0 == 1, f"expected winding 1, got {w0}"

    # 2. Relaxed vortex state after Phase 1 trap stabilization.
    X, Y, psi, g, dx, dt = relaxed_vortex_state()
    cores = vortex_cores(psi)
    w = total_winding(psi)
    print(f"Relaxed state (Phase 1): total winding = {w}")
    print(f"Vortex cores found (row, col, charge): {cores}")
    assert w == 1, f"expected winding 1, got {w}"
    assert len(cores) == 1 and cores[0][2] == 1, (
        f"expected exactly one +1 core, got {cores}"
    )

    # 3. Circulation around the core at three radii (Phase 1 state).
    for radius in (0.5, 1.0, 2.0):
        circ = circulation_around_core(psi, X, Y, center=(0.0, 0.0),
                                       radius=radius)
        print(f"Circulation / (2*pi) at r = {radius} um: {circ:.4f}")
        assert abs(circ - 1.0) < 0.05, (
            f"circulation {circ:.4f} not ~1 at r = {radius} um"
        )

    # 4. Charge conservation through the Phase 2 trap release (free expansion).
    V_free = sim.calculate_potential(X, Y, trap_on=False)
    for _ in range(100):
        psi = sim.split_step_fourier(psi, V_free, g, dx, dt)
    w_free = total_winding(psi)
    circ_free = circulation_around_core(psi, X, Y, center=(0.0, 0.0),
                                        radius=1.0)
    print(f"After trap release (Phase 2): total winding = {w_free}")
    print(f"Circulation / (2*pi) at r = 1.0 um after release: {circ_free:.4f}")
    assert w_free == 1, f"expected winding 1 after release, got {w_free}"
    assert abs(circ_free - 1.0) < 0.05, (
        f"circulation {circ_free:.4f} not ~1 after release"
    )

    # 5. Control: a vortex-free Gaussian has zero winding everywhere.
    psi_plain = np.exp(-(X**2 + Y**2) / 4.0)
    psi_plain = psi_plain / np.sqrt(np.sum(np.abs(psi_plain)**2))
    w_plain = total_winding(psi_plain)
    print(f"Vortex-free control: total winding = {w_plain}")
    assert w_plain == 0, f"expected winding 0, got {w_plain}"

    print("All winding number checks passed: l = 1 confirmed.")


if __name__ == "__main__":
    main()
