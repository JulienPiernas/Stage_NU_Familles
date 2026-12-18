from distances_matrix import load_distance_matrix_from_text
import pytest


@pytest.mark.parametrize(
    "contents",
    [
        "A 0\nB 1.5 0\nC 2 3.25 0\n",
        "A 0 1.5 2\nB 0 3.25\nC 0\n",
        "A 0 1.5 2\nB 1.5 0 3.25\nC 2 3.25 0\n",
    ],
    ids=["lower-triangular", "upper-triangular", "symmetric"],
)
def test_load_distance_matrix_from_text_supports_matrix_layouts(tmp_path, contents):
    matrix_file = tmp_path / "matrix.mat"
    matrix_file.write_text(contents, encoding="utf-8")

    assert load_distance_matrix_from_text(matrix_file) == (
        ["A", "B", "C"],
        [
            [0, 1.5, 2.0],
            [1.5, 0, 3.25],
            [2.0, 3.25, 0],
        ],
    )


def test_load_distance_matrix_from_text_rejects_non_symmetric_square_matrix(tmp_path):
    matrix_file = tmp_path / "matrix.mat"
    matrix_file.write_text("A 0 1\nB 2 0\n", encoding="utf-8")

    with pytest.raises(ValueError, match="not symmetric"):
        load_distance_matrix_from_text(matrix_file)
