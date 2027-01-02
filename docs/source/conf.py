"""Sphinx settings shared by the package fleet."""

from py_canon.sphinx import configure

configure(globals())
myst_heading_anchors = 3
html_static_path = ["_static"]
globals()["extensions"].append("sphinx_design")
globals()["myst_enable_extensions"].extend(["linkify", "tasklist", "substitution", "attrs_inline"])
