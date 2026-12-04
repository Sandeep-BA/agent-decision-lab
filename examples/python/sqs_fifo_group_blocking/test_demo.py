"""Expected-outcome integration checks. Author: Sandeep Belgavi."""
import unittest
from demo import run
class Outcomes(unittest.TestCase):
    def test_documented_outcomes(self):
        self.assertIs(run()["tested"],True)
if __name__=="__main__":unittest.main()
