<!-- PORTFOLIO_VISUAL_START -->
<p align="center">
  <img src="assets/portfolio-header.gif" width="960" alt="X-ray Parameter Trend Explorer · Inspect pairwise trends in timing and spectral parameters.">
</p>
<!-- PORTFOLIO_VISUAL_END -->

# X-ray Parameter Trend Explorer

[X-ray Parameter Trend Explorer cover](assets/banner.svg)

[![Quality checks](https://github.com/varunastronomy/xray-parameter-trend-explorer/actions/workflows/quality-checks.yml/badge.svg)](https://github.com/varunastronomy/xray-parameter-trend-explorer/actions/workflows/quality-checks.yml)

Interactive all-pairs plotting and exploratory trend grouping for tabulated X-ray analysis parameters.

> **Scientific boundary:** Uncorrected all-pairs correlations are exploratory screening, not discovery claims; account for multiple testing, deterministic relations, uncertainties, and model covariance.

## Copyright, permission, and mandatory citation

> **COPYRIGHT © 2026 M. VARUN, CHRIST (DEEMED TO BE UNIVERSITY), BENGALURU, INDIA. ALL RIGHTS RESERVED.**
>
> **NO PERMISSION IS GRANTED TO USE, COPY, MODIFY, REDISTRIBUTE, REPUBLISH, OR INCORPORATE THIS SOFTWARE INTO ANOTHER PROJECT WITHOUT PRIOR WRITTEN PERMISSION FROM THE AUTHOR. APPROVED USE REQUIRES CLEAR ATTRIBUTION AND CITATION.**

## Installation and use

```bash
python -m pip install -r requirements.txt
python xray_parameter_trend_explorer.py --help
```

Some interactive scripts do not implement `--help`; run them from a prepared analysis directory and follow their prompts. Read the source-level defaults before execution. Mission-specific programs additionally require the relevant mission software, calibration, network access, and data layout.

## Provenance and validation

The scientific source is copied from `interactive_csv_parameter_plotter.py` in the private research archive. The archived original remains unchanged. Repository checks validate Python syntax only. No real observation, mission pipeline, fit, download, plot suite, or scientific result was executed or validated for publication. Outputs must be inspected before scientific use.

No open-source license is granted. Citation metadata are in [`CITATION.cff`](CITATION.cff).

## Author

**M. Varun**<br>X-ray astronomy researcher and scientific Python developer<br>CHRIST (Deemed to be University), Bengaluru, India<br>[GitHub: varunastronomy](https://github.com/varunastronomy)
