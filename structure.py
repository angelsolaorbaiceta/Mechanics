import math
import operator
import re
from functools import reduce

from geometry import Point, Segment, Vector

# ---------------------------------------------------------------- model


class Node:
    def __init__(self, node_id, position, dx_constrained, dy_constrained):
        self.id = node_id
        self.position = position
        self.loads = []
        self.dx_constrained = dx_constrained
        self.dy_constrained = dy_constrained
        self.disp = None  # displacement Vector, set by Structure.solve()

    @property
    def is_constrained(self):
        return self.dx_constrained or self.dy_constrained

    @property
    def net_load(self):
        return reduce(operator.add, self.loads, Vector(0, 0))

    def displaced_pos(self, scale=1):
        return self.position.displaced(self.disp, scale)


class Bar:
    def __init__(self, bar_id, start, end, section, young):
        self.id = bar_id
        self.start = start
        self.end = end
        self.section = section  # cross-section area A
        self.young = young  # Young's modulus E

    @property
    def original_geometry(self):
        return Segment(self.start.position, self.end.position)

    def final_geometry(self, disp_scale=1):
        return Segment(
            self.start.displaced_pos(disp_scale), self.end.displaced_pos(disp_scale)
        )

    @property
    def length(self):
        return self.original_geometry.length

    def stiffness_matrix(self):
        # 4x4 matrix in global coordinates, dofs: [start x, start y, end x, end y]
        direction = self.original_geometry.direction_vector
        eal = self.young * self.section / self.length
        c, s = direction.cosine, direction.sine
        cc, ss, sc = (c**2) * eal, (s**2) * eal, (s * c) * eal
        return [
            [cc, sc, -cc, -sc],
            [sc, ss, -sc, -ss],
            [-cc, -sc, cc, sc],
            [-sc, -ss, sc, ss],
        ]

    # Results (only valid after solving)

    @property
    def elongation(self):
        return self.final_geometry().length - self.length

    @property
    def strain(self):
        return self.elongation / self.length

    @property
    def stress(self):
        return self.young * self.strain  # Hooke's law

    @property
    def force(self):
        return self.stress * self.section

    def has_node(self, node):
        return node is self.start or node is self.end

    def force_on(self, node):
        # Tension (positive force) pulls each end node towards the other one
        if node is self.start:
            vector = self.start.displaced_pos() - self.end.displaced_pos()
        else:
            vector = self.end.displaced_pos() - self.start.displaced_pos()
        return vector.with_length(self.force)


# -------------------------------------------------------------- solving


class Structure:
    def __init__(self, nodes, bars):
        self.nodes = nodes
        self.bars = bars

    def solve(self):
        # Each node has two degrees of freedom (dofs): x and y displacement
        dofs = {node.id: (2 * i, 2 * i + 1) for i, node in enumerate(self.nodes)}
        size = 2 * len(self.nodes)
        matrix = [[0] * size for _ in range(size)]
        vector = [0] * size

        # Stiffness matrix K: add each bar's matrix into its nodes' dofs
        for bar in self.bars:
            bar_matrix = bar.stiffness_matrix()
            bar_dofs = dofs[bar.start.id] + dofs[bar.end.id]
            for row, row_dof in enumerate(bar_dofs):
                for col, col_dof in enumerate(bar_dofs):
                    matrix[row_dof][col_dof] += bar_matrix[row][col]

        # Load vector F
        for node in self.nodes:
            load = node.net_load
            dof_x, dof_y = dofs[node.id]
            vector[dof_x] += load.u
            vector[dof_y] += load.v

        # Supports: a constrained dof has zero displacement
        for node in self.nodes:
            dof_x, dof_y = dofs[node.id]
            for dof, constrained in ((dof_x, node.dx_constrained), (dof_y, node.dy_constrained)):
                if constrained:
                    for i in range(size):
                        matrix[dof][i] = 1 if i == dof else 0
                    for i in range(size):
                        matrix[i][dof] = 1 if i == dof else 0
                    vector[dof] = 0

        # Solve K·u = F for the displacements u
        disps = cholesky_solve(matrix, vector)
        for node in self.nodes:
            dof_x, dof_y = dofs[node.id]
            node.disp = Vector(disps[dof_x], disps[dof_y])

    def reaction(self, node):
        # Support force = what is needed to balance the bar forces and loads
        if not node.is_constrained:
            return Vector(0, 0)
        forces = [bar.force_on(node) for bar in self.bars if bar.has_node(node)]
        if node.loads:
            forces.append(node.net_load.opposite())
        net = reduce(operator.add, forces)
        return Vector(
            net.u if node.dx_constrained else 0.0,
            net.v if node.dy_constrained else 0.0,
        )


def cholesky_solve(a, b):
    # Factor A = L·Lᵀ, then solve L·y = b (forward) and Lᵀ·x = y (backward).
    # Plain loops (not sum()) so floats are added in the same order as the book.
    n = len(b)
    low = [[0] * n for _ in range(n)]
    for i in range(n):
        sq_sum = 0
        for j in range(i + 1):
            if i == j:
                low[i][j] = math.sqrt(a[i][j] - sq_sum)
            else:
                non_diag_sum = 0
                for k in range(j):
                    non_diag_sum += low[i][k] * low[j][k]
                value = (a[i][j] - non_diag_sum) / low[j][j]
                sq_sum += value * value
                low[i][j] = value

    y = [0] * n
    for i in range(n):
        acc = 0.0
        for j in range(i):
            acc += low[i][j] * y[j]
        y[i] = (b[i] - acc) / low[i][i]

    x = [0] * n
    for i in range(n - 1, -1, -1):
        acc = 0.0
        for j in range(i + 1, n):
            acc += low[j][i] * x[j]  # low[j][i] is Lᵀ[i][j]
        x[i] = (y[i] - acc) / low[i][i]
    return x


# -------------------------------------------------------------- parsing

NODE_RE = re.compile(r"(\d+)\s*:\s*\(([\d\s\.,\-]+)\)\s*\(([xy]{0,2})\)")
LOAD_RE = re.compile(r"(\d+)\s*->\s*\(([\d\s\.,\-]+)\)")
BAR_RE = re.compile(r"(\d+)\s*:\s*\((\d+)\s*->\s*(\d+)\)\s*([\d\.]+)\s+([\d\.]+)")


def parse_structure(lines):
    nodes, loads, bars = {}, [], []
    section = None

    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        header = re.match(r"nodes|loads|bars", line)
        if header:
            section = header.group()
        elif section == "nodes":
            node_id, pos, constraints = match_or_fail(NODE_RE, line, "node").groups()
            x, y = [float(n) for n in pos.split(",")]
            node = Node(int(node_id), Point(x, y), "x" in constraints, "y" in constraints)
            nodes[node.id] = node
        elif section == "loads":
            node_id, vec = match_or_fail(LOAD_RE, line, "load").groups()
            fx, fy = [float(n) for n in vec.split(",")]
            loads.append((int(node_id), Vector(fx, fy)))
        elif section == "bars":
            bar_id, start, end, sec, young = match_or_fail(BAR_RE, line, "bar").groups()
            bars.append(
                Bar(int(bar_id), nodes[int(start)], nodes[int(end)], float(sec), float(young))
            )
        else:
            raise RuntimeError(f"Unknown error in line {i}: {line}. Expected a header first")

    for node_id, load in loads:
        nodes[node_id].loads.append(load)

    return Structure(list(nodes.values()), bars)


def match_or_fail(regex, line, kind):
    match = regex.match(line)
    if not match:
        raise ValueError(f"Cannot parse {kind} from string: {line}")
    return match
