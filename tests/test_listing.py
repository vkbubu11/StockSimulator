import unittest

import pandas as pd

from calibrate import NOT_COMMON


class Names(unittest.TestCase):
    def test_only_whole_words_are_excluded(self):
        names = pd.Series({"UAL": "United Airlines Holdings, Inc. - Common Stock", "BHF": "Brighthouse Financial, Inc. - Common Stock", "CTBI": "Community Trust Bancorp, Inc. - Common Stock",
                           "UNIT": "Uniti Group Inc. - Common Stock", "AACIU": "Acquisition Corp - Units", "AACIW": "Acquisition Corp - Warrant", "XR": "Some Corp - Rights",
                           "FP": "Bank - Depositary Shares, 5% Series A Preferred Stock", "N": "Corp - 6.25% Senior Notes due 2030", "SN": "Corp - Subordinated Debentures"})
        self.assertEqual(names.index[~names.str.contains(NOT_COMMON, case=False)].tolist(), ["UAL", "BHF", "CTBI", "UNIT"])


if __name__ == "__main__":
    unittest.main()
