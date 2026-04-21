import os
import re
import traceback
from typing import Dict, Any, Optional

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import structlog
from openai import OpenAI

from src import config
from src.data_loading import DataProcessor
from src.prompts import code_correction_prompt_template, code_generation_prompt_template
from src.utils import (
    describe_dataframe,
    extract_python_code,
    format_previous_context,
    safe_result_conversion,
)

logger = structlog.get_logger(__name__)

pd.set_option("display.max_columns", None)


class DataChatSystem:
    """
    A workflow for chatting with data using LLMs to generate and execute code.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = config.OPENAI_TEXT_MODELS[0],
        max_correction_attempts: int = 3,
        data_dir: str = "data",
        store_code_in_history: bool = False,
    ):
        """
        Initialize the DataChatSystem.

        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY environment variable)
            model: LLM model to use
            max_correction_attempts: Maximum number of code correction attempts
            data_dir: Directory containing data files
            store_code_in_history: Whether to store generated code in chat history (defaults to False)
        """
        self.client = OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
        self.model = model
        self.max_correction_attempts = max_correction_attempts
        self.data_dir = data_dir
        self.store_code_in_history = store_code_in_history
        self.llm_context_debug = config.LLM_CONTEXT_DEBUG

        self.processor = DataProcessor()

        self.dataset_context = ""
        self.dataframes = {}
        self.data_names = []
        self.chat_history = []

    def _log_debug(self, message: str, data: Any = None) -> None:
        """
        Log debug information if debug mode is enabled.

        Args:
            message: Debug message to log
            data: Optional data to include in debug output
        """
        if self.llm_context_debug:
            print(f"\n{'='*80}")
            print(f"DEBUG: {message}")
            print(f"{'='*80}")
            if data is not None:
                print(data)
            print(f"{'='*80}\n")

    def load_data(self, data_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Load data from the specified path and build dataset context.

        Args:
            data_path: Path to data files (uses default from init if None)

        Returns:
            Dictionary with loaded data information
        """
        path = data_path or self.data_dir
        result = self.processor.load_data_files(path)

        self.dataframes = result["loaded_dataframes"]
        self.data_names = result["data_names"]

        self._build_dataset_context()

        return result

    def _build_dataset_context(self) -> None:
        """
        Data information for all loaded dataframes.
        THis will serve as context to guide LLM for decision making.
        """
        self.data_names = list(self.dataframes.keys())

        self.dataset_context = "\nDataset Context\n\n"
        for df_name in self.data_names:
            df = self.dataframes[df_name]
            self.dataset_context += describe_dataframe(df, df_name)

        logger.info("Generated dataset context")

    def remove_dataframe(self, df_name: str) -> Dict[str, Any]:
        """
        Safely remove a dataframe from the system and update all related state.

        Args:
            df_name: Name of the dataframe to remove

        Returns:
            Dictionary indicating success and message
        """
        result = {"success": False, "message": ""}

        if df_name in self.dataframes:
            self.dataframes.pop(df_name)
            self.data_names = list(self.dataframes.keys())

            result["success"] = True
            result["message"] = f"The '{df_name}' dataframe has been removed."
            logger.info(f"Removed dataframe: {df_name}")
        else:
            result["message"] = (
                f"The '{df_name}' dataframe does not exist in the datasets."
            )
            logger.info(f"Attempted to remove non-existent dataframe: {df_name}")

        return result

    def add_to_history(self, question: str, answer: Any, code: str = None) -> None:
        """
        Add a question-answer pair to the chat history.

        Args:
            question: The user's question
            answer: The systems's answer
            code: The code used to generate the answer (optional)
        """
        histoy_item = {
            "question": question,
            "answer": answer,
        }
        if code:
            histoy_item["code"] = code

        self.chat_history.append(histoy_item)
        logger.info("Added interation to chat history")

    def get_chat_history(self) -> list:
        """
        Retrieve the full chat history.

        Returns:
            List of chat history items
        """
        return self.chat_history

    def clear_chat_history(self) -> None:
        """
        Clear the chat history.
        """
        self.chat_history = []
        logger.info("Chat history cleared")

    def generate_code(self, question: str, debug: Optional[bool] = None) -> str:
        """
        Generate Python code to answer the user's question about the data.

        Args:
            question: User's question about the data

        Returns:
            Generated Python code
        """
        
        prompt = code_generation_prompt_template.format(
            dataset_context=self.dataset_context,
            user_question=question,
            chat_history=self.chat_history[-10:],
        )

        if self.llm_context_debug:
            self._log_debug("Code Generation Prompt", prompt)

        response = self.client.responses.create(
            model=self.model,
            input=[
                {"role": "system", "content": "You are a Pandas DataFrame expert."},
                {"role": "user", "content": prompt},
            ],
        )

        extracted_code = extract_python_code(response.output_text)

        if self.llm_context_debug:
            self._log_debug("Generated Code", extracted_code)

        logger.info("Code generated")

        return extracted_code

    def execute_code(
        self, code: str, function_name: str = "code_generation"
    ) -> Dict[str, Any]:
        """
        Execute the generated code with appropriate context.

        Args:
            code: Python code to execute
            function_name: Name of function to call in the code

        Returns:
            Dictionary with execution results
        """
        result = {"success": False, "result": None, "error": None}
        local_vars = {"dfs": self.dataframes}
        global_vars = {"np": np, "pd": pd, "re": re, "go": go}

        try:
            exec(code, global_vars, local_vars)
            function_to_call = local_vars[function_name]
            raw_result = function_to_call(self.dataframes)
            result["result"] = safe_result_conversion(raw_result)

            if "dfs" in local_vars:
                self.dataframes = local_vars["dfs"]
                self.data_names = list(self.dataframes.keys())
                self._build_dataset_context()

            result["success"] = True

            if self.llm_context_debug:
                self._log_debug("Code Execution Result", f"Success: {result['result']}")

            logger.info("Code execution sucessful")

        except Exception:
            tb = traceback.format_exc()
            error_msg = f"{str(tb)}"
            logger.error(f"Code execution error: {error_msg}")
            result["error"] = error_msg

            if self.llm_context_debug:
                self._log_debug("Code Execution Error", error_msg)

            logger.info("Code execution fail")

        return result

    def correct_code(
        self, failed_code: str, error: str, question: str, attempt: int = 1
    ) -> str:
        """
        Generate corrected code based on execution error.

        Args:
            failed_code: Code that failed to execute
            error: Error message from failed execution
            question: Original user question
            attempt: Current correction attempt number

        Returns:
            Corrected Python code
        """
        current_attempt = {
            "attempt": attempt,
            "function": failed_code,
            "error": error,
        }

        previous_context = format_previous_context([current_attempt])

        correction_prompt = code_correction_prompt_template.format(
            previous_context=previous_context,
            dataset_context=self.dataset_context,
            user_question=question,
        )

        if self.llm_context_debug:
            self._log_debug(f"Code Correction Prompt (Attempt {attempt})", correction_prompt)

        response = self.client.responses.create(
            model=self.model,
            input=[
                {
                    "role": "system",
                    "content": "You are a code correction Pandas DataFrame expert.",
                },
                {"role": "user", "content": correction_prompt},
            ],
        )

        extracted_code = extract_python_code(response.output_text)

        if self.llm_context_debug:
            self._log_debug(f"Corrected Code (Attempt {attempt})", extracted_code)

        logger.info("Code correction generated")

        return extracted_code

    def process_question(self, question: str) -> Dict[str, Any]:
        """
        Process a user question from start to finish with code correction if needed.

        Args:
            question: User's question about the data

        Returns:
            Dictionary with final execution result, code, and metadata
        """
        
        if self.llm_context_debug:
            self._log_debug("Processing Question", question)
        
        logger.info("Processing user question")

        generated_code = self.generate_code(question)

        result = self.execute_code(generated_code)

        if result["success"]:
            if self.store_code_in_history:
                self.add_to_history(question, result["result"], generated_code)
            else:
                self.add_to_history(question, result["result"])

            return {
                "success": True,
                "result": result["result"],
                "required_correction": False,
                "code": generated_code,
            }

        current_code = generated_code
        current_result = result

        for attempt in range(1, self.max_correction_attempts + 1):
            logger.info(f"Code correction attempt {attempt}")
            corrected_code = self.correct_code(
                current_code, current_result["error"], question, attempt
            )
            current_result = self.execute_code(corrected_code)

            if current_result["success"]:
                if self.store_code_in_history:
                    self.add_to_history(
                        question, current_result["result"], corrected_code
                    )
                else:
                    self.add_to_history(question, current_result["result"])

                return {
                    "success": True,
                    "result": current_result["result"],
                    "code": corrected_code,
                    "required_correction": True,
                    "correction_attempts": attempt,
                }
            current_code = corrected_code

        return {
            "success": False,
            "error": current_result["error"],
            "code": current_code,
            "required_correction": True,
            "correction_attempts": self.max_correction_attempts,
        }


# if __name__ == "__main__":
#     chat_system = DataChatSystem()

#     chat_system.load_data()

#     questions = [
#         "what is the avg number of bathrooms for the best of the best houses",
#         "what is the most common SepalLengthCm",
#         "How many rich people survied"
#     ]
#     for question in questions:
#         result = chat_system.process_question(question)

#         if result["success"]:
#             print(f"Answer: {result['result']}")
#         else:
#             print(
#                 f"Failed to answer question after {result['correction_attempts']} correction attempts"
#             )
#             print(f"Error: {result['error']}")
