# Provenance and normalization notes

The dossier in /app/environment/docs/calibration_dossier.md was assembled from public radiometry and calibration documents, primarily publications from the U.S. National Institute of Standards and Technology. NIST describes detector-based radiometry, spectral responsivity measurement, uncertainty propagation, and spectral irradiance calibration services; these topics are directly relevant to a radiometer uncertainty worker that must combine spectra, uncertainty values, and audit-grade diagnostics.

Sources used:

- James L. Gardner, "Uncertainty Propagation for NIST Visible Spectral Standards," Journal of Research of the National Institute of Standards and Technology 109, 305-318 (2004). Downloaded from NIST at https://nvlpubs.nist.gov/nistpubs/jres/109/3/j93gar.pdf.
- J. H. Walker, R. D. Saunders, J. K. Jackson, and D. A. McSparron, "Spectral Irradiance Calibrations," NBS Special Publication 250-20. Downloaded from NIST legacy publications at https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nbsspecialpublication250-20.pdf.
- "Spectroradiometric Detector Measurements: Part I-Ultraviolet Detectors and Part II-Visible to Near-Infrared Detectors," NIST Special Publication 250-41. Downloaded from NIST legacy publications at https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication250-41e2008.pdf.
- The TOML loader context references the public cktan/tomlc99 C parser repository, which identifies the project as a TOML C library. The build uses a ConanCenter TOML package for dependency resolution and a small C-compatible loader in the starter code.

Normalization performed:

- The source PDFs were converted to text and placed into a markdown dossier with source boundaries and short editorial headings.
- Page headers, extraction artifacts, and line wrapping were left mostly intact when they preserve traceability to the public documents; binary images and equations that did not extract as text were not reconstructed.
- The .http fixture is a compact local API transcript derived from the operating model in the dossier and contract. The numeric spectra are normalized calibration observations for deterministic testing; they are not presented as official NIST calibration certificate values.
