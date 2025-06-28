# ChatWithData

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)

ChatWithData is an AI-powered tool that enables conversational querying of structured data using natural language. Ask questions about your CSV and Excel files and get instant insights without writing code.

<p align="center">
  <img src="https://via.placeholder.com/720x400?text=ChatWithData+Screenshot" alt="ChatWithData Screenshot" width="720">
</p>

## 📋 Table of Contents

- [Features](#-features)
- [Installation](#-installation)
- [Usage](#-usage)
- [Examples](#-examples)
- [Project Structure](#-project-structure)
- [Requirements](#-requirements)
- [License](#-license)
- [Contributing](#-contributing)

## ✨ Features

- **Natural Language Interface**: Chat with your data using plain English
- **Multi-Format Support**: Works with CSV and Excel files
- **Automatic Code Generation**: Converts questions to Python code
- **Error Correction**: Automatically fixes code errors
- **Dual Interface**:
  - Interactive Streamlit web application
  - Command line interface for scripting

## 🔧 Installation

### Prerequisites

- Python 3.12 or higher
- OpenAI API key

### Setup

1. Clone the repository:
```bash
git clone https://github.com/DanielTobi0/ChatWithData.git
cd ChatWithData
```

2. Install dependencies:
```bash
pip install -e .
# Or alternatively
pip install -r requirements.txt
```

3. Set your OpenAI API key (optional - can also be provided in the app):
```bash
export OPENAI_API_KEY=your_api_key_here
```

## 💻 Usage

### Web Interface

Launch the Streamlit web application:

```bash
streamlit run app.py
```

The web interface allows you to:
1. Enter your OpenAI API key
2. Upload your data files (CSV/Excel)
3. Ask questions in natural language
4. View data summaries and generated code

### Command Line

For quick queries from the terminal:

```bash
python main.py "What is the average price of houses with more than 3 bedrooms?"
```

Optional arguments:
- `--data-path`, `-p`: Directory containing data files (default: "data")

## 📊 Examples

Here are some questions you can ask:

```
"What's the average price of houses with more than 3 bedrooms?"
"Which features have the strongest correlation with house prices?"
"How many passengers survived the Titanic disaster, grouped by passenger class?"
"What's the distribution of sepal lengths in the Iris dataset?"
"Calculate the median income grouped by education level."
```

## 📁 Project Structure

```
ChatWithData/
├── app.py              # Streamlit web application
├── main.py             # Command-line interface
├── requirements.txt    # Project dependencies
├── pyproject.toml      # Project configuration
├── README.md           # Project documentation
├── data/               # Sample data files
│   ├── house_prices.csv
│   ├── Iris.csv
│   └── titanic.csv
└── src/                # Source code
    ├── chat.py         # Data chat system implementation
    ├── config.py       # Configuration settings
    ├── data_loading.py # Data loading and processing
    ├── prompts.py      # LLM prompt templates
    └── utils.py        # Utility functions
```

## 📌 Requirements

- numpy >= 2.3.1
- pandas >= 2.3.0
- structlog >= 25.4.0
- typer >= 0.12.3
- rich >= 13.7.1
- openai >= 1.92.2
- tabulate >= 0.9.0
- streamlit >= 1.31.0

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request
