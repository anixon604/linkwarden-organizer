#!/usr/bin/env python3
"""Setup script for Linkwarden Organizer."""

from setuptools import setup, find_packages

# Read the README file
with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

# Read requirements
with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="linkwarden-organizer",
    version="0.1.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="A self-contained Python script to organize Linkwarden links using OpenAI",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/linkwarden-organizer",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Internet :: WWW/HTTP",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.8.1",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "organize-links=linkwarden_organizer.main:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)

