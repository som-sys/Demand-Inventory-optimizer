# Portfolio update

No source code, original input files, forecasting models, SQL, Power BI model or analytical methodology have been modified.

- Added current application screenshots showing the actual public forecast and current local inventory and cost-policy sections. Kept earlier screenshot files as history.
- Added direct links to the three synthetic input CSVs and clearer instructions for using them.
- Expressed the tea reorder point as approximately 90.6 rather than claiming more precision than the app consistently displays.
- Verified the public sample dashboard loaded and showed 3,093 expected units, four current reorder recommendations and 15.83% simulated savings at the 95% target. The current local checks and original tests reproduced the core result.

The existing public Streamlit URL remains unchanged.

## Power BI-first upgrade (2026-12-29)

- Base revision: 31c2fa57769efd73929d8781b9dd83256929e4e4.
- Six-page PBIP source: 43 visual definitions, 43 DAX measures, 8 model tables and 8 relationships.
- Added calendar, disconnected service target, product economics/ABC and procurement planning, with M sources, theme, SQL reconciliation, and two refresh-ready synthetic sample sets.
- Original app, forecasting, inventory, upload, pipeline, dependencies and deployment link are unchanged. The walkthrough test now correctly checks the three-file retail ZIP without treating the separate combined CSV as a required ZIP member.
- Local validation: 27 tests passed using pinned forecasting dependencies and Python 3.12.16, with unrelated environment pytest auto-plugin loading disabled. Includes Streamlit sample test, static report field/layout checks and SQLite checks on both committed sample snapshots.
- Desktop rendering, M refresh, DAX execution and PBIX export of the upgraded report were not performed here. Six new previews are offline visualizations, not screenshots of Power BI Desktop; original Desktop captures are preserved for historical reference.
- The 75/15/10 split is how the portfolio is positioned, not a measured implementation ratio. Supplier-level performance is not available from the data, so procurement analysis uses lead time and purchase values.
