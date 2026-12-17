"""Shared offline navigation for sibling reconstruction previews."""
import html
import re


STYLE = '''
#preview-navigation{display:flex;gap:8px;align-items:center;padding:10px 28px;
border:0;border-bottom:1px solid var(--line);overflow-x:auto;white-space:nowrap;
min-height:0;max-height:none;flex-shrink:0;background:var(--paper)}
#preview-navigation a{display:block;padding:7px 12px;border:1px solid var(--line);
border-radius:7px;background:white;color:var(--ink);text-decoration:none;font-size:12px}
#preview-navigation a:hover{border-color:#29766f}
#preview-navigation a[aria-current="page"]{background:#243d40;color:white;border-color:#243d40}
body.canvas-only #preview-navigation{display:none!important}
#preview-navigation a[data-preview-id="editor"]{margin-left:auto}
@media(max-width:750px){#preview-navigation{padding:9px 12px}}
'''


def navigation(output, floor_key=None, building=False, catalog=None, expected=(), editor_url=None):
    """Only link built siblings or previews explicitly planned by the current export.

    A release packager supplies its exact catalogue, so links never escape a bundle
    into newer working previews. Navigation is presentation, not frozen scene data.
    ``editor_url`` adds a link to the local room evidence review; working builds only.
    """
    if catalog is None:
        catalog = {p.name for p in output.parent.iterdir() if p.is_dir() and (p / 'index.html').is_file()}
        catalog.update(expected)
    floors = sorted((int(match[1]), slug) for slug in catalog
                    if (match := re.fullmatch(r'floor(\d+)-reconstruction', slug)))
    links = []
    if 'building-reconstruction' in catalog:
        context = floor_key if floor_key else 'all'
        links.append(('building', 'Building reconstruction',
                      '../building-reconstruction/index.html#floor=' + context, building, None))
    links += [(f'floor{n}', f'Floor {n}', f'../{slug}/index.html',
               not building and floor_key == f'floor{n}', f'floor{n}') for n, slug in floors]
    if 'spiral-stair-reconstruction' in catalog:
        links.append(('spiral', 'Bedroom spiral stairs', '../spiral-stair-reconstruction/index.html',
                      output.name == 'spiral-stair-reconstruction', None))
    if 'service-stair-reconstruction' in catalog:
        links.append(('service', 'Service stairs', '../service-stair-reconstruction/index.html',
                      output.name == 'service-stair-reconstruction', None))
    anchors = ''.join(
        f'<a data-preview-id="{html.escape(key, quote=True)}"'
        + (f' data-preview-floor="{floor}"' if floor else '')
        + (' aria-current="page"' if selected else '')
        + f' href="{html.escape(url, quote=True)}">{html.escape(label)}</a>'
        for key, label, url, selected, floor in links)
    if editor_url:
        anchors += (f'<a data-preview-id="editor" target="9e71-editor" href="{html.escape(editor_url, quote=True)}"'
                    ' title="Open the room evidence review. Start it with start-server.cmd.">Room evidence review ↗</a>')
    return f'<nav id="preview-navigation" aria-label="3D previews">{anchors}</nav>' if anchors else ''
