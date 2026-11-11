import logging
from math import isfinite

import yaml
from collections import namedtuple

logger = logging.getLogger(__name__)

def read_yaml(filepath):
    """Open a yaml file as python dictionary."""
    with open(filepath) as file:
        return yaml.safe_load(file)


bounds_tuple = namedtuple("bounds", ["minx", "miny", "maxx", "maxy"])


def get_shape_bounds(shapes, buffer=0.5):
    """Get the bounds of a geopandas dataframe of shapes."""
    bounds = shapes.bounds
    return bounds_tuple(
        bounds.minx.min() - buffer,
        bounds.miny.min() - buffer,
        bounds.maxx.max() + buffer,
        bounds.maxy.max() + buffer,
    )


def clip_cutout(cutout, shapes):
    """Clip the cutout to the bounds of the shapes."""
    bounds = get_shape_bounds(shapes)
    clipped = cutout.sel(
        x=slice(bounds.minx, bounds.maxx),
        y=slice(bounds.miny, bounds.maxy),
    )
    return clipped


def clip_layout(layout, shapes):
    """Clip the raster layout to the bounds of the shapes and cutout."""
    bounds = get_shape_bounds(shapes)
    # intersect bounds with cutout bounds
    return layout.rio.clip_box(minx=bounds.minx, miny=bounds.miny, maxx=bounds.maxx, maxy=bounds.maxy)


def check_cutout_coverage(cutout, shapes):
    """Raise ValueError if the cutout's spatial extent does not cover the shapes.

    Compare cell-edge bounds in the cutout CRS, without a distance buffer.
    """
    _check_bounds_coverage(cutout.bounds, cutout.crs, shapes, "cutout")


def check_layout_coverage(layout, shapes):
    """Raise ValueError if the raster layout's extent does not cover the shapes.

    Compare cell-edge bounds in the layout CRS, without a distance buffer.
    Coverage refers to the raster extent, irrespective of zero or nodata cells.
    """
    _check_bounds_coverage(layout.rio.bounds(), layout.rio.crs, shapes, "layout")


def _check_bounds_coverage(bounds, crs, shapes, source, atol=1e-9):
    """Check that source cell-edge bounds fully contain all shapes."""
    if crs is None:
        raise ValueError(f"The {source} must have a CRS to check coverage.")
    if shapes.crs is None:
        raise ValueError("The shapes must have a CRS to check coverage.")
    if shapes.empty:
        raise ValueError("Coverage requires finite bounds and non-empty shapes.")

    source_bounds = bounds_tuple(*map(float, bounds))
    shape_bounds = bounds_tuple(*shapes.to_crs(crs).total_bounds)

    if not all(isfinite(v) for v in (*source_bounds, *shape_bounds)):
        raise ValueError("Coverage requires finite bounds and non-empty shapes.")

    covered = {
        "minx": source_bounds.minx <= shape_bounds.minx + atol,
        "miny": source_bounds.miny <= shape_bounds.miny + atol,
        "maxx": source_bounds.maxx >= shape_bounds.maxx - atol,
        "maxy": source_bounds.maxy >= shape_bounds.maxy - atol,
    }

    exceeded = [name for name, is_covered in covered.items() if not is_covered]

    if exceeded:
        details = ", ".join(
            f"{name}: {source}={getattr(source_bounds, name):g}, "
            f"shapes={getattr(shape_bounds, name):g}"
            for name in exceeded
        )
        logger.warning(
            f"minx: {shape_bounds.minx:g}, {source}={getattr(source_bounds, 'minx'):g}\n",
            f"miny: {shape_bounds.miny:g}, {source}={getattr(source_bounds, 'miny'):g}\n",
            f"maxx: {shape_bounds.maxx:g}, {source}={getattr(source_bounds, 'maxx'):g}\n",
            f"maxy: {shape_bounds.maxy:g}, {source}={getattr(source_bounds, 'maxy'):g}\n",
        )
        raise ValueError(
            f"The {source} bounds do not cover the shapes along "
            f"{', '.join(exceeded)}. {details}"
        )
