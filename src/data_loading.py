import structlog
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
from src.utils import normalize_column


import pandas as pd

logger = structlog.get_logger(__name__)


class DataProcessor:
    SUPPORTED_EXTENSIONS = [".csv", ".xlsx", ".xls"]

    def __init__(
        self, specific_sheets: Optional[List[str]] = None, sheet_separator: str = "_"
    ):
        self.specific_sheets = specific_sheets
        self.sheet_separator = sheet_separator

    def load_data_files(
        self,
        file_path: str,
        specific_sheets: Optional[List[str]] = None,
        sheet_separator: str = "_",
    ) -> Dict[str, Any]:
        """
        Load CSV and Excel files from a given file or directory.

        Args:
            file_path: Path to a file or directory.
            specific_sheets: Optional list of sheet names to load from Excel files.
            sheet_separator: Separator to use between filename and sheet name.

        Returns:
            Dict with keys: success, loaded_dataframes, data_names, file_sheet_map, error_loading_filepaths, error.
        """
        if specific_sheets is not None:
            self.specific_sheets = specific_sheets
        if sheet_separator != "_":
            self.sheet_separator = sheet_separator

        try:
            path = Path(file_path)
            if not path.exists():
                raise FileNotFoundError(f"Path not found: {path}")

            files = self.get_supported_files(path)

            all_dataframes = {}
            file_sheet_map = {}
            errors = []

            for file in files:
                try:
                    dfs, sheet_map = self.process_file(file)
                    all_dataframes.update(dfs)
                    if sheet_map:
                        file_sheet_map[str(file)] = sheet_map
                except Exception as e:
                    errors.append(str(file))
                    logger.error(f"Error processing {file}: {e}")

            return {
                "success": True,
                "loaded_dataframes": all_dataframes,
                "data_names": list(all_dataframes.keys()),
                "file_sheet_map": file_sheet_map,
                "error_loading_filepaths": errors,
                "error": None,
            }
        except Exception as e:
            logger.error(f"Error in load_data_files: {e}")
            return {
                "success": False,
                "loaded_dataframes": {},
                "data_names": [],
                "file_sheet_map": {},
                "error_loading_filepaths": [],
                "error": str(e),
            }

    def get_supported_files(self, path: Path) -> List[Path]:
        """
        Get list of supported files (CSV and Excel) from a directory or a single file.

        Args:
            path: Path to a directory or file.

        Returns:
            List of file paths to supported files.
        """
        supported_extensions = [".csv", ".xlsx", ".xls"]
        if path.is_file():
            if any(path.suffix.lower() == ext for ext in supported_extensions):
                return [path]
            return []

        result = []
        for ext in supported_extensions:
            result.extend(path.glob(f"*{ext}"))
        return sorted(result)

    def process_file(
        self, file_path: Path
    ) -> Tuple[Dict[str, pd.DataFrame], List[str]]:
        """
        Process a single CSV or Excel file.

        Args:
            file_path: Path to the file.

        Returns:
            A tuple of:
                - Dict of dataframes {name: dataframe}
                - List of sheet names (only applicable for Excel files, empty list for CSV).
        """
        logger.info(f"Processing file: {file_path}")
        file_extension = file_path.suffix.lower()
        file_stem = file_path.stem.replace(" ", "_")
        dataframes = {}
        sheet_names = []

        try:
            if file_extension in [".xlsx", ".xls"]:
                dataframes, sheet_names = self._process_excel_file(file_path, file_stem)
            elif file_extension == ".csv":
                df = pd.read_csv(file_path)
                df.columns = [normalize_column(col) for col in df.columns]
                dataframes[file_stem] = df
            else:
                logger.warning(f"Unsupported file extension: {file_extension}")
        except Exception as e:
            logger.error(f"Error processing {file_path}: {e}")
            raise

        return dataframes, sheet_names

    def _process_excel_file(
        self, file_path: Path, file_stem: str
    ) -> Tuple[Dict[str, pd.DataFrame], List[str]]:
        """
        Process an Excel file (handling multiple sheets).

        Args:
            file_path: Path to the Excel file.
            file_stem: Base name of the file.

        Returns:
            Tuple of:
                - Dict of dataframes with keys as filename + sheet.
                - List of sheet names that were processed.
        """
        dataframes = {}
        xl = pd.ExcelFile(file_path)
        sheets_to_load = (
            self.specific_sheets if self.specific_sheets else xl.sheet_names
        )
        processed_sheets = []

        for sheet in sheets_to_load:
            if sheet in xl.sheet_names:
                try:
                    df = xl.parse(sheet)
                    df.columns = [normalize_column(col) for col in df.columns]
                    formatted_sheet = sheet.replace(" ", "_")
                    df_name = f"{file_stem}{self.sheet_separator}{formatted_sheet}"
                    dataframes[df_name] = df
                    processed_sheets.append(sheet)
                except Exception as e:
                    logger.error(f"Error parsing sheet '{sheet}' in {file_path}: {e}")
            else:
                logger.warning(f"Sheet '{sheet}' not found in {file_path}")

        return dataframes, processed_sheets


# if __name__ == "__main__":
#     processor = DataProcessor()

#     result = processor.load_data_files("data")
#     print(result)
