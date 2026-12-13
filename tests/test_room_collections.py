"""Photo grouping and topology tests use synthetic folder records, never image recognition."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))
from rooms import build_photos, config, evidence_schema, read_json, save_json
from room_collections import (DEFINITIONS, read_definitions, collection_catalogue,
                              related_photographs)


def collection(cid, kind='shared_space', levels=(), spaces=(), parent=None):
    return {'collection_id': cid, 'label': cid, 'kind': kind, 'level_ids': list(levels),
            'space_ids': list(spaces), 'parent_id': parent, 'geometry_px': None, 'notes': []}


def binding(folder, cid, scope='physical_space', spaces=(), first=None, second=None, direction=None):
    return {'folder': 'house-plan/' + folder, 'collection_id': cid, 'scope': scope,
            'space_ids': list(spaces), 'from_level': first, 'to_level': second, 'direction_hint': direction}


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        shutil.copytree(PROJECT / 'schemas', self.root / 'schemas')
        self.floors = [{'key': 'floor1', 'floor_id': 'F1', 'labels': {'A': 1}},
                       {'key': 'floor2', 'floor_id': 'F2', 'labels': {'J': 1}}]
        for floor, ids in zip(self.floors, [['F1-A-01', 'F1-UNLABELLED-003'], ['F2-UNLABELLED-004']]):
            save_json(self.root / f"house-plan/_spatial-reference/{floor['key']}-spaces.json",
                      {'spaces': [{'space_id': sid} for sid in ids]})
        save_json(self.root / 'house-plan/_room-evidence/photograph-overrides.json',
                  {'schema_version': '1.0.0', 'photographs': {}})
        self.defs = {'schema_version': '1.0.0', 'levels': [], 'collections': [],
                     'folder_bindings': [], 'fallback_collection_id': None}

    def photos(self, folders):
        save_json(self.root / DEFINITIONS, self.defs)
        save_json(self.root / 'assets/efta-catalog.json', {'folders': folders})
        return build_photos(self.root, self.floors)['photographs']

    def service(self):
        spaces = ['F1-UNLABELLED-003', 'F2-UNLABELLED-004']
        parent = collection('SERVICE', 'stair_system', ['F1', 'F2'], spaces)
        child = collection('SERVICE-F1-F2', 'connection', ['F1', 'F2'], spaces, 'SERVICE')
        child['connection'] = {'lower_level': 'F1', 'upper_level': 'F2'}
        self.defs['collections'] = [parent, child]
        self.defs['folder_bindings'] = [
            binding('Stairs-1st-up-2nd', child['collection_id'], 'connection', spaces, 'F1', 'F2', 'up'),
            binding('Stairs-2nd-down-1st', child['collection_id'], 'connection', spaces, 'F2', 'F1', 'down')]
        return spaces

    def test_floor_general_folders_remain_separate_from_room_and_camera_assignments(self):
        self.defs['collections'] = [collection('F1-OTHER', 'floor_context', ['F1']), collection('UNLOCATED', 'unlocated')]
        self.defs['fallback_collection_id'] = 'UNLOCATED'
        photos = self.photos({
            'house-plan/1st/A': ['EFTA00000001-000.png'],
            'house-plan/1st/Corridors': ['EFTA00000002-000-A-to.png'],
            'house-plan/1st/Elevator': ['EFTA00000003-000.png'],
            'house-plan/1st/PP': ['EFTA00000004-000.png'],
            'house-plan/_Unknown': ['EFTA00000005-000.png']})
        by_id = {p['efta_document_id']: p for p in photos}
        self.assertFalse(by_id['EFTA00000001']['collection_memberships'])
        for eid in ['EFTA00000002', 'EFTA00000003', 'EFTA00000004']:
            self.assertEqual(by_id[eid]['collection_memberships'][0]['collection_id'], 'F1-OTHER')
        self.assertEqual(by_id['EFTA00000002']['associations'][0]['room_id'], 'F1-A')
        self.assertEqual(by_id['EFTA00000004']['associations'][0]['floorplan_link_status'], 'unresolved')
        self.assertEqual(by_id['EFTA00000005']['collection_memberships'][0]['collection_id'], 'UNLOCATED')
        for photo in photos:
            self.assertIsNone(photo['camera_room_id']); self.assertIsNone(photo['visible_room_ids'])
            self.assertTrue(all(v is None for v in photo['camera'].values()))

    def test_opposite_stair_folders_share_one_connection_without_camera_pose(self):
        spaces = self.service()
        photos = self.photos({'house-plan/Stairs-1st-up-2nd': ['EFTA00000001-000.png'],
                              'house-plan/Stairs-2nd-down-1st': ['EFTA00000002-000.png']})
        self.assertEqual({m['direction_hint'] for p in photos for m in p['collection_memberships']}, {'up', 'down'})
        self.assertEqual({m['collection_id'] for p in photos for m in p['collection_memberships']}, {'SERVICE-F1-F2'})
        result = collection_catalogue(self.root, read_definitions(self.root, self.floors), photos)
        self.assertEqual([len(c['photograph_ids']) for c in result['collections']], [2, 2])
        self.assertEqual(len(result['collections'][0]['folder_groups']), 2)
        for sid in spaces:
            self.assertEqual(len(related_photographs(photos, sid, None)), 2)
        self.assertTrue(all(p['candidate_floor'] is None and p['camera_room_id'] is None for p in photos))
        self.assertTrue(all(c['geometry_px'] is None for c in result['collections']))

    def test_parent_aggregation_deduplicates_and_system_scope_is_preserved(self):
        spaces = self.service()
        self.defs['collections'].append(collection('SPIRAL', 'stair_system', ['F1', 'F2'], spaces))
        self.defs['folder_bindings'].append(binding('Stairs-spiral', 'SPIRAL', 'system', spaces))
        photos = self.photos({'house-plan/Stairs-1st-up-2nd': ['EFTA00000001-000.png'],
                              'house-plan/Stairs-spiral': ['EFTA00000002-000.png']})
        service = next(p for p in photos if p['efta_document_id'] == 'EFTA00000001')
        service['collection_memberships'].append(copy.deepcopy(service['collection_memberships'][0]))
        result = collection_catalogue(self.root, self.defs, photos)
        self.assertEqual(len(result['collections'][0]['photograph_ids']), 1)
        spiral = next(p for p in photos if p['efta_document_id'] == 'EFTA00000002')
        self.assertEqual(spiral['collection_memberships'][0]['scope'], 'system')
        self.assertIsNone(spiral['candidate_floor']); self.assertIsNone(spiral['camera_room_id'])

    def test_manual_memberships_override_import_without_changing_source_identity(self):
        self.service()
        save_json(self.root / 'house-plan/_room-evidence/photograph-overrides.json',
                  {'photographs': {'EFTA00000001-000': {'collection_memberships': [], 'review_status': 'manually_reviewed'}}})
        p = self.photos({'house-plan/Stairs-1st-up-2nd': ['EFTA00000001-000.png']})[0]
        self.assertEqual(p['collection_memberships'], [])
        self.assertEqual(p['source_path'], 'house-plan/Stairs-1st-up-2nd/EFTA00000001-000.png')
        self.assertEqual(p['review_status'], 'manually_reviewed')
        legacy = copy.deepcopy(p); legacy.pop('collection_memberships')
        evidence_schema(self.root, 'photograph', legacy)

    def test_invalid_manual_scope_cannot_claim_multiple_physical_spaces(self):
        self.service()
        p = self.photos({'house-plan/Stairs-1st-up-2nd': ['EFTA00000001-000.png']})[0]
        p['collection_memberships'][0].update(scope='physical_space',from_level=None,to_level=None,direction_hint=None)
        with self.assertRaisesRegex(ValueError,'one space'):
            collection_catalogue(self.root,self.defs,[p])

    def test_invalid_references_parents_and_direction_fail(self):
        self.service()
        cases = []
        bad = copy.deepcopy(self.defs); bad['collections'][1]['space_ids'].append('F1-MISSING'); cases.append(bad)
        bad = copy.deepcopy(self.defs); bad['collections'][0]['parent_id'] = 'SERVICE-F1-F2'; cases.append(bad)
        bad = copy.deepcopy(self.defs); bad['folder_bindings'][0]['direction_hint'] = 'down'; cases.append(bad)
        bad = copy.deepcopy(self.defs); bad['folder_bindings'].append(bad['folder_bindings'][0]); cases.append(bad)
        bad = copy.deepcopy(self.defs); bad['collections'][1]['level_ids'] = ['F1']; cases.append(bad)
        for data in cases:
            with self.subTest(data=data):
                save_json(self.root / DEFINITIONS, data)
                with self.assertRaises(ValueError): read_definitions(self.root, self.floors)

    def test_owner_mappings_match_existing_physical_ids_and_preserve_missing_geometry(self):
        d = read_definitions(PROJECT, config(PROJECT)[1])
        by_id = {c['collection_id']: c for c in d['collections']}
        self.assertEqual(by_id['GRAND-STAIR']['space_ids'], ['F1-D-01', 'F2-UNLABELLED-001'])
        self.assertEqual(by_id['SPIRAL-STAIR']['space_ids'], ['F2-UNLABELLED-002', 'F3-UNLABELLED-014', 'F4-UNLABELLED-004'])
        self.assertEqual(by_id['SERVICE-STAIRS']['space_ids'], ['F1-UNLABELLED-003', 'F2-UNLABELLED-004',
            'F3-UNLABELLED-016', 'F4-UNLABELLED-006', 'F5-UNLABELLED-005', 'F6-UNLABELLED-003'])
        self.assertEqual(sum(b['scope'] == 'connection' for b in d['folder_bindings']), 13)
        self.assertEqual(sum(c['kind'] == 'connection' for c in d['collections']), 11)
        self.assertEqual(d['levels'], [])
        self.assertIn('SUBCELLAR', {f['floor_id'] for f in config(PROJECT)[1]})
        self.assertEqual(by_id['SUBCELLAR-REFERENCES']['level_ids'], ['SUBCELLAR'])
        self.assertEqual(by_id['SERVICE-SUBCELLAR-CELLAR']['connection'],
                         {'lower_level':'SUBCELLAR','upper_level':'CELLAR'})
        self.assertIn('ROOF', {f['floor_id'] for f in config(PROJECT)[1]})
        self.assertEqual(by_id['ROOF-REFERENCES']['level_ids'], ['ROOF'])
        self.assertEqual(by_id['SERVICE-F6-ROOF']['connection'], {'lower_level':'F6','upper_level':'ROOF'})
        self.assertTrue(all(l['floorplan'] is None and l['elevation_m'] is None for l in d['levels']))
        self.assertTrue(all(c['geometry_px'] is None for c in d['collections']))
        annotation = by_id['SERVICE-STAIRS']['owner_annotation']
        self.assertIsNone(annotation['annotation_to_trace'])
        self.assertEqual(annotation['registration_status'], 'unresolved')
        x0, y0, x1, y1 = annotation['region_px']; width, height = annotation['dimensions_px']
        self.assertTrue(0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height)


if __name__ == '__main__':
    unittest.main()
