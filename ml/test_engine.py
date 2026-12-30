import math
import unittest
from ml.engine import initial_mastery, predict_correct, update_mastery, model_info

class EngineTests(unittest.TestCase):
    def test_predictions_and_updates(self):
        for skill in ('arithmetic','fractions','decimals','percentages','algebra','geometry','unknown'):
            p=initial_mastery(skill)
            self.assertLess(0,p); self.assertLess(p,1)
            self.assertLess(predict_correct(0,skill),predict_correct(1,skill))
            self.assertLess(update_mastery(p,False,skill),update_mastery(p,True,skill))
            for correct in (True,False)*200:
                p=update_mastery(p,correct,skill)
                self.assertTrue(math.isfinite(p) and 0<=p<=1)
    def test_reject_invalid_inputs(self):
        for value in (True,-1,1.1,math.nan,math.inf,'0.2'):
            with self.assertRaises(ValueError): predict_correct(value,'fractions')
        with self.assertRaises(ValueError): update_mastery(.5,'false','fractions')
    def test_metrics_and_metadata(self):
        info=model_info()
        self.assertEqual(info['training_status'],'trained_on_real_data')
        self.assertGreater(info['test_attempts'],1000)
        info['source']['name']='tampered'
        self.assertNotEqual(model_info()['source']['name'],'tampered')
