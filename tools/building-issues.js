/* Issue reports in the local building preview. */
'use strict';
function createBuildingIssues(THREE, {floors, snapshot, groupForFloor, restoreView, repaint, canPlace}) {
  const $ = id => document.getElementById(id);
  const panel = $('issue-panel'), toggle = $('issues-toggle'), flag = $('issue-flag');
  const form = $('issue-form'), note = $('issue-note'), photos = $('issue-photos'), filter = $('issue-filter');
  const status = $('issue-status'), list = $('issue-list'), detail = $('issue-detail');
  const endpoint = '/api/building-issues', maxBytes = 16 * 1024 * 1024;
  const markers = [], geometry = new THREE.SphereGeometry(.095, 14, 10);
  const normal = new THREE.MeshBasicMaterial({color:'#be4b24'});
  const active = new THREE.MeshBasicMaterial({color:'#ef9223'});
  let token, records = [], selected = null, draft = null, placing = false, saving = false;

  const floorLabel = key => floors.find(f => f.key===key)?.label || key;
  for (const floor of floors) filter.add(new Option(floor.label, floor.key));
  const visibleRecords = () => records.filter(issue => filter.value==='all'||issue.floor===filter.value);

  function updateMarkers() {
    for (const marker of markers) marker.parent.remove(marker);
    markers.length = 0;
    if (!panel.hidden) {
      const add = (issue, highlighted) => {
        const group = groupForFloor(issue.floor);
        if (!group) return;
        const marker = new THREE.Mesh(geometry, highlighted ? active : normal);
        marker.position.fromArray(issue.point);
        marker.userData.issueId = issue.id;
        group.add(marker);
        markers.push(marker);
      };
      visibleRecords().forEach(issue => add(issue, issue.id===selected));
      if (draft) add(draft, true);
    }
    repaint();
  }

  function render() {
    form.hidden = !draft;
    flag.textContent = placing ? 'Cancel pin' : draft ? 'Move draft pin' : 'Flag an issue';
    flag.setAttribute('aria-pressed', String(placing));
    flag.disabled = saving || !token || !canPlace();
    $('issue-placement').hidden = !placing;
    document.body.classList.toggle('placing-issue', placing);
    list.replaceChildren();
    for (const issue of visibleRecords()) {
      const button = document.createElement('button');
      button.type = 'button';
      button.setAttribute('aria-pressed', String(issue.id===selected));
      button.textContent = `${floorLabel(issue.floor)} · ${issue.note.split('\n')[0]}`;
      button.onclick = () => select(issue.id);
      list.append(button);
    }
    const issue = records.find(item => item.id===selected);
    detail.hidden = !issue;
    if (issue) {
      $('issue-detail-note').textContent = issue.note;
      const images = $('issue-detail-photos');
      images.replaceChildren();
      for (const photo of issue.photos) {
        const link = document.createElement('a'), image = document.createElement('img');
        link.href = `/api/editor/reference-images/${photo.image_id}`;
        link.target = '_blank';
        link.rel = 'noopener';
        image.src = `${link.href}/thumbnail`;
        image.alt = photo.name || 'Reference photo';
        link.title = image.alt;
        link.append(image);
        images.append(link);
      }
    }
    updateMarkers();
  }

  function select(id) {
    selected = id;
    status.textContent = '';
    render();
  }

  async function request(path, options) {
    const response = await fetch(path, options);
    const data = await response.json();
    if (!response.ok) throw Error(data.error || 'The review server did not save the issue');
    return data;
  }

  async function refresh() {
    try {
      const state = await request(endpoint);
      token = state.token;
      records = state.issues;
      if (!selected && !draft) selected = visibleRecords()[0]?.id || null;
      status.textContent = records.length ? '' : 'No issues saved yet.';
    } catch {
      status.textContent = 'Issues are unavailable. Restart the local review server, then reopen Issues.';
    }
    render();
  }

  function open() {
    panel.hidden = false;
    toggle.setAttribute('aria-expanded', 'true');
    render();
  }

  function close() {
    placing = false;
    panel.hidden = true;
    toggle.setAttribute('aria-expanded', 'false');
    render();
  }

  async function startPlacement() {
    if (saving || !canPlace()) return;
    open();
    if (!token) await refresh();
    if (!token || panel.hidden || !canPlace()) return;
    placing = !placing;
    status.textContent = '';
    render();
  }

  function cancelPlacement() {
    if (!placing) return false;
    placing = false;
    render();
    return true;
  }

  function place(pin) {
    if (!pin) {
      status.textContent = 'Click a visible wall, floor or object to set the pin.';
      return;
    }
    draft = {id:draft?.id || crypto.randomUUID(), ...pin};
    placing = false;
    selected = null;
    status.textContent = '';
    render();
    note.focus({preventScroll:true});
    if (window.matchMedia('(max-width:750px)').matches) form.scrollIntoView({block:'nearest'});
  }

  function clearDraft() {
    draft = null;
    placing = false;
    form.reset();
  }

  function readPhoto(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(Error(`Could not read ${file.name}`));
      reader.onload = () => resolve({name:file.name.slice(0,200), image_base64:reader.result.split(',')[1]});
      reader.readAsDataURL(file);
    });
  }

  form.onsubmit = async event => {
    event.preventDefault();
    if (saving || !draft) return;
    const text = note.value.trim(), files = Array.from(photos.files);
    if (!text) { status.textContent = 'Describe what should change.'; note.focus(); return; }
    if (files.length>3 || files.reduce((sum,file) => sum+file.size,0)>maxBytes) {
      status.textContent = 'Choose up to three images, 16 MiB total.';
      return;
    }
    const fields = $('issue-fields');
    saving = true;
    fields.disabled = flag.disabled = true;
    status.textContent = 'Saving issue…';
    try {
      const attachments = await Promise.all(files.map(readPhoto));
      const state = await request(endpoint);
      token = state.token;
      const issue = await request(`${endpoint}/save`, {method:'POST',
        headers:{'Content-Type':'application/json','X-Review-Token':token},
        body:JSON.stringify({...draft, note:text, snapshot, photos:attachments})});
      records = [...state.issues.filter(item => item.id!==issue.id), issue];
      if (filter.value!=='all') filter.value = issue.floor;
      selected = issue.id;
      clearDraft();
      status.textContent = 'Issue saved.';
    } catch (error) {
      status.textContent = error.message;
    } finally {
      saving = fields.disabled = false;
      render();
    }
  };

  toggle.onclick = () => {
    if (!panel.hidden) { close(); return; }
    open();
    refresh();
    panel.scrollIntoView({block:'nearest'});
  };
  flag.onclick = startPlacement;
  $('issue-cancel').onclick = () => { clearDraft(); status.textContent = ''; render(); };
  filter.onchange = () => select(visibleRecords().find(issue => issue.id===selected)?.id || null);
  $('issue-jump').onclick = () => {
    const issue = records.find(item => item.id===selected);
    if (!issue) return;
    cancelPlacement();
    status.textContent = restoreView(issue);
    if (window.matchMedia('(max-width:750px)').matches) $('viewport').scrollIntoView({block:'nearest'});
  };
  toggle.hidden = false;
  return {startPlacement, cancelPlacement, place, select, render, get placing(){return placing;}, get open(){return !panel.hidden;}};
}
