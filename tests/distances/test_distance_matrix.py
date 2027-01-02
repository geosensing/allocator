"""
Tests for distance matrix calculations.
"""

import unittest
from unittest.mock import MagicMock, patch

import numpy as np
import requests

from allocator.distances import get_distance_matrix, google_routes_distance_matrix
from allocator.distances.external_apis import google_distance_matrix


class TestDistanceMatrix(unittest.TestCase):
    """Test distance matrix calculation functions."""

    def setUp(self):
        """Set up test data."""
        # Geographic coordinates (longitude, latitude) for realistic testing
        self.geo_points_a = np.array(
            [
                [101.0, 13.0],  # Bangkok area
                [101.001, 13.0],  # Very close point (about 111m east)
                [101.0, 13.001],  # Very close point (about 111m north)
            ]
        )

        self.geo_points_b = np.array(
            [
                [101.0005, 13.0005],  # Between first points
                [101.002, 13.002],  # Further away
            ]
        )

        # Additional geographic points for more testing
        self.geo_points = np.array(
            [
                [101.0, 13.0],  # Bangkok area
                [101.1, 13.1],
                [101.2, 13.2],
            ]
        )

    def test_euclidean_distance_same_points(self):
        """Test euclidean distance matrix for same set of points."""
        distances = get_distance_matrix(self.geo_points_a, method="euclidean")

        self.assertEqual(distances.shape, (3, 3))

        # Diagonal should be zero
        np.testing.assert_array_almost_equal(np.diag(distances), [0, 0, 0])

        # Matrix should be symmetric
        np.testing.assert_array_almost_equal(distances, distances.T)

        # Check that distances are reasonable (should be around 111m for 0.001 degree differences)
        # Distance from (101.0, 13.0) to (101.001, 13.0) should be about 111m
        self.assertGreater(distances[0, 1], 100)  # At least 100m
        self.assertLess(distances[0, 1], 150)  # Less than 150m

        # Distance from (101.0, 13.0) to (101.0, 13.001) should be about 111m
        self.assertGreater(distances[0, 2], 100)  # At least 100m
        self.assertLess(distances[0, 2], 150)  # Less than 150m

        # Distance from points 1 to 2 should be reasonable (about 157m for diagonal)
        self.assertGreater(distances[1, 2], 140)  # At least 140m
        self.assertLess(distances[1, 2], 180)  # Less than 180m

    def test_euclidean_distance_different_points(self):
        """Test euclidean distance matrix between different point sets."""
        distances = get_distance_matrix(self.geo_points_a, self.geo_points_b, method="euclidean")

        self.assertEqual(distances.shape, (3, 2))

        # All distances should be positive and reasonable for geographic coordinates
        self.assertTrue(np.all(distances > 0))
        self.assertTrue(np.all(distances < 1000))  # Should be less than 1km for close points

    def test_haversine_distance(self):
        """Test haversine distance calculation."""
        distances = get_distance_matrix(self.geo_points, method="haversine")

        self.assertEqual(distances.shape, (3, 3))

        # Diagonal should be zero
        np.testing.assert_array_almost_equal(np.diag(distances), [0, 0, 0])

        # Matrix should be symmetric
        np.testing.assert_array_almost_equal(distances, distances.T)

        # All distances should be positive (except diagonal)
        self.assertTrue(np.all(distances >= 0))

        # Distances should be reasonable for geographic coordinates
        # (roughly in kilometers for these coordinates)
        self.assertTrue(np.all(distances[distances > 0] > 1000))  # At least 1km
        self.assertTrue(np.all(distances < 100000))  # Less than 100km

    def test_invalid_distance_method(self):
        """Test error handling for invalid distance method."""
        with self.assertRaises(ValueError) as cm:
            get_distance_matrix(self.geo_points_a, method="invalid_method")

        self.assertIn("Unknown distance method", str(cm.exception))

    def test_empty_points(self):
        """Test behavior with empty point arrays."""
        empty_points = np.array([]).reshape(0, 2)

        distances = get_distance_matrix(empty_points, method="euclidean")

        self.assertEqual(distances.shape, (0, 0))

    def test_single_point(self):
        """Test distance matrix with single point."""
        single_point = np.array([[101.0, 13.0]])

        distances = get_distance_matrix(single_point, method="euclidean")

        self.assertEqual(distances.shape, (1, 1))
        self.assertEqual(distances[0, 0], 0.0)

    def test_different_shapes_error(self):
        """Test error handling for points with wrong dimensions."""
        # Points should be 2D coordinates
        wrong_shape = np.array([[1, 2, 3], [4, 5, 6]])  # 3D coordinates

        # Should handle gracefully or raise appropriate error
        try:
            distances = get_distance_matrix(wrong_shape, method="euclidean")
            # If it doesn't raise an error, it should at least work with first 2 dimensions
            self.assertIsNotNone(distances)
        except ValueError, IndexError:
            # This is also acceptable behavior
            pass

    def test_none_points_to(self):
        """Test behavior when points_to is None (should use points_from)."""
        distances = get_distance_matrix(self.geo_points_a, None, method="euclidean")

        # Should be same as get_distance_matrix(self.geo_points_a, self.geo_points_a)
        expected = get_distance_matrix(self.geo_points_a, self.geo_points_a, method="euclidean")

        np.testing.assert_array_almost_equal(distances, expected)

    def test_distance_matrix_properties(self):
        """Test mathematical properties of distance matrices."""
        distances = get_distance_matrix(self.geo_points_a, method="euclidean")

        # Triangle inequality: d(a,c) <= d(a,b) + d(b,c)
        for i in range(len(self.geo_points_a)):
            for j in range(len(self.geo_points_a)):
                for k in range(len(self.geo_points_a)):
                    triangle_sum = distances[i, j] + distances[j, k]
                    self.assertLessEqual(
                        distances[i, k], triangle_sum + 1e-10
                    )  # Small tolerance for floating point

    def test_haversine_vs_euclidean(self):
        """Test that haversine and euclidean give different results for geographic data."""
        euclidean_dist = get_distance_matrix(self.geo_points, method="euclidean")
        haversine_dist = get_distance_matrix(self.geo_points, method="haversine")

        # Should be different (haversine accounts for Earth's curvature)
        self.assertFalse(np.allclose(euclidean_dist, haversine_dist))

        # Haversine distances should generally be larger for geographic coordinates
        # (except for very small distances where the difference is negligible)
        non_zero_mask = euclidean_dist > 1e-6
        if np.any(non_zero_mask):
            # At least some haversine distances should be larger
            self.assertTrue(np.any(haversine_dist[non_zero_mask] > euclidean_dist[non_zero_mask]))

    def test_distance_matrix_symmetry(self):
        """Test that distance matrices are symmetric for same point sets."""
        for method in ["euclidean", "haversine"]:
            with self.subTest(method=method):
                distances = get_distance_matrix(self.geo_points_a, method=method)

                # Should be symmetric
                np.testing.assert_array_almost_equal(distances, distances.T)

    def test_distance_matrix_zero_diagonal(self):
        """Test that diagonal elements are zero for same point sets."""
        for method in ["euclidean", "haversine"]:
            with self.subTest(method=method):
                distances = get_distance_matrix(self.geo_points_a, method=method)

                # Diagonal should be zero
                diagonal = np.diag(distances)
                np.testing.assert_array_almost_equal(diagonal, np.zeros_like(diagonal))

    def test_consistent_results(self):
        """Test that multiple calls give consistent results."""
        dist1 = get_distance_matrix(self.geo_points_a, method="euclidean")
        dist2 = get_distance_matrix(self.geo_points_a, method="euclidean")

        np.testing.assert_array_equal(dist1, dist2)

    def test_google_routes_method_requires_credentials(self):
        """Test that google_routes method requires credentials."""
        import os

        old_creds = os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
        try:
            with self.assertRaises(ValueError) as cm:
                get_distance_matrix(self.geo_points_a, method="google_routes")
            self.assertIn("authentication", str(cm.exception).lower())
        finally:
            if old_creds:
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = old_creds

    def test_google_method_deprecation_warning(self):
        """Test that google method emits deprecation warning."""
        import warnings

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            with self.assertRaises(ValueError):
                get_distance_matrix(self.geo_points_a, method="google")

            self.assertEqual(len(w), 1)
            self.assertTrue(issubclass(w[0].category, DeprecationWarning))
            self.assertIn("legacy", str(w[0].message).lower())


class TestProgressCallback(unittest.TestCase):
    """Test progress callback functionality."""

    def setUp(self):
        self.geo_points = np.array(
            [
                [101.0, 13.0],
                [101.1, 13.1],
            ]
        )

    @patch("allocator.distances.external_apis.requests.get")
    def test_osrm_progress_callback(self, mock_get):
        """Test OSRM distance matrix calls progress callback."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"durations": [[0, 100], [100, 0]]}
        mock_get.return_value = mock_response

        progress_calls = []

        def on_progress(current, total, message):
            progress_calls.append((current, total, message))

        get_distance_matrix(
            self.geo_points, method="osrm", on_progress=on_progress, osrm_max_table_size=100
        )

        self.assertEqual(len(progress_calls), 1)
        self.assertEqual(progress_calls[0][0], 1)
        self.assertEqual(progress_calls[0][1], 1)

    @patch("allocator.distances.external_apis.requests.get")
    def test_osrm_blocks_preserve_order(self, mock_get):
        responses = [MagicMock(status_code=200) for _ in range(4)]
        for response, duration in zip(responses, [0, 7, 10, 0], strict=True):
            response.json.return_value = {"durations": [[duration]]}
        mock_get.side_effect = responses
        matrix = get_distance_matrix(self.geo_points, method="osrm", osrm_max_table_size=1)
        np.testing.assert_array_equal(matrix, [[0, 7], [10, 0]])

    @patch("allocator.distances.external_apis.requests.get")
    def test_osrm_failure_never_returns_a_partial_matrix(self, mock_get):
        first = MagicMock(status_code=200)
        first.json.return_value = {"durations": [[0]]}
        mock_get.side_effect = [first, MagicMock(status_code=503)]
        with self.assertRaises(requests.HTTPError):
            get_distance_matrix(self.geo_points, method="osrm", osrm_max_table_size=1)

    @patch("allocator.distances.external_apis.googlemaps.Client")
    def test_google_failure_never_returns_a_partial_matrix(self, client):
        client.return_value.distance_matrix.side_effect = RuntimeError("service unavailable")
        with self.assertRaisesRegex(ValueError, "service unavailable"):
            google_distance_matrix(self.geo_points, api_key="test")


class TestGoogleRoutesAPI(unittest.TestCase):
    """Test Google Routes API implementation."""

    def setUp(self):
        self.geo_points = np.array(
            [
                [101.0, 13.0],
                [101.1, 13.1],
                [101.2, 13.2],
            ]
        )

    def test_google_routes_requires_credentials(self):
        """Test that google_routes_distance_matrix requires credentials."""
        import os

        old_creds = os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
        try:
            with self.assertRaises(ValueError) as cm:
                google_routes_distance_matrix(self.geo_points)
            self.assertIn("authentication", str(cm.exception).lower())
        finally:
            if old_creds:
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = old_creds

    @patch("allocator.distances.external_apis.routing_v2.RoutesClient")
    def test_google_routes_matrix_construction(self, mock_client_class):
        """Test that google_routes correctly builds matrix from indexed response."""
        import os
        from datetime import timedelta

        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "/fake/path.json"

        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        from google.maps import routing_v2

        mock_elements = []
        for oi in range(3):
            for di in range(3):
                element = MagicMock()
                element.condition = routing_v2.RouteMatrixElementCondition.ROUTE_EXISTS
                element.origin_index = oi
                element.destination_index = di
                element.duration = timedelta(seconds=600 * abs(oi - di))
                element.distance_meters = 5000 * abs(oi - di)
                mock_elements.append(element)

        mock_client.compute_route_matrix.return_value = mock_elements

        result = google_routes_distance_matrix(self.geo_points)

        self.assertEqual(result.shape, (3, 3))
        np.testing.assert_array_almost_equal(np.diag(result), [0, 0, 0])
        self.assertEqual(result[0, 1], 600.0)
        self.assertEqual(result[0, 2], 1200.0)
        self.assertEqual(result[1, 0], 600.0)

    @patch("allocator.distances.external_apis.routing_v2.RoutesClient")
    def test_google_routes_progress_callback(self, mock_client_class):
        """Test that google_routes calls progress callback."""
        import os
        from datetime import timedelta

        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "/fake/path.json"

        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        from google.maps import routing_v2

        element = MagicMock()
        element.condition = routing_v2.RouteMatrixElementCondition.ROUTE_EXISTS
        element.origin_index = 0
        element.destination_index = 0
        element.duration = timedelta(seconds=0)
        element.distance_meters = 0
        mock_client.compute_route_matrix.return_value = [element]

        progress_calls = []

        def on_progress(current, total, message):
            progress_calls.append((current, total, message))

        small_points = np.array([[101.0, 13.0]])
        google_routes_distance_matrix(small_points, on_progress=on_progress)

        self.assertEqual(len(progress_calls), 1)
        self.assertEqual(progress_calls[0][0], 1)
        self.assertEqual(progress_calls[0][1], 1)

    @patch("allocator.distances.external_apis.routing_v2.RoutesClient")
    def test_google_routes_distance_meters(self, mock_client_class):
        """Test that google_routes returns distance when duration=False."""
        import os
        from datetime import timedelta

        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "/fake/path.json"

        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        from google.maps import routing_v2

        element = MagicMock()
        element.condition = routing_v2.RouteMatrixElementCondition.ROUTE_EXISTS
        element.origin_index = 0
        element.destination_index = 0
        element.duration = timedelta(seconds=0)
        element.distance_meters = 5000
        mock_client.compute_route_matrix.return_value = [element]

        small_points = np.array([[101.0, 13.0]])
        result = google_routes_distance_matrix(small_points, duration=False)

        self.assertEqual(result[0, 0], 5000)

    @patch("allocator.distances.external_apis.routing_v2.RoutesClient")
    def test_google_routes_travel_mode(self, mock_client_class):
        """Test that google_routes passes travel_mode correctly."""
        import os

        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "/fake/path.json"

        mock_client = MagicMock()
        mock_client_class.return_value = mock_client
        mock_client.compute_route_matrix.return_value = []

        small_points = np.array([[101.0, 13.0]])
        google_routes_distance_matrix(small_points, travel_mode="BICYCLE")

        call_args = mock_client.compute_route_matrix.call_args
        request = call_args.kwargs["request"]
        from google.maps import routing_v2

        self.assertEqual(request.travel_mode, routing_v2.RouteTravelMode.BICYCLE)


if __name__ == "__main__":
    unittest.main()
