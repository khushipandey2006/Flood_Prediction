from shapely.geometry import Point
from src.landuse import build_relation_polygon


def identity_transform(x, y):
    return x, y


def create_member(role, coordinates):
    return {
        "type": "way",
        "role": role,
        "geometry": [
            {"lon": x, "lat": y}
            for x, y in coordinates
        ]
    }


# Artificial multipolygon with:
# 1. Outer boundary split into four segments.
# 2. An inner hole.
# 3. A separate outer polygon.

element = {
    "type": "relation",
    "id": 1,
    "tags": {
        "type": "multipolygon",
        "natural": "water"
    },
    "members": [
        create_member("outer", [(0, 0), (100, 0)]),
        create_member("outer", [(100, 0), (100, 100)]),
        create_member("outer", [(100, 100), (0, 100)]),
        create_member("outer", [(0, 100), (0, 0)]),

        create_member("inner", [
            (40, 40),
            (60, 40),
            (60, 60),
            (40, 60),
            (40, 40)
        ]),

        create_member("outer", [
            (200, 200),
            (220, 200),
            (220, 220),
            (200, 220),
            (200, 200)
        ])
    ]
}


polygon = build_relation_polygon(
    element,
    identity_transform
)

assert polygon is not None, "Geometry construction failed"

print("\n====== MULTIPOLYGON TEST ======")

print("Geometry type:", polygon.geom_type)
print("Geometry valid:", polygon.is_valid)
print("Total area:", polygon.area)

print(
    "Point inside outer polygon:",
    polygon.covers(Point(20, 20))
)

print(
    "Point inside hole:",
    polygon.covers(Point(50, 50))
)

print(
    "Point inside separate polygon:",
    polygon.covers(Point(210, 210))
)

print(
    "Point outside all polygons:",
    polygon.covers(Point(150, 150))
)

assert polygon.geom_type == "MultiPolygon"
assert polygon.is_valid
assert abs(polygon.area - 10000) < 0.000001
assert polygon.covers(Point(20, 20))
assert not polygon.covers(Point(50, 50))
assert polygon.covers(Point(210, 210))
assert not polygon.covers(Point(150, 150))

print("\nALL MULTIPOLYGON TESTS PASSED")

