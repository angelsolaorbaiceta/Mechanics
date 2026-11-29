import math


class Vector:
    def __init__(self, u, v):
        self.u = u
        self.v = v

    def __add__(self, other):
        return Vector(self.u + other.u, self.v + other.v)

    def scaled_by(self, factor):
        return Vector(factor * self.u, factor * self.v)

    @property
    def norm(self):
        return math.sqrt(self.u**2 + self.v**2)

    @property
    def cosine(self):
        return self.u / self.norm

    @property
    def sine(self):
        return self.v / self.norm

    def normalized(self):
        return self.scaled_by(1.0 / self.norm)

    def with_length(self, length):
        return self.normalized().scaled_by(length)

    def perpendicular(self):
        return Vector(-self.v, self.u)

    def opposite(self):
        return Vector(-self.u, -self.v)

    def angle_to(self, other):
        # Signed angle (radians) to rotate this vector onto `other`
        dot = self.u * other.u + self.v * other.v
        cross = self.u * other.v - self.v * other.u
        return math.copysign(math.acos(dot / (self.norm * other.norm)), cross)

    def fmt(self, decimals):
        u, v, norm = (round(n, decimals) for n in (self.u, self.v, self.norm))
        return f"({u}, {v}) with norm {norm}"


class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def __sub__(self, other):
        return Vector(self.x - other.x, self.y - other.y)

    def displaced(self, vector, times=1):
        scaled = vector.scaled_by(times)
        return Point(self.x + scaled.u, self.y + scaled.v)

    def distance_to(self, other):
        return math.sqrt((other.x - self.x) ** 2 + (other.y - self.y) ** 2)

    def fmt(self, decimals):
        return f"({round(self.x, decimals)}, {round(self.y, decimals)})"


class Segment:
    def __init__(self, start, end):
        self.start = start
        self.end = end

    @property
    def direction_vector(self):
        return self.end - self.start

    @property
    def direction_versor(self):
        return self.direction_vector.normalized()

    @property
    def normal_versor(self):
        return self.direction_versor.perpendicular()

    @property
    def length(self):
        return self.start.distance_to(self.end)

    @property
    def middle(self):
        return self.start.displaced(self.direction_vector, 0.5)


def value_or_zero(a):
    return 0 if math.fabs(a) < 1e-10 else a


class AffineTransform:
    # Maps (x, y) -> (sx*x + shx*y + tx, shy*x + sy*y + ty)
    def __init__(self, sx=1, sy=1, tx=0, ty=0, shx=0, shy=0):
        self.sx, self.sy = value_or_zero(sx), value_or_zero(sy)
        self.tx, self.ty = value_or_zero(tx), value_or_zero(ty)
        self.shx, self.shy = value_or_zero(shx), value_or_zero(shy)

    def then(self, o):
        # Composition: apply this transform first, then `o`
        return AffineTransform(
            sx=o.sx * self.sx + o.shx * self.shy,
            sy=o.shy * self.shx + o.sy * self.sy,
            tx=o.sx * self.tx + o.shx * self.ty + o.tx,
            ty=o.shy * self.tx + o.sy * self.ty + o.ty,
            shx=o.sx * self.shx + o.shx * self.sy,
            shy=o.shy * self.sx + o.sy * self.shy,
        )

    def __str__(self):
        return f"{self.sx} {self.shy} {self.shx} {self.sy} {self.tx} {self.ty}"


def make_rotation(radians, center):
    cos, sin = math.cos(radians), math.sin(radians)
    one_minus_cos = 1.0 - cos
    return AffineTransform(
        sx=cos,
        sy=cos,
        tx=center.x * one_minus_cos + center.y * sin,
        ty=center.y * one_minus_cos - center.x * sin,
        shx=-sin,
        shy=sin,
    )


def make_scale(sx, sy, center):
    return AffineTransform(
        sx=sx, sy=sy, tx=center.x * (1.0 - sx), ty=center.y * (1.0 - sy)
    )
