# Tasks

## Task List

- [-] 1. Set up CsvDataContext and install papaparse
  - [ ] 1.1 Install papaparse and @types/papaparse in the frontend
  - [ ] 1.2 Create `frontend/src/contexts/CsvDataContext.tsx` with `ParsedDataset` type and context provider
  - [ ] 1.3 Wrap the `/data-analysis` page (or its layout) with `CsvDataProvider`

- [~] 2. Implement useCsvParser hook
  - [ ] 2.1 Create `frontend/src/hooks/useCsvParser.ts` wrapping papaparse with validation logic
  - [ ] 2.2 Implement extension validation (reject non-.csv files)
  - [ ] 2.3 Implement size validation (reject files > 10 MB)
  - [ ] 2.4 Implement empty-data validation (reject zero data rows)
  - [ ] 2.5 Collect skipped row count from papaparse errors for malformed-row warning
  - [ ] 2.6 Support comma and semicolon delimiter auto-detection

- [~] 3. Build CsvUploader component
  - [ ] 3.1 Create `frontend/src/components/CsvUploader.tsx` with file input and drag-and-drop zone
  - [ ] 3.2 Display selected file name before parse confirmation
  - [ ] 3.3 Show loading indicator while parsing is in progress
  - [ ] 3.4 Show inline validation error messages near the upload zone
  - [ ] 3.5 Show warning banner for skipped malformed rows
  - [ ] 3.6 Implement clear/reset button that sets dataset to null

- [~] 4. Wire up existing page panels to CsvDataContext
  - [ ] 4.1 Update DataOverview to read fileName, row count, and column count from context; show `--` placeholders when null
  - [ ] 4.2 Update DataPreview to render columns as headers and paginate rows (10/page); show empty-state when null
  - [ ] 4.3 Update VisualizationPanel to populate X/Y dropdowns from columns; disable controls when null
  - [ ] 4.4 Update GraphView to render recharts chart from selected columns; show error for non-numeric Y-axis
  - [ ] 4.5 Update InsightsPanel to show placeholder when null and trigger AI fetch on dataset change

- [~] 5. Build backend CSV Insights endpoint
  - [ ] 5.1 Create `backend/app/apis/csv_insights/` module with `__init__.py`, `schemas.py`, `service.py`, `routes.py`
  - [ ] 5.2 Define `CsvInsightsRequest` and `CsvInsightsResponse` Pydantic schemas
  - [ ] 5.3 Implement `CsvInsightsService` that builds a prompt and calls the configured `BaseNLPService` subclass
  - [ ] 5.4 Add a `csv_insights` prompt template to `prompt_templates.yaml`
  - [ ] 5.5 Register the csv_insights router in `backend/main.py` at `/api/v1/csv-insights`

- [~] 6. Connect InsightsPanel to the backend endpoint
  - [ ] 6.1 On dataset change, POST `{ columns, row_count, sample_rows, file_name }` to `/api/v1/csv-insights/analyze`
  - [ ] 6.2 Show loading indicator in InsightsPanel while request is in progress
  - [ ] 6.3 Populate Summary, Key Insights, Recommendations, and Anomalies tabs from response
  - [ ] 6.4 Show "Insights could not be generated. Please try again." on error without hiding other panels

- [~] 7. Write tests
  - [ ] 7.1 Unit tests for `useCsvParser`: each validation branch with concrete file fixtures
  - [ ] 7.2 Unit tests for `DataOverview`, `DataPreview`, `VisualizationPanel` with known datasets and null state
  - [ ] 7.3 Unit tests for `CsvInsightsService`: prompt construction and JSON parsing with mocked LLM
  - [ ] 7.4 Property-based tests (fast-check) for P1–P10 as defined in design.md
