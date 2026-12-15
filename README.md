# C3-C4 cage contour fit (web page)

This branch holds the published web page only. GitHub Pages serves it at
https://astcgt.github.io/biocage-stimulation-test-1/

- `index.html` - interactive 3D viewer with the validation figures. You can also open your own STL file in it (it stays in the browser) and measure its gap to C3 and C4. It is self-contained (three.js r128, MIT licence, is inlined), so it also works offline.
- `stl/` - the print files (binary STL, mm) and the printed reference ring `Ring_With_Pores_Final.stl`. `parts.json` gives the offset of each print file in the disc frame.
- `validation/` - contour-fit numbers (csv, json, md) and figures.

The page is generated on `main` by `scripts/9_print/h64_print_models.py` (STL files) and
`scripts/9_print/h65_print_contour_check.py` (validation and page). To update the site, run
those scripts, copy the outputs here and push this branch.

---

# C3-C4 cage 貼合輪廓（網頁）

這個分支只放公開的網頁。GitHub Pages 的網址是
https://astcgt.github.io/biocage-stimulation-test-1/

- `index.html`：互動 3D 檢視器，附驗證圖。網頁已內含 three.js r128（MIT 授權），所以離線也能用。也可以在網頁裡開啟自己的 STL 檔（檔案只在瀏覽器裡讀，不會上傳），量它到 C3 和 C4 的間隙。
- `stl/`：列印檔（二進位 STL，單位 mm）和實際印過的參考環 `Ring_With_Pores_Final.stl`。`parts.json` 記錄每個列印檔在椎間盤座標系裡的位移。
- `validation/`：貼合輪廓的數值（csv、json、md）和圖。

網頁由 `main` 分支上的程式產生：`scripts/9_print/h64_print_models.py`（產生 STL 檔）和
`scripts/9_print/h65_print_contour_check.py`（驗證並產生網頁）。要更新網站，就重跑這兩個程式，
把輸出複製到這個分支，再推上去。
