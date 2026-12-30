# Room names

Application version 2.10.0 adds optional owner-authored names without changing spatial record schema 1.0.0 or source room letters. Version 2.10.1 also displays names on physical areas without letter designations.

- Storage: `house-plan/_room-names.json`, schema `1.0.0`, with a `names` object keyed by stable entity ID. Each entry contains `name`, `floor`, integer `revision` and UTC `updated_at`.
- Names are trimmed free text of up to 200 characters. Empty names are allowed. A physical-space name takes precedence over its logical-room name; an empty physical-space name inherits the group name. Empty group names have no subtitle.
- The **Room / space** dropdown uses the saved name for the space or its group. If neither has a saved name, it uses the extracted name or entity ID. Duplicate option labels include their IDs. Saving or reloading names updates the options without changing the selection.
- The **Room assignment** dropdown in the boundary editor shows each room ID followed by its saved group name, such as `F7-7A · Storage`. Rooms without a saved name show the ID only.
- `GET /api/state` includes `app_version` and `room_names`. `POST /api/room-names/save` accepts `floor`, `entity_id`, `name` and `expected_revision`; it returns `saved`. New entries use expected revision 0. Unknown entities/floors and invalid names return 400; stale revisions return 409. The existing loopback Host, Origin and session-token checks apply.
- Saves use atomic JSON replacement under the review server's mutation lock. Name revisions increase independently per entity, including when clearing a name. Generated extraction files are untouched. The file is eligible for version control but must be included when transferring authored review data to another checkout.
- Drafts are keyed by entity ID in page memory. Selection changes preserve drafts; reload/closing the page does not. Failed saves retain drafts. Reload saved name refreshes server data and discards only the selected name's draft.
- On labelled physical components, the displayed name wraps beneath the room letter at 28% of its font size. On unlettered physical areas, the name appears on its own at the same smaller font size, with no reserved letter line. Unnamed unlettered areas have no text label. The complete text block fits the existing central interior clear area. The Room Labels flag controls both letter and name; names use text nodes and never HTML.
- `review --room-names-file PATH` redirects storage for isolated testing. The default remains the authored file above.

Validation: `python -m unittest discover -s tests -p test_rooms.py` covers save/clear, revision conflicts, validation, regeneration persistence and HTTP origin checks. `node tests/rooms-browser-smoke.cjs` uses disposable name storage and checks the version header, saved reload, group inheritance, individual overrides, draft switching and the visibility toggle.
