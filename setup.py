from setuptools import find_packages, setup

setup(
    name="dify-knowledge-base-management",
    version="0.1.0",
    description="Python SDK for managing Dify knowledge bases (datasets) for RAG applications",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="leeroopedia",
    python_requires=">=3.10",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    install_requires=[
        "requests>=2.31.0,<3.0.0",
        "pyyaml>=6.0,<7.0",
        "pydantic>=2.0,<3.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0",
            "pytest-cov>=4.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "dify-kb=dify_knowledge.cli:main",
        ],
    },
)
