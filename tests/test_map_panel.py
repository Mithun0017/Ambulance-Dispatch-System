import unittest

from ui.map_panel import MAX_LATITUDE, MapCanvas


class MapProjectionTests(unittest.TestCase):
    def test_projection_round_trips_geographic_coordinates(self):
        latitude, longitude = 31.5204, 74.3587

        x, y = MapCanvas.project(latitude, longitude, 14)
        actual_latitude, actual_longitude = MapCanvas.unproject(x, y, 14)

        self.assertAlmostEqual(actual_latitude, latitude, places=7)
        self.assertAlmostEqual(actual_longitude, longitude, places=7)

    def test_projection_clamps_latitudes_to_web_mercator_limit(self):
        x, y = MapCanvas.project(90, 0, 5)
        latitude, _ = MapCanvas.unproject(x, y, 5)

        self.assertAlmostEqual(latitude, MAX_LATITUDE, places=6)


if __name__ == "__main__":
    unittest.main()
