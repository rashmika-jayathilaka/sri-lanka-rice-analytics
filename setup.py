from typing import List

from setuptools import find_packages, setup

HYPHEN_E_DOT = "-e ."


def get_requirements(file_path: str) -> List[str]:
    """Return the list of requirements, without the editable-install line."""
    with open(file_path) as file_obj:
        requirements = [req.strip() for req in file_obj.readlines() if req.strip()]
    if HYPHEN_E_DOT in requirements:
        requirements.remove(HYPHEN_E_DOT)
    return requirements


setup(
    name="sri_lanka_rice_analytics",
    version="0.1.0",
    author="Rashmika",
    description="Data-driven analysis of rice cultivation in Sri Lanka",
    packages=find_packages(),
    install_requires=get_requirements("requirements.txt"),
)
