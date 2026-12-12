# 0025 — Portable HTML review catalog

Status: Accepted. Date: 2026-12-11.

The saved object inventory needs a shareable summary containing its associated
images. The live Object Index includes browser drafts and depends on the review
server, so it cannot itself serve as a durable export.

Render a separate HTML template on the server from saved stores, using the
existing mutation lock. Sort current objects by numeric permanent ID. Include
reference images, linked photographs, other saved review records and revision
details. Embed image viewing copies once per asset key and resolve previews
inside the document. Escape authored HTML and JSON script delimiters.

This yields a single offline file without dependencies or a ZIP extraction
step. A trial on 1,013 saved objects produced an 815 MB file with original image
bytes. Bound viewing copies to 1600 pixels and compress opaque images as JPEG
quality 82; retain transparency as PNG and smaller originals within the size
limit. Source files remain unchanged. JavaScript is needed to
display the shared embedded assets. Missing images are visible warnings, so a
partial local asset checkout can still produce a useful catalog. JSON exports
and database backups retain their existing restoration roles.
