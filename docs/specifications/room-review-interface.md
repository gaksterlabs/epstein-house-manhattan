# Room review interface contract

Version: 1.0.0. Application: 2.13.0. Requested: 2026-12-06.

The supplied photo-editor and thumbnail mockups specify a compact review workspace that reduces page scrolling. Routine help moves out of the primary flow; action buttons use icons, including combined icons where needed. Hover labels and accessible names identify every action.

- Above 900 px, the plan occupies the left pane and reference views share the right pane. Both fit the available viewport height; the gallery and overflow controls scroll internally. Smaller windows stack the panes without horizontal overflow.
- A persistent image/grid switch chooses photo annotations or thumbnails. Exactly one reference view is displayed. Selecting a thumbnail automatically opens the large photo, as confirmed by the user; selecting or drawing an object opens its annotation controls.
- Switching views preserves the selected photo/object, unsaved drafts, drawing mode, photo queue, photo zoom/pan, gallery scroll and plan viewBox. It does not save, discard or recreate annotations. Close explicitly clears the active selection and returns to thumbnails.
- Room names, authored boundary controls, floor coverings, optional extracts/collection details and reference links sit below the plan. Routine guidance lives in a collapsed disclosure. Save status, errors, conflicts and loading failures remain available.
- Save, save-and-next, undo, remove and save-all keep their existing behavior and order below photo navigation. Save-all displays the pending count. Existing storage contracts, source files and geometry are unaffected.

Validation: `node tests\review-layout-browser.cjs` checks viewport containment at 1540 × 1150, 1216 × 944 and 1024 × 768, internal gallery scrolling, view/state preservation, empty results, accessible icons and compact-screen overflow. Existing annotation and floor-covering browser suites cover authoring and persistence.
