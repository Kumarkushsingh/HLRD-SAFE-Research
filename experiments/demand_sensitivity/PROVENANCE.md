# Sensitivity evidence and provenance

The experiment overview and reproduction commands are in [README.md](README.md). These records explain the evidence sources and final run selection.

## Source records

The compact [selected-evidence.zip](selected-evidence.zip) contains 239 indexed files from the five selected runs, including saved solutions and contexts, generated sources, review dossiers, approvals and qualification records. Its files are byte-identical to their source-export members. Asset checksums are in [MANIFEST.json](MANIFEST.json).

The supplied source export contains 14 retained local run records. Its SHA-256 is `71219d5c8aa45fb75845cce6846650ff5b7330f0fbff5f59dea966de5ab2541d`. The [source-export audit](source_export_audit.json) verified 656 indexed file hashes and sizes, 82 retained sources, 14 compiled dossier bundles and one preserved unavailable compilation attempt. All 608 files from the preceding export were byte-identical. The full source export is not required for the compact reproduction command.

## Final run selection

[selection.json](selection.json) identifies one primary run for each demand level. W=50,75,100,125 use the original four sensitivity runs. W=150 uses the independently reviewed rerun ending `94bd072592`, whose saved cost components reconcile with the objective and quantity-weighted coefficients.

The preceding W=150 attempt had a valid saved primal and matching total objective, but its generated extractor omitted vehicle multiplicities from a diagnostic subtotal. Its original records remain outside the primary series in source provenance. No saved subtotal, outcome, approval or generated code was overwritten. Replacement selection followed accounting consistency, not a lower objective. The compact archive and main table contain only the selected five runs.

These sensitivity runs were collected separately from the historical main campaign. They provide the selected evidence series for the current figure; they do not restore unavailable original historical Figure 8 records. The selected W=125 incumbent is 15,352.76, distinct from the older 15,348.12 reference value.

## Verification scope

Each selected saved solution independently passes all 13 residual feasibility families with tolerance 1e-5. Maximum residual across the five solutions is approximately 7.11e-15. The archived validator's source hash matches the qualified source manifest. Cost components are independently recomputed from saved quantities and grounded coefficients. Accepted code, container result, final formulation, approval and review-PDF bindings were checked.

This replay does not execute generated code, optimize a model, repeat every formulation/code acceptance gate, create human approvals or independently prove global optimality. Native solver gaps remain recorded evidence. The external study-plan files were not supplied in the export; per-run controls, specifications and their identities were checked directly. Explicit execution-time verification of all extracted diagnostic subtotals remains a prospective validation improvement; archived engines and acceptance policies are unchanged.

The supplied final W=150 report PDF hash matches its compilation log, and its contents were inspected. The report output-directory manifest/CSV/JSON were not included in this evidence audit, so individual output hashes for those files are not claimed verified here.

## Figure assets

Only `figures/figure8.pdf` is distributed as the canonical experiment figure. It uses the verified CSV and the right-axis label Allocated inter-hub vehicles. Earlier raster variants remain accessible in Git history. The author-supplied raster was 2048 x 1501 pixels without embedded DPI metadata. Plot regeneration produces the vector PDF directly; no pixel-identical reproduction of the author raster is claimed.
