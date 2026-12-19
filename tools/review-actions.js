'use strict';
// A shared set of line icons; labels remain available to assistive technology.
const REVIEW_ICONS = {
  save:'<path d="M4 3h13l3 3v15H4Z"/><path d="M8 3v6h8V3M8 21v-8h8v8"/>',
  next:'<path d="M4 12h16m-6-6 6 6-6 6"/>',
  previous:'<path d="M20 12H4m6-6-6 6 6 6"/>',
  undo:'<path d="m8 4-5 5 5 5M3 9h10a7 7 0 0 1 0 14"/>',
  reload:'<path d="M20 7v6h-6M4 17v-6h6"/><path d="M6 6a8 8 0 0 1 14 7M4 11a8 8 0 0 0 14 7"/>',
  remove:'<path d="M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7"/>',
  close:'<path d="m6 6 12 12M6 18 18 6"/>',
  copy:'<rect x="8" y="8" width="13" height="13" rx="1"/><path d="M16 8V3H3v13h5"/>',
  photo:'<rect x="3" y="3" width="18" height="18" rx="1"/><circle cx="8" cy="8" r="2"/><path d="m3 17 6-6 4 4 3-3 5 5"/>',
  thumbnails:'<path d="M3 3h7v7H3Zm11 0h7v7h-7ZM3 14h7v7H3Zm11 0h7v7h-7Z"/>',
  index:'<rect x="3" y="3" width="18" height="18" rx="1"/><path d="M3 9h18M3 15h18M9 3v18"/>',
  remaining:'<circle cx="9" cy="9" r="6"/><path d="M9 5v4l3 2M3 19h18M16 5h5m-3 5h3m-5 5h5"/>',
  camera:'<path d="M3 7h5l2-3h4l2 3h5v14H3Z"/><circle cx="12" cy="14" r="4"/>',
  edit:'<path d="m4 16 12-12 4 4L8 20H4Zm9-9 4 4"/>',
  link:'<path d="m10 8 4-4a4 4 0 0 1 6 6l-4 4M8 10l-4 4a4 4 0 0 0 6 6l4-4m-6 0 8-8"/>',
  unlink:'<path d="m3 3 18 18M10 8l4-4a4 4 0 0 1 6 6l-2 2M6 12l-2 2a4 4 0 0 0 6 6l4-4"/>',
  rotateLeft:'<path d="M3 4v6h6M3 10a9 9 0 1 1 0 6"/>',
  rotateRight:'<path d="M21 4v6h-6m6 0a9 9 0 1 0 0 6"/>',
  flipVertical:'<path d="M2 12h20M6 9l6-7 6 7ZM6 15l6 7 6-7Z"/>',
  flipHorizontal:'<path d="M12 2v20M9 6l-7 6 7 6Zm6 0 7 6-7 6Z"/>',
  upload:'<path d="M12 16V3m-5 5 5-5 5 5M3 15v6h18v-6"/>',
  check:'<path d="m4 12 5 5L20 6"/>',
  draw:'<path d="M3 8V3h5m8 0h5v5M3 16v5h5m8 0h5v-5M8 12h8m-4-4v8"/>',
  external:'<path d="M14 3h7v7M21 3 10 14M10 4H3v17h17v-7"/>',
  database:'<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 4 18 4 18 0V5M3 12c0 4 18 4 18 0"/>'
};
function setReviewAction(button, label, icons) {
  if (button.dataset.reviewIcons === icons && button.getAttribute('aria-label') === label) return;
  button.dataset.reviewIcons = icons;
  const keys = icons.split(' ');
  button.classList.add('icon-button');
  button.classList.toggle('combined', keys.length > 1);
  button.innerHTML = keys.map(key => `<svg viewBox="0 0 24 24" aria-hidden="true">${REVIEW_ICONS[key]}</svg>`).join('');
  const text = document.createElement('span'); text.className = 'visually-hidden'; text.textContent = label; button.append(text);
  button.setAttribute('aria-label', label);
  const shortcut = button.getAttribute('aria-keyshortcuts');
  button.title = label + (shortcut ? ` (${shortcut})` : '');
}
function markRequiredReviewField(field) {
  const valid = !!field.value.trim();
  field.setAttribute('aria-invalid', String(!valid));
  field.setCustomValidity(valid ? '' : 'This field is required.');
  return valid;
}
function validateRequiredReviewFields(ids) {
  const missing = ids.map(id => document.getElementById(id)).filter(field => !markRequiredReviewField(field));
  if (!missing.length) return true;
  for (let parent = missing[0].parentElement; parent; parent = parent.parentElement) {
    if (parent.tagName === 'DETAILS') parent.open = true;
  }
  missing[0].focus(); missing[0].scrollIntoView({block: 'nearest'});
  return false;
}
function initializeReviewActions() {
  const actions = {
    'annotation-save':'save','annotation-save-next':'save next','annotation-undo':'undo',
    'annotation-remove':'remove','annotation-save-all':'save copy','annotation-save-all-editor':'save copy',
    'annotation-previous':'previous','annotation-next':'next','annotation-close':'close',
    'room-name-save':'save','room-name-reload':'reload','object-duplicate':'copy','object-open-photo':'photo',
    'object-reference-remove':'remove',
    'photo-assignment-save':'save link','photo-assignment-next':'save next',
    'photo-assignment-undo':'undo','photo-assignment-reload':'reload',
    'annotation-link-photo':'link','annotation-unlink-photo':'unlink','opening-rotate-left':'rotateLeft',
    'opening-rotate-right':'rotateRight','door-flip-swing':'flipVertical','door-flip-hinge':'flipHorizontal',
    'camera-view-placement':'camera','annotation-history-load':'database','annotation-restore':'undo',
    'annotation-reload':'reload','annotation-backup':'database save','close-shortcuts':'close',
    'boundary-start':'draw','boundary-finish':'check','boundary-cancel':'close','boundary-save':'save',
    'boundary-assign':'save link','boundary-reload':'reload','covering-draw-area':'draw',
    'covering-edit-areas':'edit','covering-delete-area':'remove','covering-upload':'upload',
    'covering-reset':'undo','covering-remove':'remove','covering-save':'save','covering-reload':'reload',
    'save':'save','regenerate':'reload','reference-photo':'photo','reference-thumbnails':'thumbnails',
    'selected-photo-link':'external','reference-objects':'index','reference-remaining':'remaining',
    'plan-rotate-left':'rotateLeft','plan-rotate-right':'rotateRight','plan-rotation-reset':'undo'
  };
  for (const [id, icons] of Object.entries(actions)) {
    const button = document.getElementById(id);
    setReviewAction(button, button.textContent.trim(), icons);
  }
  for (const field of document.querySelectorAll('input[required]')) {
    field.addEventListener('input', () => {
      if (field.hasAttribute('aria-invalid')) markRequiredReviewField(field);
    });
  }
}
