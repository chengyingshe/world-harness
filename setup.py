"""Legacy build entry point; version and description are read from pyproject.toml."""
from pathlib import Path
import re
from setuptools import find_packages, setup

metadata = (Path(__file__).parent / "pyproject.toml").read_text()
name = re.search(r'^name = "([^"]+)"', metadata, re.M).group(1)
version = re.search(r'^version = "([^"]+)"', metadata, re.M).group(1)
description = re.search(r'^description = "([^"]+)"', metadata, re.M).group(1)
setup(name=name, version=version, description=description,
      package_dir={"": "src"}, packages=find_packages("src"))
