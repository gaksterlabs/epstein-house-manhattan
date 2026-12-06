# 0017: Share the right review pane between photos and thumbnails

Date: 2026-12-06. Status: Accepted.

The gallery previously followed the floor plan in document flow. Selecting a photo added an adjacent editor but left the gallery below the plan, requiring repeated page scrolling. The owner uses the gallery and enlarged image separately and supplied two desired layouts.

Use one persistent reference pane containing a view switch, the existing editor, the existing gallery and storage tools. View changes toggle visibility without rebuilding either view. Keep the view choice separate from photo/object selection and draft state. Selecting a photo or object opens the editor. This replaces the earlier Collapse/Expand behavior.

Use a viewport-sized desktop grid with independent scrolling where content overflows; retain the stacked layout at 900 px and below. Move infrequent controls and help into disclosures below the plan. Share action icon rendering so dynamic labels, accessible names and tooltips stay consistent.

The Python review server serves two additional static assets, and clean-checkout staging includes them. No framework, build step, storage migration or annotation API change is required. The interface contract and browser tests record layout and state-preservation requirements.
