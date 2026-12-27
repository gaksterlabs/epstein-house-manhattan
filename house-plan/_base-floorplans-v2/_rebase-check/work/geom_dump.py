import sys,json
from pathlib import Path
root=Path('.'); sys.path.insert(0,'tools')
import rooms
_,floors=rooms.config(root); out={}
def rings(g):
    gs=getattr(g,'geoms',[g]); return [list(map(list,p.exterior.coords)) for p in gs if hasattr(p,'exterior')]
for f in floors:
    recs,_,dims=rooms.load_spaces(root,f)
    out[f['key']]={'dims':dims,'spaces':[{'id':r['space_id'],'label':r.get('room_label') or r.get('source_label'),'rings':rings(r['geometry'])} for r in recs]}
json.dump(out,open(sys.argv[1],'w'))
