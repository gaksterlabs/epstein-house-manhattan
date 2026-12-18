# 0046 Building outside view, lift tubes and level switches

Accepted 2026-12-18. Extends decisions 0032, 0039 and 0040.

**View stays put.** Exterior facade, Cutaway and Separate floors no longer
refit the camera. When floors separate or join, the camera moves vertically
with the storey it is looking at, and keeps its heading and distance. A layout
change refits the camera only until the user first moves it. Perspective, Top
and a floor selection still refit.

**Lift tubes.** Each level draws its lift regions as translucent tubes that run
to the next level: the passenger elevator in blue, the service lift in amber.
The envelope is the saved plan region. Cellar has no marked passenger shaft at
the F1 position, so the F1 region continues down as an estimate. A schematic
car stands at F1. Pit, overrun, doors and car size are not modelled. The
**Elevator** switch hides the tubes.

**Level switches.** Each level in **Explore the house** has a checkbox beside
its button. The button shows that level alone, as before. The checkbox shows or
hides the level in the whole-building view without moving the camera. The
address keeps the hidden levels (`#floor=all&hide=roof,floor7`).

**Outside view.** One button joins the floors, shows full walls and the
exterior, and frames the house from the street. A second press restores the
previous settings. With the exterior on and floors joined, **Surroundings**
adds an opaque ground block, sidewalks, kerbs, the roadway, street trees and
ghost massing of the adjoining buildings. The ground is solid down to the
Subcellar, so the levels below the street are hidden from the side. The
translucent **Street level** plane remains for interior study.

**Exterior materials.** `house-plan/_reconstruction/exterior-materials.json`
defines limestone ashlar, dressed limestone, buff brick, roof slate, roofing and
paving tiles, and rules that match exterior part labels. Colours and coursing
follow the supplied street, terrace and aerial photographs. Sizes are typical
values, not measurements. Textures are display data, like the floor materials.

Street width, tree positions and neighbour sizes are illustrative. No survey,
tax-lot data or measured neighbour height is used.
