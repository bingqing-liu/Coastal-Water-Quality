# Contributing

Contributions are welcome, and they are greatly appreciated! Every little bit
helps, and credit will always be given. You can contribute in the ways listed below.

## Report Bugs

Report bugs using GitHub issues.

If you are reporting a bug, please include:

* Your operating system name and version.
* Any details about your local setup that might be helpful in troubleshooting.
* Detailed steps to reproduce the bug.

## Fix Bugs

Look through the GitHub issues for bugs. Anything tagged with "bug" and "help
wanted" is open to whoever wants to implement it.

## Implement Features

Look through the GitHub issues for features. Anything tagged with "enhancement"
and "help wanted" is open to whoever wants to implement it.

## Write Documentation

Improvements to the EMIT user guide and the research website are welcome.

## Submit Feedback

The best way to send feedback is to file an issue on GitHub.

If you are proposing a feature:

* Explain in detail how it would work.
* Keep the scope as narrow as possible, to make it easier to implement.
* Remember that this is a volunteer-driven project, and that contributions
  are welcome :)

## Get Started

Ready to contribute? Here's how to set up Coastal Water Quality for local development.

1. Fork the repo on GitHub.
2. Clone your fork locally.
3. Create a separate Python environment. Use the website setup below for documentation changes or the [EMIT Quick Start](README.md#emit-quick-start) for inference changes.
4. Create a branch for local development and make changes locally.
5. Commit your changes and push your branch to GitHub.
6. Submit a pull request through the GitHub website.

## Build the website locally

From the repository root, install the Jupyter Book dependencies in a separate Python environment, then build the site:

```sh
python -m pip install -r requirements.txt
jupyter-book build .
```

Open `_build/html/index.html` to preview it.

These commands build the documentation site only. To run the models, follow the [EMIT Quick Start](README.md#emit-quick-start).

## Code of Conduct

Please note that the Coastal Water Quality project is released with a [Contributor Code of Conduct](CONDUCT.md). By contributing to this project you agree to abide by its terms.
