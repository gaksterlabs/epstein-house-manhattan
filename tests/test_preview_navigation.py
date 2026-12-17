"""Preview navigation stays within an available working or frozen catalogue."""
from html.parser import HTMLParser
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from preview_navigation import navigation


class Links(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.links = {}
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'a':
            self.links[values['data-preview-id']] = values


class PreviewNavigationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def preview(self, slug):
        page = self.root / slug / 'index.html'
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text('preview')
        return page.parent

    def test_room_to_building_keeps_floor_and_all_links_resolve(self):
        for slug in ['building-reconstruction', 'floor1-reconstruction', 'floor3-reconstruction']:
            self.preview(slug)
        output = self.preview('room-p-reconstruction')
        links = Links(navigation(output, 'floor3')).links
        self.assertEqual(links['building']['href'], '../building-reconstruction/index.html#floor=floor3')
        self.assertEqual(links['floor3']['aria-current'], 'page')
        self.assertNotIn('aria-current', links['floor1'])
        for link in links.values():
            self.assertTrue((output / link['href'].split('#')[0]).is_file())

    def test_building_links_back_to_each_built_floor(self):
        output = self.preview('building-reconstruction')
        self.preview('floor3-reconstruction')
        links = Links(navigation(output, building=True)).links
        self.assertEqual(links['building']['aria-current'], 'page')
        self.assertEqual(links['floor3']['href'], '../floor3-reconstruction/index.html')
        self.assertNotIn('floor1', links)

    def test_release_catalogue_ignores_unlisted_working_previews(self):
        output = self.preview('building-reconstruction')
        self.preview('floor3-reconstruction')
        links = Links(navigation(output, building=True, catalog=['building-reconstruction', 'floor1-reconstruction'])).links
        self.assertIn('floor1', links)
        self.assertNotIn('floor3', links)

    def test_planned_floor_is_linked_before_its_overview_is_written(self):
        output = self.preview('room-v-reconstruction')
        links = Links(navigation(output, 'floor3', expected=['floor3-reconstruction'])).links
        self.assertIn('floor3', links)
        self.assertNotIn('building', links, 'Do not invent a link to an unbuilt building')

    def test_editor_link_is_opt_in_for_working_builds(self):
        output = self.preview('building-reconstruction')
        self.assertNotIn('editor', Links(navigation(output, building=True)).links)
        link = Links(navigation(output, building=True, editor_url='http://127.0.0.1:8765/')).links['editor']
        self.assertEqual(link['href'], 'http://127.0.0.1:8765/')
        self.assertEqual(link['target'], '9e71-editor')


if __name__ == '__main__':
    unittest.main()
