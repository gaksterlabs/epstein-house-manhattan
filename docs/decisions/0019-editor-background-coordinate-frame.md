# 0019: Separate an editor background from its saved coordinate frame

Date: 2026-12-08. Status: Accepted.

F5 has a clearer source plan in EFTA00025135. Replacing the existing trace bytes
would invalidate saved camera/object frame hashes, room reviews and coverings.

Allow an optional `editor_image` in a floor definition. The review API reads it
from current configuration, falling back to `trace_image`, without requiring
extraction to run again. The editor draws the registered bitmap within the
existing trace dimensions and opens that bitmap from the full-size source link.
Annotation validation, boundaries, metric transforms and extraction still use
the original trace. This field is deliberately outside `FRAME_KEYS`.

For F5, extract the native embedded image, rotate 90 degrees clockwise and
register it to the 1344 x 2400 trace frame with one projective resampling. Keep
the source PDF hash, frame hash and output-to-input homography in
`floor5-editor-reference.json`; `prepare_floor5_reference.py` rebuilds the PNG.
The fit is visually reviewed and provisional. It preserves an approximate
existing frame rather than establishing measured geometry. The full original
PDF remains unchanged and local. Future background replacements must likewise
be registered before enabling this display override.
