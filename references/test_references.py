"""Offline checks for the discovery and review boundary."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, UnidentifiedImageError

from collect import candidates, inspect_image
from gallery import classify, scale_check


class GroundReferences(unittest.TestCase):
    def test_only_selected_images_on_configured_host(self):
        source = dict(page='https://itc.edu.kh/campuses/', selector='img[title^="pp"]',
                      mirror='itc2027.itc.edu.kh', attr='data-src')
        html = b"""
            <img title="pp6" data-src="//itc2027.itc.edu.kh/photos/pp 6.jpg">
            <img title="ww1" data-src="/other.jpg">
            <img title="pp1" data-src="https://other.example/itc.jpg">
            <img title="pp1" data-src="http://itc.edu.kh/itc.jpg">
        """
        self.assertEqual(list(candidates(source, html)), ['https://itc.edu.kh/photos/pp%206.jpg'])

    def test_wiki_original(self):
        source = dict(page='https://example.org/wiki/article', selector='img', wiki_original=True)
        html = b'<img src="/w/uploads/thumb/d/d2/ITC.jpg/120px-ITC.jpg">'
        self.assertEqual(list(candidates(source, html)), ['https://example.org/w/uploads/d/d2/ITC.jpg'])

    def test_changed_image_requires_review(self):
        def sample(colour):
            data = io.BytesIO()
            Image.new('RGB', (12, 8), colour).save(data, 'PNG')
            return inspect_image(data.getvalue())

        photo, changed = sample('red'), sample('blue')
        digest = photo['file'].split('.')[0]
        decisions = {digest: {'target': 'F'}}
        mixed = classify({'a': photo, 'b': photo, 'c': changed}, decisions, {'F'})
        self.assertEqual(len(mixed['F']), 1)
        self.assertEqual(mixed['pending'][0]['similar'], digest)
        self.assertEqual(classify({'a': changed}, decisions, {'F'})['pending'][0]['url'], 'a')
        decisions[digest]['target'] = 'exclude'
        self.assertEqual(dict(classify({'a': photo}, decisions, {'F'})), {})

    def test_html_is_not_a_photo(self):
        with self.assertRaises(UnidentifiedImageError):
            inspect_image(b'<html>no photo</html>')

    def test_scale_check_requires_both_exact_building_f_originals(self):
        pair = [
            dict(target='F', file='court.jpeg', sha256='25ef72f29aad4b5fa632b99487043e58ab1a2da929841d29f400adb7358d9fd3'),
            dict(target='F', file='tower.jpeg', sha256='a37306bc14cbf243cf46e3d1b52b854e58526e190f6d5350e9d03baa1cc72d20'),
        ]
        with tempfile.TemporaryDirectory() as folder, patch('gallery.OUT', Path(folder)):
            page = Path(folder) / 'scale-check.html'
            for override in (dict(target='A'), dict(sha256='changed')):
                self.assertFalse(scale_check([pair[0], dict(pair[1], **override)]))
                self.assertFalse(page.exists())
            self.assertIn(page.name, scale_check(pair))
            html = page.read_text(encoding='utf-8')
            for p in pair:
                self.assertIn(f'href="{p["file"]}"', html)


if __name__ == '__main__':
    unittest.main()
