# Changelog

All notable changes to the Image-Item Name Validation Tool will be documented in this file.

## [2.0.0] - 2026-04-09

### Added
- **Live progress tracking**: Real-time "Processed X / Y SKUs" counter during validation
- **Prominent results section**: Clear headers and status banners showing where to find results
- **Enhanced error reporting**: Detailed error messages for each failed file with expandable details
- **Success/failure summary**: Immediate feedback showing how many files succeeded vs failed
- **Better visibility**: Download button and diagnostics now have clear section headers
- **Helpful hints**: Automatic detection of common errors (API auth, column mapping) with suggestions
- **File processing tracker**: Shows which file is currently being processed (file X / Y)
- **Status persistence**: Results stay visible even after uploader clears (until new run or tab close)
- **Example input CSV**: Reference file for proper CSV format
- **Comprehensive documentation**: README, Quick Start guide, and GitHub setup instructions

### Changed
- Results section moved to bottom with clear navigation indicators
- Error messages now include helpful context and troubleshooting hints
- Improved validation completion messages with scroll instructions
- Enhanced diagnostics view with better metric organization

### Fixed
- Issue where download button was hard to find (added prominent section headers)
- Issue where failed files had minimal error feedback
- Issue where users couldn't tell if results were available
- Issue where only 1 of many files would process (now shows detailed errors for each failure)

## [1.0.0] - 2026-02-XX

### Added
- Initial Streamlit-based validation tool
- GPT-4o vision integration via GenAI Gateway
- Basic CSV upload and processing
- Auto-detection of item name and image URL columns
- Match decision output (YES/NO/UNCERTAIN/ERROR)
- Confidence levels (High/Medium/Low)
- Automatic CSV export to disk
- Human feedback loop for continuous improvement
- Multi-file batch processing
- Downloadable results via browser
- Filterable results preview
- Basic audit diagnostics

---

## Release Naming Convention

- **Major version (X.0.0)**: Breaking changes, major new features
- **Minor version (2.X.0)**: New features, enhancements (backwards compatible)
- **Patch version (2.0.X)**: Bug fixes, minor improvements

## Future Roadmap

### Planned Features (v2.1+)

- [ ] Parallel file processing (configurable worker threads)
- [ ] Resume capability for interrupted runs
- [ ] Batch size limits with automatic chunking
- [ ] Image caching to avoid re-validating same URLs
- [ ] Export to multiple formats (JSON, Excel, Parquet)
- [ ] Integration with data warehouse (automatic upload)
- [ ] Advanced filtering (regex patterns, date ranges)
- [ ] Scheduled/automated runs
- [ ] Email notifications on completion
- [ ] API endpoint for programmatic access

### Under Consideration

- [ ] Support for private/authenticated image URLs
- [ ] Custom AI model selection (GPT-4o vs GPT-4 vs Claude)
- [ ] Batch re-validation of UNCERTAIN cases
- [ ] Visual diff tool for mismatched images
- [ ] Integration with product catalog systems
- [ ] Audit trail and change tracking
- [ ] Multi-user collaboration features
- [ ] Dashboard for historical trends

---

**Contributing**: See team documentation for how to propose new features or report bugs.
