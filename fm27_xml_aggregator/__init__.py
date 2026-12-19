"""Merge independently validated FM27 Editor XML exports."""

from .core import AggregationError, ExistingOutputError, build

__all__ = ["AggregationError", "ExistingOutputError", "build"]
