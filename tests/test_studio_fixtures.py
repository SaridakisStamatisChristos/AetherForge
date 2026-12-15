import unittest
from tests.studio_fixtures import fixtures
from aetherforge.studio_profiles import PROFILES
from aetherforge.studio_contract import source_tree
class FixtureTests(unittest.TestCase):
    def test_all_profiles_have_fixtures(self):
        fs=fixtures();self.assertEqual(set(fs),set(PROFILES))
        for profile,(spec,source) in fs.items():
            self.assertEqual(spec.profile,profile)
            self.assertEqual(len(spec.training),1);self.assertEqual(len(spec.holdout),1)
            source_tree(source,PROFILES[profile].required)
