# Model-02 final verification

The original five-step entry point passed before the feature runs. SolidWorks 2023
saved, closed, and reopened the featured model. The enlarged slot input was
rejected before creating a model. The three captures were exported using the
reopened model after hiding reference planes before save.

Diameters come from coaxial cylindrical surfaces spanning the interior of each
segment. Overall ends come from the solid body's X extrema. Interior boundaries
use shoulder plane geometry where a face remains. At x=132 mm, the 1.6 mm
fillet consumes the 1.5 mm radial shoulder. The axial junction is recovered
from the intersection of the measured toroidal profile with the adjacent larger
cylinder. Nominal segment lengths are differences of these measured axial
stations, including the chamfered ends, rather than trimmed cylinder lengths.

Independent volume verification integrates the sectional area defined by the
input. It accounts for the clipped radius, chamfers, slot end shapes and overlap
with the left chamfer, drilled hole, and drill tip. The cosmetic thread is
represented by the drilled opening. The ideal section integral and the kernel
measurement differ by about 1.04 ppm. A 2 ppm volume agreement tolerance is used
for this comparison. This tolerance is independent of dimensional acceptance.

Run the volume verifier with the model input JSON and the reopened readback JSON
as its two arguments. The native file and three API-exported images are
available in the local delivery folder.
