# Requirements Document

## Introduction

This feature adds CSV file upload functionality to the Data Analysis / Data Visualization page (`/data-analysis`). The page already renders a complete UI — Data Overview stats, a paginated Data Preview table, a Create Visualization panel, a Graph View panel, and an AI-Powered Insights section. The upload mechanism needs to be wired up so that uploading a CSV file populates all of these panels with real data.

## Glossary

- **CSV_Uploader**: The frontend component responsible for accepting a CSV file from the user and triggering the upload flow.
- **CSV_Parser**: The module (frontend or backend) responsible for reading and parsing the raw CSV content into structured row/column data.
- **Data_Store**: The client-side state (context or store) that holds the parsed CSV data and makes it available to all panels on the page.
- **Data_Overview**: The panel displaying aggregate stats — Total Rows, Total Columns, and File Name.
- **Data_Preview**: The paginated table panel that renders a subset of the uploaded CSV rows.
- **Visualization_Panel**: The panel containing chart type selector, X/Y axis dropdowns, and the Update Graph button.
- **Graph_View**: The panel that renders the chart based on the current Visualization_Panel configuration.
- **Insights_Panel**: The AI-Powered Insights section with Summary, Key Insights, Recommendations, and Anomalies tabs.
- **Upload_Session**: The in-memory state representing a single uploaded CSV file and its derived data, lasting for the duration of the browser session.

---

## Requirements

### Requirement 1: CSV File Selection and Upload Trigger

**User Story:** As a data analyst, I want to select a CSV file from my local machine, so that I can load it into the Data Analysis page for exploration.

#### Acceptance Criteria

1. THE CSV_Uploader SHALL provide a file input that accepts only files with the `.csv` extension.
2. THE CSV_Uploader SHALL provide a drag-and-drop zone as an alternative to the file input button.
3. WHEN a user selects or drops a file, THE CSV_Uploader SHALL display the selected file name before upload is confirmed.
4. WHEN a user selects or drops a file, THE CSV_Uploader SHALL display a loading indicator while the file is being parsed.
5. THE CSV_Uploader SHALL provide a clear/reset button that removes the current Upload_Session and returns the page to its empty state.

---

### Requirement 2: File Validation

**User Story:** As a data analyst, I want invalid files to be rejected with a clear message, so that I don't waste time waiting for a broken upload to process.

#### Acceptance Criteria

1. WHEN a file with an extension other than `.csv` is provided, THE CSV_Uploader SHALL reject the file and display the error message "Only CSV files are supported."
2. WHEN a file exceeding 10 MB in size is provided, THE CSV_Uploader SHALL reject the file and display the error message "File size must not exceed 10 MB."
3. WHEN a file with zero data rows (empty file or header-only file) is provided, THE CSV_Uploader SHALL reject the file and display the error message "The CSV file contains no data rows."
4. WHEN a CSV file contains rows with inconsistent column counts, THE CSV_Parser SHALL skip malformed rows and display a warning indicating the number of rows skipped.
5. IF a validation error occurs, THEN THE CSV_Uploader SHALL display the error message inline near the upload zone without navigating away from the page.

---

### Requirement 3: CSV Parsing

**User Story:** As a data analyst, I want the CSV file to be parsed accurately, so that the data displayed in the page reflects the actual file contents.

#### Acceptance Criteria

1. WHEN a valid CSV file is uploaded, THE CSV_Parser SHALL treat the first row as the header row and extract column names from it.
2. THE CSV_Parser SHALL support comma-delimited and semicolon-delimited CSV files.
3. THE CSV_Parser SHALL handle quoted fields that contain commas or newlines without splitting them incorrectly.
4. WHEN parsing is complete, THE CSV_Parser SHALL store the parsed data in the Data_Store, making it available to all page panels.
5. FOR ALL valid CSV files, parsing the file and re-exporting the data SHALL produce a dataset with the same number of rows and columns as the original (round-trip property).

---

### Requirement 4: Data Overview Population

**User Story:** As a data analyst, I want the Data Overview panel to reflect the uploaded file's stats, so that I can quickly understand the shape of my dataset.

#### Acceptance Criteria

1. WHEN a CSV file is successfully parsed, THE Data_Overview SHALL display the total number of data rows (excluding the header).
2. WHEN a CSV file is successfully parsed, THE Data_Overview SHALL display the total number of columns derived from the header row.
3. WHEN a CSV file is successfully parsed, THE Data_Overview SHALL display the uploaded file's name.
4. WHILE no CSV file has been uploaded, THE Data_Overview SHALL display placeholder values (e.g., `--`) for all three stats.

---

### Requirement 5: Data Preview Table Population

**User Story:** As a data analyst, I want to see a preview of the uploaded CSV data in a table, so that I can verify the data was parsed correctly.

#### Acceptance Criteria

1. WHEN a CSV file is successfully parsed, THE Data_Preview SHALL render the column headers as table column headings.
2. WHEN a CSV file is successfully parsed, THE Data_Preview SHALL display the first page of data rows using the existing pagination controls.
3. THE Data_Preview SHALL display 10 rows per page by default.
4. WHEN the user navigates to a different page, THE Data_Preview SHALL display the corresponding rows from the Data_Store.
5. WHILE no CSV file has been uploaded, THE Data_Preview SHALL display an empty state message prompting the user to upload a file.

---

### Requirement 6: Visualization Panel Population

**User Story:** As a data analyst, I want the chart configuration dropdowns to be populated with the CSV column names, so that I can build visualizations from my data.

#### Acceptance Criteria

1. WHEN a CSV file is successfully parsed, THE Visualization_Panel SHALL populate the X-axis dropdown with all column names from the header row.
2. WHEN a CSV file is successfully parsed, THE Visualization_Panel SHALL populate the Y-axis dropdown with all column names from the header row.
3. WHEN the user selects a chart type and axis columns and clicks "Update Graph", THE Graph_View SHALL render the corresponding chart using the data from the Data_Store.
4. WHILE no CSV file has been uploaded, THE Visualization_Panel SHALL disable the X-axis dropdown, Y-axis dropdown, and Update Graph button.
5. IF the selected Y-axis column contains non-numeric values, THEN THE Graph_View SHALL display an error message "Selected Y-axis column must contain numeric data."

---

### Requirement 7: AI-Powered Insights

**User Story:** As a data analyst, I want AI-generated insights about my uploaded CSV data, so that I can quickly identify patterns and anomalies without manual analysis.

#### Acceptance Criteria

1. WHEN a CSV file is successfully parsed, THE Insights_Panel SHALL send the dataset summary (column names, row count, sample rows) to the backend AI endpoint.
2. WHEN the AI endpoint returns a response, THE Insights_Panel SHALL populate the Summary, Key Insights, Recommendations, and Anomalies tabs with the returned content.
3. WHILE the AI request is in progress, THE Insights_Panel SHALL display a loading indicator in place of the tab content.
4. IF the AI endpoint returns an error, THEN THE Insights_Panel SHALL display the message "Insights could not be generated. Please try again." without hiding the other page panels.
5. WHILE no CSV file has been uploaded, THE Insights_Panel SHALL display a placeholder message prompting the user to upload a file.

---

### Requirement 8: Session Persistence Within Page

**User Story:** As a data analyst, I want my uploaded data to remain available while I interact with the page, so that I don't lose my work when switching between panels.

#### Acceptance Criteria

1. WHILE an Upload_Session is active, THE Data_Store SHALL retain the parsed CSV data across all panel interactions on the page.
2. WHEN the user switches between tabs in the Insights_Panel, THE Data_Store SHALL not re-fetch or re-parse the CSV data.
3. WHEN the user updates the chart configuration and clicks "Update Graph", THE Data_Store SHALL not reset the Data_Preview pagination state.
4. WHEN the user navigates away from the `/data-analysis` page and returns, THE CSV_Uploader SHALL present the empty upload state (no session persistence across navigation).
