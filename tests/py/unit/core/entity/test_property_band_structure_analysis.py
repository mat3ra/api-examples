"""Unit tests for band structure parsing and analysis."""

import numpy as np
import pytest
from mat3ra.notebooks_utils.core.entity.property.band_structure_analysis import (
    MEAN_FIELD_METHOD,
    QUASIPARTICLE_METHOD,
    align_to_valence_band_maximum,
    get_band_gaps,
    get_high_symmetry_kpoint_indices,
    get_high_symmetry_points,
    get_kpoint_path_distances,
    get_valence_band_index,
    has_band_gap,
    parse_eqp_crystal_kpoints,
    parse_inteqp_band_structure,
    read_number_of_valence_bands,
)

# Three k-points along a bent path of two steps, each of length 0.5.
KPOINTS = np.array([[0.0, 0.0, 0.0], [0.5, 0.0, 0.0], [0.5, 0.5, 0.0]])
EXPECTED_DISTANCES = np.array([0.0, 0.5, 1.0])

# Mean-field and quasiparticle energies (eV), shape (bands, k-points), for bands 1-3.
MEAN_FIELD_ENERGIES = np.array([[-5.0, -4.0, -3.0], [1.0, 2.0, 1.5], [3.0, 2.5, 4.0]])
QUASIPARTICLE_ENERGIES = np.array([[-5.5, -4.5, -3.5], [0.5, 1.5, 1.0], [3.5, 3.0, 4.5]])
NUMBER_OF_VALENCE_BANDS = 2

# Default k-path of a face-centered cubic Brillouin zone in the web application (AFLOW, made's
# reciprocal_paths.json): Γ-X-W-K-Γ-L-U-W-L | U-X, 10 steps between corners, as a Quantum ESPRESSO crystal_b
# k-path expands it. pw.x walks straight across the L | U jump, so both of its ends are corners too.
# Cartesian coordinates in units of 2 pi / a.
FCC_SYMMETRY_POINTS = {
    "Γ": [0.0, 0.0, 0.0],
    "X": [0.0, 1.0, 0.0],
    "W": [0.5, 1.0, 0.0],
    "K": [0.75, 0.75, 0.0],
    "L": [0.5, 0.5, 0.5],
    "U": [0.25, 1.0, 0.25],
}
FCC_PATH_LABELS = ["Γ", "X", "W", "K", "Γ", "L", "U", "W", "L", "U", "X"]
FCC_PATH_CORNERS = np.array([FCC_SYMMETRY_POINTS[label] for label in FCC_PATH_LABELS])
FCC_PATH_STEPS = [10] * (len(FCC_PATH_LABELS) - 1)
FCC_PATH_CORNER_INDICES = list(range(0, 101, 10))
# Steps between corners at which the 5 decimals of bandstructure.dat give false corners
DENSE_PATH_STEPS = 700


def build_inteqp_content(spin: int = 1) -> str:
    """Text of an `inteqp.x` bandstructure.dat with the rows ordered band by band, k-points fastest."""
    lines = ["# spin band kx ky kz emf eqp eqp-emf"]
    for band_index in range(MEAN_FIELD_ENERGIES.shape[0]):
        for kpoint_index, kpoint in enumerate(KPOINTS):
            mean_field = MEAN_FIELD_ENERGIES[band_index, kpoint_index]
            quasiparticle = QUASIPARTICLE_ENERGIES[band_index, kpoint_index]
            values = [spin, band_index + 1, *kpoint, mean_field, quasiparticle, quasiparticle - mean_field]
            lines.append(" ".join(str(value) for value in values))
    return "\n".join(lines)


def build_eqp_content(crystal_kpoints: np.ndarray, number_of_bands: int = 2) -> str:
    """Text of an `inteqp.x` eqp.dat: a header line per k-point, then one row per band."""
    lines = []
    for kpoint in crystal_kpoints:
        lines.append(" ".join(f"{value:.9f}" for value in kpoint) + f" {number_of_bands}")
        lines.extend(f"1 {band_index + 1} {band_index}.0 {band_index}.5" for band_index in range(number_of_bands))
    return "\n".join(lines)


def build_kpoint_path(corners: np.ndarray, steps: list) -> np.ndarray:
    """K-points evenly spaced between consecutive corners, each corner given once, as pw.x expands crystal_b."""
    segments = [
        start + (end - start) * np.arange(number_of_steps)[:, np.newaxis] / number_of_steps
        for start, end, number_of_steps in zip(corners, corners[1:], steps)
    ]
    return np.vstack([*segments, corners[-1:]])


def test_get_kpoint_path_distances_accumulates_step_lengths():
    np.testing.assert_allclose(get_kpoint_path_distances(KPOINTS), EXPECTED_DISTANCES)


def test_parse_inteqp_band_structure_reshapes_bands_by_kpoints():
    band_structure = parse_inteqp_band_structure(build_inteqp_content())
    np.testing.assert_allclose(band_structure.kpoints, KPOINTS)
    np.testing.assert_allclose(band_structure.kpoint_path_distances, EXPECTED_DISTANCES)
    assert band_structure.band_numbers.tolist() == [1, 2, 3]
    np.testing.assert_allclose(band_structure.energies_by_method[MEAN_FIELD_METHOD], MEAN_FIELD_ENERGIES)
    np.testing.assert_allclose(band_structure.energies_by_method[QUASIPARTICLE_METHOD], QUASIPARTICLE_ENERGIES)


def test_parse_inteqp_band_structure_keeps_only_the_requested_spin():
    content = build_inteqp_content(spin=1) + "\n" + build_inteqp_content(spin=2)
    band_structure = parse_inteqp_band_structure(content, spin=2)
    assert band_structure.energies_by_method[MEAN_FIELD_METHOD].shape == MEAN_FIELD_ENERGIES.shape


def test_parse_inteqp_band_structure_rejects_a_missing_spin():
    with pytest.raises(ValueError, match="spin 2"):
        parse_inteqp_band_structure(build_inteqp_content(spin=1), spin=2)


def test_align_to_valence_band_maximum_puts_each_method_vbm_at_zero():
    band_structure = parse_inteqp_band_structure(build_inteqp_content())
    aligned = align_to_valence_band_maximum(band_structure, NUMBER_OF_VALENCE_BANDS)
    for energies in aligned.energies_by_method.values():
        assert np.max(energies[NUMBER_OF_VALENCE_BANDS - 1]) == pytest.approx(0.0)
    np.testing.assert_allclose(band_structure.energies_by_method[MEAN_FIELD_METHOD], MEAN_FIELD_ENERGIES)


def test_get_band_gaps_is_conduction_minimum_minus_valence_maximum():
    band_structure = parse_inteqp_band_structure(build_inteqp_content())
    gaps = get_band_gaps(band_structure, NUMBER_OF_VALENCE_BANDS)
    assert gaps[MEAN_FIELD_METHOD] == pytest.approx(2.5 - 2.0)
    assert gaps[QUASIPARTICLE_METHOD] == pytest.approx(3.0 - 1.5)


def test_get_band_gaps_requires_the_band_above_the_valence_bands():
    band_structure = parse_inteqp_band_structure(build_inteqp_content())
    with pytest.raises(ValueError, match="3 valence bands and at least one conduction band"):
        get_band_gaps(band_structure, number_of_valence_bands=3)


def test_get_high_symmetry_kpoint_indices_finds_the_corners_of_a_path():
    kpoints = build_kpoint_path(FCC_PATH_CORNERS, FCC_PATH_STEPS)
    assert get_high_symmetry_kpoint_indices(kpoints) == FCC_PATH_CORNER_INDICES


def test_get_high_symmetry_kpoint_indices_finds_a_repeated_corner_once():
    kpoints = build_kpoint_path(FCC_PATH_CORNERS, FCC_PATH_STEPS)
    kpoints = np.insert(kpoints, 20, kpoints[20], axis=0)  # repeat the first W
    assert get_high_symmetry_kpoint_indices(kpoints) == [0, 10, *range(21, 102, 10)]


def test_get_high_symmetry_kpoint_indices_of_a_straight_path_are_its_ends():
    kpoints = build_kpoint_path(FCC_PATH_CORNERS[:2], FCC_PATH_STEPS[:1])
    assert get_high_symmetry_kpoint_indices(kpoints) == [0, 10]


def test_get_high_symmetry_points_names_the_corners_with_matching_labels():
    band_structure = parse_inteqp_band_structure(build_inteqp_content())
    assert get_high_symmetry_points(band_structure, ["A", "B", "C"]) == [(0, "A"), (1, "B"), (2, "C")]


def test_get_high_symmetry_points_leaves_corners_unnamed_if_the_labels_do_not_match():
    band_structure = parse_inteqp_band_structure(build_inteqp_content())
    assert get_high_symmetry_points(band_structure, FCC_PATH_LABELS) == [(0, ""), (1, ""), (2, "")]


def test_parse_eqp_crystal_kpoints_reads_the_header_lines():
    np.testing.assert_allclose(parse_eqp_crystal_kpoints(build_eqp_content(KPOINTS)), KPOINTS)


def test_parse_eqp_crystal_kpoints_rejects_an_incomplete_file():
    content = build_eqp_content(KPOINTS).rsplit("\n", 1)[0]
    with pytest.raises(ValueError, match="same number of energies"):
        parse_eqp_crystal_kpoints(content)


def test_get_high_symmetry_points_finds_the_corners_of_a_dense_path_from_crystal_kpoints():
    # The corners are the same in any basis, so the path stands for both files, with the decimals of each
    kpoints = build_kpoint_path(FCC_PATH_CORNERS, [DENSE_PATH_STEPS] * len(FCC_PATH_STEPS))
    band_structure = parse_inteqp_band_structure(build_inteqp_content())._replace(kpoints=np.round(kpoints, 5))
    crystal_kpoints = parse_eqp_crystal_kpoints(build_eqp_content(kpoints))
    points = get_high_symmetry_points(band_structure, FCC_PATH_LABELS, crystal_kpoints)
    expected_indices = [index * DENSE_PATH_STEPS for index in range(len(FCC_PATH_LABELS))]
    assert points == list(zip(expected_indices, FCC_PATH_LABELS))
    # Rounding to the 5 decimals of bandstructure.dat makes the path look bent between the corners
    assert len(get_high_symmetry_points(band_structure)) > len(FCC_PATH_LABELS)


def test_get_high_symmetry_points_rejects_crystal_kpoints_of_another_path():
    band_structure = parse_inteqp_band_structure(build_inteqp_content())
    with pytest.raises(ValueError, match="2 crystal k-points given for 3"):
        get_high_symmetry_points(band_structure, crystal_kpoints=KPOINTS[:2])


def test_read_number_of_valence_bands_reads_the_fine_grid_keyword():
    content = "number_val_bands_coarse 6\nnumber_val_bands_fine 4\nnumber_cond_bands_fine 10\n"
    assert read_number_of_valence_bands(content) == 4


def test_read_number_of_valence_bands_requires_the_keyword():
    with pytest.raises(ValueError, match="number_val_bands_fine"):
        read_number_of_valence_bands("number_val_bands_coarse 4\n")


def test_get_valence_band_index_counts_from_the_lowest_band_listed():
    # Band numbers that count from the lowest band of the system, with bands 1-4 left out of the interpolation
    band_structure = parse_inteqp_band_structure(build_inteqp_content())
    band_structure = band_structure._replace(band_numbers=band_structure.band_numbers + 4)
    assert get_valence_band_index(band_structure, NUMBER_OF_VALENCE_BANDS) == NUMBER_OF_VALENCE_BANDS - 1


def test_has_band_gap_is_true_when_every_method_has_a_gap():
    band_structure = parse_inteqp_band_structure(build_inteqp_content())
    assert has_band_gap(band_structure, NUMBER_OF_VALENCE_BANDS)


def test_has_band_gap_is_false_when_the_bands_overlap_as_in_a_metal():
    band_structure = parse_inteqp_band_structure(build_inteqp_content())
    # The highest valence band of the GW energies rises above the conduction band minimum
    metal_energies = {**band_structure.energies_by_method}
    metal_energies[QUASIPARTICLE_METHOD] = QUASIPARTICLE_ENERGIES + np.array([[0.0], [2.0], [0.0]])
    band_structure = band_structure._replace(energies_by_method=metal_energies)
    assert not has_band_gap(band_structure, NUMBER_OF_VALENCE_BANDS)
