"""Offline checks for the discovery and review boundary."""
import io
import unittest

from PIL import Image, UnidentifiedImageError

from collect import candidates, inspect_image
from gallery import classify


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


if __name__ == '__main__':
    unittest.main()
