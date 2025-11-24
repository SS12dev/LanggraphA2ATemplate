"""Setup script for LangGraph A2A Template."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="langgraph-a2a-template",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="A modular template for building multiagent systems using LangGraph and A2A protocol",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/langgraph-a2a-template",
    packages=find_packages(exclude=["tests", "examples"]),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Application Frameworks",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.10",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=8.0.0",
            "pytest-asyncio>=0.23.0",
            "black>=24.0.0",
            "ruff>=0.3.0",
            "mypy>=1.9.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "a2a-server-simple=examples.run_langgraph_create_agent:main",
            "a2a-server-multiagent=examples.run_langgraph_custom:main",
            "a2a-server-langchain=examples.run_langchain_agent:main",
        ],
    },
)
