# Coastal Water Quality

**Satellite remote sensing for coastal water quality**

This research website brings together **EMIT, PACE, and Sentinel** satellite observations to study water quality in coastal and estuarine waters. The current runnable example uses EMIT to map chlorophyll-a, total suspended solids, and colored dissolved organic matter absorption.

- [Visit the research website](https://bingqing-liu.github.io/Coastal-Water-Quality/)
- [Follow the step-by-step EMIT guide](https://bingqing-liu.github.io/Coastal-Water-Quality/book/emit-water-quality.html)
- [Browse the EMIT workflow and pretrained models](emit/workflow/)

## Build the website locally

From the repository root, install the Jupyter Book dependencies in a separate Python environment, then build the site:

```sh
python -m pip install -r requirements.txt
jupyter-book build .
```

Open `_build/html/index.html` to preview it.

## Contributors

We welcome and recognize all contributions. You can see a list of current contributors in the [contributors tab](https://github.com/giswqs/jupyter-book-demo/graphs/contributors).

## Credits

This project is created using the excellent open source [Jupyter Book project](https://jupyterbook.org/) and the [executablebooks/cookiecutter-jupyter-book template](https://github.com/executablebooks/cookiecutter-jupyter-book).
