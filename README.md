# C3-C4 cage contour fit (web page)

This branch holds the published web page only. GitHub Pages serves it at
https://astcgt.github.io/biocage-stimulation-test-1/

- `index.html` - interactive 3D viewer with the validation figures. You can also open your own STL file in it (it stays in the browser) and measure its gap to C3 and C4. It is self-contained (three.js r128, MIT licence, is inlined), so it also works offline.
- `stl/` - the print files (binary STL, mm) and the printed reference ring `Ring_With_Pores_Final.stl`. `parts.json` gives the offset of each print file in the disc frame.
- `validation/` - contour-fit numbers (csv, json, md) and figures.

The page is generated on `main` by `scripts/9_print/h64_print_models.py` (STL files) and
`scripts/9_print/h65_print_contour_check.py` (validation and page). To update the site, run
those scripts, copy the outputs here and push this branch.
