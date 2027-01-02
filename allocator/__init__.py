"""
Allocator: Optimally Allocate Geographically Distributed Tasks

A modern Python package for geographic task allocation, clustering, and routing optimization.

Key Features:
- Cluster geographic points into balanced groups
- Find optimal routes through locations (TSP solving)
- Assign points to closest workers/centers
- Multiple distance metrics (euclidean, haversine, OSRM, Google Maps)
- Clean API with structured results and rich metadata
- Unified CLI with beautiful terminal output

Quick Start:
    >>> import allocator
    >>> import pandas as pd
    >>>
    >>> # Create sample data
    >>> data = pd.DataFrame({
    ...     'longitude': [101.0, 101.1, 101.2],
    ...     'latitude': [13.0, 13.1, 13.2]
    ... })
    >>>
    >>> # Cluster locations
    >>> result = allocator.cluster(data, n_clusters=2)
    >>> print(result.labels)
    >>>
    >>> # Find optimal route
    >>> route = allocator.shortest_path(data, method='ortools')
    >>> print(route.route)

For more examples: https://geosensing.github.io/allocator/
"""

import logging
import sys
import warnings
from importlib.metadata import version

warnings.filterwarnings("ignore", message=".*SwigPyPacked.*")
warnings.filterwarnings("ignore", message=".*SwigPyObject.*")
warnings.filterwarnings("ignore", message=".*swigvarlink.*")

from .api import (
    ClusterResult,
    ComparisonResult,
    ItineraryResult,
    RandomWalkResult,
    RouteResult,
    SortResult,
    assign_to_closest,
    cluster,
    create_itineraries,
    distance_assignment,
    kmeans,
    random_walk,
    shortest_path,
    sort_by_distance,
    tsp_christofides,
    tsp_google,
    tsp_ortools,
    tsp_osrm,
)
from .distances import (
    euclidean_distance_matrix,
    get_distance_matrix,
    google_distance_matrix,
    haversine_distance_matrix,
    latlon2xy,
    osrm_distance_matrix,
    xy2latlog,
)
from .viz.plotting import plot_assignments, plot_clusters, plot_comparison, plot_route

__version__ = version("allocator")

__all__ = [
    # Result types
    "ClusterResult",
    "ComparisonResult",
    "ItineraryResult",
    "RandomWalkResult",
    "RouteResult",
    "SortResult",
    # Main functions
    "assign_to_closest",
    "cluster",
    "create_itineraries",
    "distance_assignment",
    # Distance utilities
    "euclidean_distance_matrix",
    "get_distance_matrix",
    "get_logger",
    "google_distance_matrix",
    "haversine_distance_matrix",
    # Specific methods
    "kmeans",
    "latlon2xy",
    "osrm_distance_matrix",
    # Visualization
    "plot_assignments",
    "plot_clusters",
    "plot_comparison",
    "plot_route",
    # Random walk
    "random_walk",
    # Logging utilities
    "setup_logging",
    "shortest_path",
    "sort_by_distance",
    "tsp_christofides",
    "tsp_google",
    "tsp_ortools",
    "tsp_osrm",
    "xy2latlog",
]


def setup_logging(level: int = logging.INFO) -> logging.Logger:
    """
    Set up logging configuration for the allocator package.

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR)

    Returns:
        The configured package logger.
    """
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )

    logger = logging.getLogger("allocator")
    logger.setLevel(level)

    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a specific module.

    Args:
        name: Module name (typically __name__)

    Returns:
        Logger instance
    """
    return logging.getLogger(f"allocator.{name}")


setup_logging()
