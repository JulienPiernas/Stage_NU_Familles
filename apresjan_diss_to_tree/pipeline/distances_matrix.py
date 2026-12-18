import numpy as np


def load_distance_matrix_from_text(path):
    """Load a labeled triangular or symmetric dissimilarity matrix from a text file."""
    rows = []
    for line_number, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), 1
    ):
        fields = line.split()
        if not fields:
            continue
        try:
            distances = [float(value) for value in fields[1:]]
        except ValueError as error:
            raise ValueError(
                f"Invalid distance on line {line_number} of {path}"
            ) from error
        rows.append((fields[0], distances, line_number))

    names = [name for name, _, _ in rows]
    n = len(rows)
    row_lengths = [len(distances) for _, distances, _ in rows]
    if row_lengths == list(range(1, n + 1)):
        layout = "lower"
    elif row_lengths == list(range(n, 0, -1)):
        layout = "upper"
    elif row_lengths == [n] * n:
        layout = "symmetric"
    else:
        raise ValueError(
            f"Expected a lower-triangular, upper-triangular, or square "
            f"matrix in {path}"
        )

    if layout == "symmetric":
        matrix = [distances for _, distances, _ in rows]
        for i in range(n):
            for j in range(i + 1, n):
                if matrix[i][j] != matrix[j][i]:
                    raise ValueError(
                        f"Matrix is not symmetric at lines "
                        f"{rows[i][2]} and {rows[j][2]} of {path}"
                    )
    else:
        matrix = [[0] * n for _ in range(n)]
        for i, (_, distances, _) in enumerate(rows):
            if layout == "lower":
                for j, distance in enumerate(distances):
                    matrix[i][j] = distance
                    matrix[j][i] = distance
            else:
                for offset, distance in enumerate(distances):
                    j = i + offset
                    matrix[i][j] = distance
                    matrix[j][i] = distance

    return names, matrix


def distances_matrix_from_data(data):
    "Caluclates a matrix containing euclidian distance of a certain nnumber of the quantitative data"
    n = len(data)
    DM = np.zeros((n, n))
    for x in range(n):
        for y in range(n):
            DM[x][y] = int(np.linalg.norm(data[x] - data[y]) * 100)
    return DM
