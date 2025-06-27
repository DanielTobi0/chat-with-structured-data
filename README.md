# ChatWithData

ChatWithData is a tool that allows you to ask natural language questions about your data and receive answers through LLM-powered code generation.

## Features

- Chat with your data using natural language questions
- Supports CSV and Excel files
- Automatic code generation and execution
- Code error correction
- Interactive Streamlit web interface
- Command line interface

## Installation

### Prerequisites

- Python 3.12 or higher
- OpenAI API key

### Setup

1. Clone the repository:
```bash
git clone https://github.com/DanielTobi0/chat-with-structured-data.git
cd ChatWithData
```

## Usage

### Streamlit Web Interface

Launch the Streamlit web app:

```bash
streamlit run app.py
```

This will open a web interface where you can:
1. Enter your OpenAI API key
2. Upload your data files (CSV or Excel)
3. Ask questions about your data

### Command Line Interface

You can also use the command line interface:

```bash
python main.py "What is the average price of houses with more than 3 bedrooms?"
```

Optional arguments:
- `--data-path` / `-p`: Path to the directory containing your data files (default: "data")

## Examples

Here are some example questions you can ask:

- "What is the average price of houses with 3+ bedrooms?"
- "What's the correlation between sepal length and petal width in the Iris dataset?"
- "How many passengers survived the Titanic disaster, grouped by class?"

## Project Structure

- `app.py`: Streamlit web application
- `main.py`: Command-line interface
- `src/`: Source code
  - `chat.py`: Data chat system implementation
  - `data_loading.py`: Data loading and processing
  - `prompts.py`: LLM prompt templates
  - `config.py`: Configuration settings
- `utils.py`: Utility functions
- `data/`: Default directory for data files
