"""Compares band structures of different methods on a shared k-point path, e.g. mean-field (DFT) and GW
bands from BerkeleyGW: parsing, high-symmetry points, alignment of each method to its own valence band
maximum (VBM), and band gaps per method. Single-job parsing for the platform is done by express.

No display. Kept apart from `analysis.py`, whose pymatgen phase diagram import needs tqdm, which JupyterLite
does not install.

Reads `bandstructure.dat` from BerkeleyGW's `inteqp.x` (GW corrections interpolated onto a fine k-point
path), with rows band by band, each over the k-points in path order:

    spin, band, kx, ky, kz, E_mean_field, E_quasiparticle, E_quasiparticle - E_mean_field

k-points are Cartesian (1/bohr), energies in eV; one spin channel is read at a time. The number of valence
bands, needed for the VBM and band gaps, is `number_val_bands_fine` in `inteqp.inp`.

The file does not label high-symmetry points, so, as in Quantum ESPRESSO's `bands.x`, they are the first and
last k-points and every k-point where the path changes direction; a corner on a straight line is missed.
They are best found from `eqp.dat`, which `inteqp.x` writes with the same k-points in crystal coordinates and 9
decimals: the 5 decimals of `bandstructure.dat` give false corners on a dense path. `eqp.dat` has a header line
per k-point, followed by one row per spin and band:

    kx, ky, kz, number of rows
    spin, band, E_mean_field, E_quasiparticle
"""

import io
import re
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

import numpy as np

MEAN_FIELD_METHOD = "mean-field"
QUASIPARTICLE_METHOD = "GW"

INTEQP_SPIN_COLUMN = 0
INTEQP_BAND_COLUMN = 1
INTEQP_KPOINT_COLUMNS = slice(2, 5)
INTEQP_MEAN_FIELD_ENERGY_COLUMN = 5
INTEQP_QUASIPARTICLE_ENERGY_COLUMN = 6

# Columns of the header line of each k-point in eqp.dat
EQP_KPOINT_COLUMNS = slice(0, 3)
EQP_NUMBER_OF_ROWS_COLUMN = 3

# inteqp.inp keyword: number of valence bands interpolated onto the fine k-points. inteqp.x writes them to
# bandstructure.dat as the lowest bands listed, so the highest valence band is the n-th lowest band listed.
_NUMBER_OF_VALENCE_BANDS_PATTERN = re.compile(r"^\s*number_val_bands_fine\s+(\d+)", re.MULTILINE)

# A k-point is a corner of the path when the cosine of the angle between the steps into and out of it differs
# from 1 by more than this; the tolerance of Quantum ESPRESSO's bands.x.
DIRECTION_CHANGE_TOLERANCE = 1e-4


class BandStructure(NamedTuple):
    """Band energies of one or more methods on a shared k-point path.

    Attributes:
        kpoints: Cartesian k-points of shape (number of k-points, 3), in path order.
        kpoint_path_distances: Cumulative distance along the path at each k-point, starting at 0.
        band_numbers: Band number of each row of the energy arrays, in ascending order.
        energies_by_method: Energies (eV) of shape (number of bands, number of k-points), keyed by method name.
    """

    kpoints: np.ndarray
    kpoint_path_distances: np.ndarray
    band_numbers: np.ndarray
    energies_by_method: Dict[str, np.ndarray]


def get_kpoint_path_distances(kpoints: np.ndarray) -> np.ndarray:
    """Cumulative distance along a k-point path, the x axis of a band structure plot.

    Args:
        kpoints: Cartesian k-points of shape (number of k-points, 3), in path order.

    Returns:
        Distances of shape (number of k-points,), with 0 at the first k-point.
    """
    steps = np.linalg.norm(np.diff(kpoints, axis=0), axis=1)
    return np.concatenate(([0.0], np.cumsum(steps)))


def is_direction_change(
    incoming_step: np.ndarray, outgoing_step: np.ndarray, tolerance: float = DIRECTION_CHANGE_TOLERANCE
) -> bool:
    """Whether a k-point path turns between two consecutive steps of non-zero length.

    Args:
        incoming_step: Step into the k-point.
        outgoing_step: Step out of the k-point.
        tolerance: Largest difference of the cosine of the angle between the steps from 1 that counts as straight.
    """
    cosine = np.dot(incoming_step, outgoing_step) / (np.linalg.norm(incoming_step) * np.linalg.norm(outgoing_step))
    return bool(abs(cosine - 1.0) > tolerance)


def get_high_symmetry_kpoint_indices(kpoints: np.ndarray, tolerance: float = DIRECTION_CHANGE_TOLERANCE) -> List[int]:
    """Indices of the corners of a k-point path: the first and last k-points and every k-point where it turns.

    Zero-length steps (repeated k-points) are skipped, so a repeated corner is found once.

    Args:
        kpoints: k-points of shape (number of k-points, 3), in path order, in Cartesian or crystal coordinates:
            a straight line is straight in both.
        tolerance: See `is_direction_change`.

    Returns:
        Corner indices in ascending order.
    """
    steps = np.diff(kpoints, axis=0)
    nonzero_step_indices = [index for index, step in enumerate(steps) if np.linalg.norm(step) > 0]
    corner_indices = {0, len(kpoints) - 1}
    for incoming_index, outgoing_index in zip(nonzero_step_indices, nonzero_step_indices[1:]):
        if is_direction_change(steps[incoming_index], steps[outgoing_index], tolerance):
            corner_indices.add(outgoing_index)
    return sorted(corner_indices)


def get_high_symmetry_points(
    band_structure: BandStructure, labels: Sequence[str] = (), crystal_kpoints: Optional[np.ndarray] = None
) -> List[Tuple[int, str]]:
    """(k-point index, label) of each corner of the band structure's k-point path, for `plot_band_structure`.

    Args:
        band_structure: Band structure whose k-points to search.
        labels: Names of the corners in path order, e.g. ["L", "Γ", "X"]. Used only if there are as many labels
            as corners found; otherwise every corner gets an empty label.
        crystal_kpoints: The same k-points from `parse_eqp_crystal_kpoints`, to find the corners from; the less
            precise k-points of the band structure are used when omitted.
    """
    kpoints = band_structure.kpoints if crystal_kpoints is None else crystal_kpoints
    if len(kpoints) != len(band_structure.kpoints):
        raise ValueError(f"{len(kpoints)} crystal k-points given for {len(band_structure.kpoints)} in the bands.")
    corner_indices = get_high_symmetry_kpoint_indices(kpoints)
    if len(labels) != len(corner_indices):
        labels = [""] * len(corner_indices)
    return list(zip(corner_indices, labels))


def parse_inteqp_band_structure(content: str, spin: int = 1) -> BandStructure:
    """Build a band structure from the text of an `inteqp.x` `bandstructure.dat` file.

    Args:
        content: Text of the file; lines starting with "#" are ignored.
        spin: Spin channel to keep (1 or 2).

    Returns:
        BandStructure with the MEAN_FIELD_METHOD and QUASIPARTICLE_METHOD energies.
    """
    data = np.loadtxt(io.StringIO(content), ndmin=2)
    data = data[data[:, INTEQP_SPIN_COLUMN] == spin]
    if len(data) == 0:
        raise ValueError(f"No rows for spin {spin} in the band structure file.")
    # Stable sort by band keeps each band's k-points in path order.
    data = data[np.argsort(data[:, INTEQP_BAND_COLUMN], kind="stable")]
    band_numbers = np.unique(data[:, INTEQP_BAND_COLUMN]).astype(int)
    first_band_rows = data[data[:, INTEQP_BAND_COLUMN] == band_numbers[0]]
    shape = (len(band_numbers), len(first_band_rows))
    if shape[0] * shape[1] != len(data):
        raise ValueError("Every band must be given on the same k-points.")
    kpoints = first_band_rows[:, INTEQP_KPOINT_COLUMNS]
    return BandStructure(
        kpoints=kpoints,
        kpoint_path_distances=get_kpoint_path_distances(kpoints),
        band_numbers=band_numbers,
        energies_by_method={
            MEAN_FIELD_METHOD: data[:, INTEQP_MEAN_FIELD_ENERGY_COLUMN].reshape(shape),
            QUASIPARTICLE_METHOD: data[:, INTEQP_QUASIPARTICLE_ENERGY_COLUMN].reshape(shape),
        },
    )


def parse_eqp_crystal_kpoints(content: str) -> np.ndarray:
    """K-points of an `inteqp.x` `eqp.dat` file, in crystal coordinates and path order.

    Args:
        content: Text of the file.

    Returns:
        K-points of shape (number of k-points, 3), the same ones as in `bandstructure.dat`.
    """
    # Header lines and energy rows both have four columns, so the file reads as one table.
    lines = np.loadtxt(io.StringIO(content), ndmin=2)
    if len(lines) == 0:
        raise ValueError("No k-points in the eqp.dat file.")
    number_of_rows = int(lines[0, EQP_NUMBER_OF_ROWS_COLUMN])
    headers = lines[:: number_of_rows + 1]
    is_complete = len(lines) == len(headers) * (number_of_rows + 1)
    if not is_complete or np.any(headers[:, EQP_NUMBER_OF_ROWS_COLUMN] != number_of_rows):
        raise ValueError("Every k-point in the eqp.dat file must have the same number of energies.")
    return headers[:, EQP_KPOINT_COLUMNS]


def read_number_of_valence_bands(inteqp_input_content: str) -> int:
    """Number of valence bands in the band structure: `number_val_bands_fine` of an `inteqp.x` input file.

    Args:
        inteqp_input_content: Text of inteqp.inp.
    """
    match = _NUMBER_OF_VALENCE_BANDS_PATTERN.search(inteqp_input_content)
    if match is None:
        raise ValueError("number_val_bands_fine not found in the inteqp input.")
    return int(match.group(1))


def get_valence_band_index(band_structure: BandStructure, number_of_valence_bands: int) -> int:
    """Row of the highest valence band in the energy arrays: the n-th lowest band listed.

    Works whether the band numbers count from the lowest band of the system or from the lowest band listed.

    Args:
        band_structure: Band structure whose lowest bands are its valence bands, as inteqp.x writes them.
        number_of_valence_bands: Number of valence bands in the band structure (`number_val_bands_fine`).
    """
    number_of_bands = len(band_structure.band_numbers)
    if not 0 < number_of_valence_bands < number_of_bands:
        raise ValueError(
            f"{number_of_valence_bands} valence bands and at least one conduction band are needed for the band edges; "
            f"the band structure has {number_of_bands} bands."
        )
    return number_of_valence_bands - 1


def align_to_valence_band_maximum(band_structure: BandStructure, number_of_valence_bands: int) -> BandStructure:
    """Shift each method's energies so that its own valence band maximum is at 0 eV.

    Args:
        band_structure: Band structure to shift.
        number_of_valence_bands: Number of occupied bands.

    Returns:
        A new BandStructure; the input is left unchanged.
    """
    valence_band_index = get_valence_band_index(band_structure, number_of_valence_bands)
    aligned_energies = {
        method: energies - np.max(energies[valence_band_index])
        for method, energies in band_structure.energies_by_method.items()
    }
    return band_structure._replace(energies_by_method=aligned_energies)


def get_band_gaps(band_structure: BandStructure, number_of_valence_bands: int) -> Dict[str, float]:
    """Band gap of each method along the path: conduction band minimum minus valence band maximum.

    Args:
        band_structure: Band structure to analyze.
        number_of_valence_bands: Number of occupied bands.

    Returns:
        Band gap (eV) keyed by method name; zero or negative where the bands overlap, as in a metal.
    """
    valence_band_index = get_valence_band_index(band_structure, number_of_valence_bands)
    return {
        method: float(np.min(energies[valence_band_index + 1]) - np.max(energies[valence_band_index]))
        for method, energies in band_structure.energies_by_method.items()
    }


def has_band_gap(band_structure: BandStructure, number_of_valence_bands: int) -> bool:
    """Whether every method has a positive band gap along the path; False for a metal or semimetal.

    Args:
        band_structure: Band structure to analyze.
        number_of_valence_bands: Number of valence bands in the band structure.
    """
    return all(band_gap > 0 for band_gap in get_band_gaps(band_structure, number_of_valence_bands).values())
