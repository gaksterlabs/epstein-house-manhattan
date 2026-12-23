# Saved review HTML catalog

Contract version 1.1.0. The `GET /api/editor/catalog` endpoint uses the
review server's existing loopback Host validation and returns an attachment
named `9E71-saved-catalog.html`, with UTF-8 HTML and no caching.

The Object Index export downloads saved state across all floors, independent of
the displayed floor, search, table sort and browser drafts. Save drafts first.
Active objects sort by the numeric suffix of their permanent `Object_####` ID,
including IDs above 9999. Deleted objects stay in the revision records rather
than the current table. Columns include ID, name, floor, estimated room, type,
notes, reference image, linked photograph IDs/images and full saved record.
Room estimation uses the footprint's mean vertex position and saved physical
room geometry/names, and reports changed frames as unresolved.

The self-contained HTML template embeds viewing copies of object reference images,
linked source photographs, saved-camera photographs and floor-covering samples.
Images are stored once per asset key and hydrated locally without network calls.
Selecting a preview opens an accessible native image dialog; Escape/Close
returns to the table. Printing uses the browser print dialog. JavaScript is
required to display images; tables and saved details remain readable without it.
Missing or unsupported source images produce visible warnings and placeholders.
No remote images or source PDFs are fetched. Large exports may take time and
produce large files. Image viewing copies are at most 1600 pixels on either
axis, using JPEG quality 82 for opaque images or PNG for transparency. Smaller
original bytes are retained when already within the size limit. Original source
files are never modified; the existing JSON export retains original object images.

Additional sections show saved cameras, plan annotations and floor coverings.
Expandable records preserve room names, generated room context, authored
boundaries/corrections, current photo associations/collections and authored
overrides, relevance flags, all annotation revisions and deleted records.
Saved architectural evidence and scan registrations are included as details.
Historical object reference viewing copies are also embedded, with original image metadata kept
in the saved details. The existing JSON export and database backup remain the
restoration formats. The HTML catalog is read-only and is not an import format.

Generation runs under the review server mutation lock, uses the selected stores
(including isolated test paths), escapes authored text, contains only bundled
script/style, and does not save or alter authored records. Reads of images use
the existing safe path checks. Files edited outside the server are not locked.

## Auction catalog

**Export Auction catalog** in Object Index calls `GET /api/editor/auction-catalog`
and downloads `9E71-auction-catalog.html` with the same loopback and cache
controls. It includes active saved objects across all floors with a nonblank
Auction Ref. Columns are Floor, Room, Auction Ref, Object Name, Object Notes,
Object ID, EFTA and Object Image. Rows follow the building's floor order, then
sort by room and auction reference with numeric segments compared numerically.
Object ID breaks ties. HTTPS URLs in table cells appear as clickable links.

EFTA lists the unique document numbers of linked photographs, without the EFTA
prefix, padding or image suffixes. The export embeds only the included objects'
attached reference images and uses the same room estimation and offline image
viewer as the saved review catalog.

Validation: `python -m unittest discover -s tests -p test_review_catalog.py`, plus
the HTTP catalog assertions in `test_rooms.py` and the catalog interaction checks
in `review-layout-browser.cjs`.
