"""Band structure charts in notebooks.

Kept apart from `plot.py`, which imports pymatgen's phase diagram module at load time; that module
needs tqdm, which JupyterLite does not install.

Uses matplotlib so that the figure can be saved to PNG, PDF or SVG with `figure.savefig` in any
environment, JupyterLite included, without a browser-based exporter.
"""

from typing import Optional, Sequence, Tuple

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from ....core.entity.property.band_structure_analysis import BandStructure

# TODO: move this to Prove

FIGURE_SIZE = (8.0, 6.0)
SPECIAL_POINT_LINE = {"color": "black", "linewidth": 1.0}
FERMI_LEVEL_LINE = {"color": "black", "linewidth": 1.0, "linestyle": "--"}
BAND_LINE_WIDTH = 1.5


def plot_band_structure(
    band_structure: BandStructure,
    special_points: Sequence[Tuple[int, str]] = (),
    energy_range: Optional[Tuple[float, float]] = None,
    title: str = "",
    figure_size: Tuple[float, float] = FIGURE_SIZE,
    show_zero_energy_line: bool = True,
) -> Figure:
    """One line per band and method along the k-point path, with one legend entry per method.

    The figure is not registered with pyplot, so it is shown once when returned from a notebook cell and
    can be saved with `save_matplotlib_figure_as_png(figure, "bands.png")` (150 dots per inch by default)
    or shown with `display_matplotlib_figure(figure)`.

    Args:
        band_structure: Band structure to plot, usually aligned with `align_to_valence_band_maximum`
            so that the dashed line at 0 eV marks the valence band maximum.
        special_points: (k-point index, label) of each high-symmetry point, e.g. [(0, "L"), (43, "Γ")].
        energy_range: (minimum, maximum) of the energy axis (eV); all bands are shown when omitted.
        title: Figure title.
        figure_size: Width and height of the figure in inches.
        show_zero_energy_line: Draw the dashed line at 0 eV; turn it off when the energies are not aligned to a
            reference, e.g. for a metal plotted with absolute energies.
    """
    figure = Figure(figsize=figure_size)
    axes = figure.subplots()
    for method_index, method in enumerate(band_structure.energies_by_method):
        add_method_lines(axes, band_structure, method, f"C{method_index}")
    add_special_points(axes, band_structure, special_points)
    if show_zero_energy_line:
        axes.axhline(0, **FERMI_LEVEL_LINE)
    axes.set_xlim(band_structure.kpoint_path_distances[0], band_structure.kpoint_path_distances[-1])
    if energy_range is not None:
        axes.set_ylim(*energy_range)
    axes.set_xlabel("Wavevector")
    axes.set_ylabel("Energy (eV)")
    axes.set_title(title)
    axes.legend()
    return figure


def add_method_lines(axes: Axes, band_structure: BandStructure, method: str, color: str) -> None:
    """Draw a line per band of one method, labelling only the first so the legend has one entry per method."""
    energies = band_structure.energies_by_method[method]
    for band_index in range(len(band_structure.band_numbers)):
        axes.plot(
            band_structure.kpoint_path_distances,
            energies[band_index],
            color=color,
            linewidth=BAND_LINE_WIDTH,
            label=method if band_index == 0 else None,
        )


def add_special_points(axes: Axes, band_structure: BandStructure, special_points: Sequence[Tuple[int, str]]) -> None:
    """Label the high-symmetry points on the x axis and mark the interior ones with vertical lines."""
    if not special_points:
        return
    positions = [float(band_structure.kpoint_path_distances[index]) for index, _ in special_points]
    axes.set_xticks(positions, [label for _, label in special_points])
    path_start, path_end = band_structure.kpoint_path_distances[[0, -1]]
    for position in positions:
        if path_start < position < path_end:
            axes.axvline(position, **SPECIAL_POINT_LINE)
