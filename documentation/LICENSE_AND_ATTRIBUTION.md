# Licences and attribution

Copyright 2026 Yao Fang, Xiaokui Wang and Yao Xiao, for the authors' own contributions. The archive uses component-level licensing; the licences do not extend to third-party content for which the authors cannot grant rights.

- `code/` and `examples/`: MIT for the author-controlled code, as set out in `LICENSE_CODE.txt`.
- `README.md`, `CITATION.cff`, `documentation/`, `specifications/`, `results/`, `classifier_thresholds.csv`, the dependency specifications and file manifest: CC BY 4.0 for the authors' original text, specifications, selection/arrangement and eligible aggregate contributions (https://creativecommons.org/licenses/by/4.0/). Attribute the authors, this archive and its version; indicate changes. Third-party source facts, names, product identifiers and rights are not relicensed. The licence does not grant access to or redistribution rights for the underlying commercial candidate inventory.
- Landsat product identifiers in the scene manifests refer to USGS public-domain products; original provider attribution is retained. No Landsat imagery is bundled.
- The dependency lists identify external packages, which retain their own licences; no third-party library distributions are bundled.

Upstream sources and attribution (licence review, 30 November 2026):
- USGS Landsat Collection 2 Level-2, public-domain source imagery: https://www.usgs.gov/landsat-missions/landsat-collection-2-level-2-science-products ; https://doi.org/10.5066/P9OGBGM6 . Reconstructed GEE script, not original export.
- ASPECT 2020, Ju et al., https://doi.org/10.1038/s41597-025-05401-1 ; dataset record https://figshare.com/articles/dataset/100-m_resolution_Age-Stratified_Population_Estimation_from_the_2020_China_Census_by_Township_ASPECT_/27323106 (CC BY 4.0; exact historic version and calibration input rights still unresolved).
- ESA WorldCover 2021 v200, Zanaga et al., https://doi.org/10.5281/zenodo.7254221 (CC BY 4.0); attribution https://esa-worldcover.org/en/data-access .
- OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright ; https://osmfoundation.org/wiki/Licence/Licence_and_Legal_FAQ . No OSM geometry included.
- AMap: https://lbs.amap.com/pages/terms/ ; acquisition method and permissions for the actual 2025 dataset unverified. No API acquisition claim. No licence assumption for raw/derived record and exact cell data. Restricted access does not itself confer redistribution permission.
- Administrative boundaries and population calibration source rights remain unresolved. No raw files included.


WorldCover attribution: © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. ASPECT v1 dataset: https://doi.org/10.6084/m9.figshare.27323106.v1 (CC BY 4.0). Exact local upstream file identity and district calibration provenance remain incompletely verified; neither real demand-side nor component classifier input tables are included. No AMap record-level data, real cell outputs, or boundary geometries are distributed. This archive does not grant any AMap, OSM, administrative-boundary or population-source rights beyond applicable upstream licences.
