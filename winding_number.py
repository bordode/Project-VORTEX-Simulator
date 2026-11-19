"""Topological winding number calculation for Project VORTEX.

A vortex in a Bose-Einstein condensate is a topological defect: the phase
phi of the condensate wavefunction winds by an integer multiple of 2*pi
around the vortex core. The winding number (topological charge) is

    l = (1 / 2*pi) * contour integral of grad(phi) . dl

and is quantized: l = 0, +/-1, +/-2, ... . The simulator imprints a
singly charged vortex (l = 1), and this module checks that claim
numerically, in two independent ways:

1. Plaquette phase circulation: for every elementary 2x2 cell of the
   grid, the wrapped phase differences around the four edges are summed
   and divided by 2*pi. A cell enclosing a vortex core returns +/-1;
   every other cell returns 0. Summing over all cells gives the total
   topological charge of the state.
2. Circulation around a circle: the phase is sampled along a circular
   path of a chosen radius around the core, the wrapped differences are
   summed, and the result is divided by 2*pi. This is the discrete form
   of the contour integral in the definition above.

Both methods use only the wavefunction produced by gpe_vortex_sim.py and
make no change to the simulation itself.

A note on the plaquette scan: the phase of the wavefunction is only
meaningful where the condensate actually is. Far out in the tail of the
cloud the density is essentially zero, so the phase there is numerical
noise and the plaquette sum picks up spurious windings. The plaquette
functions therefore ignore cells whose four corners all sit below a
density floor (by default 10^-3 of the peak density). The circulation
method needs no such floor: its path runs through the dense part of the
cloud, well inside the condensate.
"""

import numpy as np


def _wrapped_diff(a, b):
    """Phase difference (b - a), wrapped into (-pi, pi]."""
    return (b - a + np.pi) % (2 * np.pi) - np.pi


def plaquette_winding(psi, density_floor=1e-3):
    """Integer winding number of every elementary grid plaquette.

    Returns an integer array of shape (N-1, M-1) for a wavefunction on an
    N x M grid. Entry (i, j) is the winding of the plaquette with corners
    (i, j), (i, j+1), (i+1, j+1), (i+1, j): +1 or -1 if the plaquette
    encloses a vortex core, 0 otherwise.

    Plaquettes whose lowest corner density is below `density_floor`
    times the peak density are set to 0: where there is no condensate
    the phase carries no information, and counting those cells would
    report windings from numerical noise in the empty tail of the cloud.
    Pass density_floor=0 to disable the mask.
    """
    phase = np.angle(psi)
    # Wrapped phase steps along x (columns) and y (rows).
    dx_phase = _wrapped_diff(phase[:, :-1], phase[:, 1:])   # shape (N, M-1)
    dy_phase = _wrapped_diff(phase[:-1, :], phase[1:, :])   # shape (N-1, M)
    # Circulation around each plaquette, counter-clockwise:
    # bottom edge + right edge - top edge - left edge.
    circulation = (
        dx_phase[:-1, :]
        + dy_phase[:, 1:]
        - dx_phase[1:, :]
        - dy_phase[:, :-1]
    )
    winding = np.rint(circulation / (2 * np.pi)).astype(int)
    if density_floor:
        density = np.abs(psi) ** 2
        # Lowest corner density of each plaquette.
        min_corner = np.minimum(
            np.minimum(density[:-1, :-1], density[:-1, 1:]),
            np.minimum(density[1:, :-1], density[1:, 1:]),
        )
        winding = np.where(
            min_corner >= density_floor * density.max(), winding, 0
        )
    return winding


def total_winding(psi, density_floor=1e-3):
    """Total topological charge of the state: the sum over all plaquettes."""
    return int(np.sum(plaquette_winding(psi, density_floor=density_floor)))


def vortex_cores(psi, density_floor=1e-3):
    """Locate every vortex core as a list of (row, col, charge) triples.

    Each entry names the upper-left grid index of a plaquette with
    nonzero winding, and the integer charge (+1 or -1) it encloses.
    """
    winding = plaquette_winding(psi, density_floor=density_floor)
    rows, cols = np.nonzero(winding)
    return [
        (int(i), int(j), int(winding[i, j]))
        for i, j in zip(rows, cols)
    ]


def circulation_around_core(psi, X, Y, center=(0.0, 0.0), radius=1.0,
                            n_points=720):
    """Circulation (1/2*pi) * integral of grad(phi) . dl around a circle.

    Samples the phase at `n_points` evenly spaced points on a circle of
    the given `radius` (same units as X and Y) centred on `center`, sums
    the wrapped phase steps around the loop, and divides by 2*pi.

    Returns a float: ~1.0 for a singly charged vortex enclosed by the
    circle, ~0.0 if no vortex is enclosed. The result is not rounded, so
    it shows how close the discrete circulation comes to the integer.
    """
    phase = np.angle(psi)
    dx = X[0, 1] - X[0, 0]
    dy = Y[1, 0] - Y[0, 0]
    x0 = X[0, 0]
    y0 = Y[0, 0]
    n_rows, n_cols = phase.shape

    angles = np.linspace(0, 2 * np.pi, n_points, endpoint=False)
    total = 0.0
    previous = None
    first = None
    for theta in angles:
        x = center[0] + radius * np.cos(theta)
        y = center[1] + radius * np.sin(theta)
        j = int(round((x - x0) / dx))
        i = int(round((y - y0) / dy))
        i = min(max(i, 0), n_rows - 1)
        j = min(max(j, 0), n_cols - 1)
        value = phase[i, j]
        if previous is None:
            first = value
        else:
            total += _wrapped_diff(previous, value)
        previous = value
    total += _wrapped_diff(previous, first)  # close the loop
    return total / (2 * np.pi)
