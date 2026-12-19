# 0058 Furnishing footprint types

Status accepted.

Store furnishing categories in the existing `shape_type` field. A generic
rectangle and a typed furnishing use the same four ordered vertices and
rectangle validation. In-place conversion retains the public and internal
object IDs, name and linked evidence. Worktop placement carries over between
eligible types. `chair_single` denotes one seat and `chair_couch` denotes two
or more seats.

Annotation exports advance to 1.11.0. SQLite stores these values in the same
payload, so schema 5 requires no migration. Room reconstruction accepts older
annotation snapshots and carries the type into its scene data. Display roles
continue to control 3D geometry and placement.
