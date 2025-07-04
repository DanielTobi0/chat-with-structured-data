import os
import tempfile
from pathlib import Path
import structlog
import pandas as pd
import streamlit as st
import plotly.graph_objs as go

from src.chat import DataChatSystem
from src.config import APP_NAME, LOG_LEVEL

structlog.configure(
    wrapper_class=structlog.make_filtering_bound_logger(min_level=LOG_LEVEL)
)

st.set_page_config(
    page_title=APP_NAME,
    page_icon="💬",
    layout="wide",
)

st.markdown(
    """
    <script>
        const doc = window.parent.document;
        if (doc.body.classList.contains('dark')) {
            doc.body.classList.add('dark-theme');
        }
        
        // Check for theme changes
        const observer = new MutationObserver(mutations => {
            mutations.forEach(mutation => {
                if (mutation.attributeName === 'class') {
                    const isDark = doc.body.classList.contains('dark');
                    if (isDark) {
                        doc.body.classList.add('dark-theme');
                    } else {
                        doc.body.classList.remove('dark-theme');
                    }
                }
            });
        });
        
        observer.observe(doc.body, { attributes: true });
    </script>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
<style>
/* CSS Variables for Light/Dark Mode */
:root {
    --user-bg-light: #e6f7ff;
    --user-bg-dark: #1e3a5f;
    --user-border-light: #2b7bf0;
    --user-border-dark: #4d94ff;
    --user-text-light: #1f1f1f;
    --user-text-dark: #ffffff;
    
    --assistant-bg-light: #f0f2f6;
    --assistant-bg-dark: #2d2d44;
    --assistant-border-light: #9c27b0;
    --assistant-border-dark: #bb86fc;
    --assistant-text-light: #1f1f1f;
    --assistant-text-dark: #ffffff;
    
    /* Added contrast for better visibility in both modes */
    --code-bg-light: #f6f8fa;
    --code-bg-dark: #1e1e1e;
    --code-text-light: #24292e;
    --code-text-dark: #e1e4e8;
}

/* Light mode is default */
.user-message {
    background-color: var(--user-bg-light);
    color: var(--user-text-light);
    padding: 1.5rem;
    border-radius: 0.5rem;
    margin-bottom: 1rem;
    border-left: 4px solid var(--user-border-light);
}

.assistant-message {
    background-color: var(--assistant-bg-light);
    color: var(--assistant-text-light);
    padding: 1.5rem;
    border-radius: 0.5rem;
    margin-bottom: 1rem;
    border-left: 4px solid var(--assistant-border-light);
}

/* Dark mode overrides using Streamlit's dark class */
.dark .user-message {
    background-color: var(--user-bg-dark);
    color: var(--user-text-dark);
    border-left: 4px solid var(--user-border-dark);
}

.dark .assistant-message {
    background-color: var(--assistant-bg-dark);
    color: var(--assistant-text-dark);
    border-left: 4px solid var(--assistant-border-dark);
}

.chat-header {
    display: flex;
    align-items: center;
    margin-bottom: 0.5rem;
    font-weight: bold;
}

.user-icon {
    color: var(--user-border-light);
    margin-right: 0.5rem;
}

.dark .user-icon {
    color: var(--user-border-dark);
}

.assistant-icon {
    color: var(--assistant-border-light);
    margin-right: 0.5rem;
}

.dark .assistant-icon {
    color: var(--assistant-border-dark);
}

.assistant-content {
    word-wrap: break-word;
    overflow-wrap: break-word;
}

.st-expander {
    border: none !important;
    box-shadow: none !important;
}

/* Error message styling */
.error-message {
    border-left: 4px solid #f44336 !important;
}

.dark .error-message {
    border-left: 4px solid #ff6b6b !important;
}
</style>
""",
    unsafe_allow_html=True,
)

if "chat_system" not in st.session_state:
    st.session_state.chat_system = None
if "api_key_verified" not in st.session_state:
    st.session_state.api_key_verified = False
if "data_loaded" not in st.session_state:
    st.session_state.data_loaded = False
if "temp_data_dir" not in st.session_state:
    st.session_state.temp_data_dir = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "show_data_summary" not in st.session_state:
    st.session_state.show_data_summary = False
if "hide_data_summary" not in st.session_state:
    st.session_state.hide_data_summary = False
if st.session_state.hide_data_summary:
    st.session_state.show_data_summary = False
    st.session_state.hide_data_summary = False

st.title(f"{APP_NAME} 💬")
st.markdown(
    "Chat naturally with your data - ask questions and get insightful answers and interactive plots."
)

with st.sidebar:
    st.header("Configuration")

    with st.expander("API Settings", expanded=True):
        api_key = st.text_input(
            "OpenAI API Key", type="password", help="Enter your OpenAI API key"
        )

        model = st.selectbox("Select Model", ["gpt-4.1-mini", "gpt-4.1"], index=0)

        max_correction_attempts = st.slider(
            "Max Correction Attempts",
            min_value=1,
            max_value=5,
            value=3,
            help="Maximum number of attempts to correct code errors",
        )

    with st.expander("Data Settings", expanded=True):
        st.subheader("Upload Data")
        uploaded_files = st.file_uploader(
            "Upload your CSV or Excel files",
            type=["csv", "xlsx", "xls"],
            accept_multiple_files=True,
            help="Upload one or more data files to analyze",
        )

        col1, col2 = st.columns([1, 1])
        init_btn = col1.button("Confirm", use_container_width=True, type="primary")

        if (
            "chat_history" in st.session_state
            and len(st.session_state.chat_history) > 0
        ):
            clear_btn = col2.button("Clear Chat History", use_container_width=True)
            if clear_btn:
                st.session_state.chat_history = []
                st.rerun()

    if init_btn:
        if api_key:
            with st.status(
                "Setting up your data chat system...", expanded=True
            ) as status:
                st.write("Processing data files...")
                if st.session_state.temp_data_dir:
                    try:
                        for file in Path(st.session_state.temp_data_dir).glob("*"):
                            file.unlink()
                    except Exception:
                        pass

                temp_dir = tempfile.mkdtemp()
                st.session_state.temp_data_dir = temp_dir

                if uploaded_files:
                    for file in uploaded_files:
                        clean_filename = file.name.replace(" ", "_")
                        file_path = os.path.join(temp_dir, clean_filename)
                        with open(file_path, "wb") as f:
                            f.write(file.getbuffer())
                    st.session_state.data_loaded = True
                    st.write(f"✅ {len(uploaded_files)} files loaded successfully")
                else:
                    st.warning("No data files uploaded")
                    st.session_state.data_loaded = False

            try:
                # st.write("Initializing chat system...")
                st.session_state.chat_system = DataChatSystem(
                    api_key=api_key,
                    model=model,
                    max_correction_attempts=max_correction_attempts,
                    data_dir=temp_dir,
                )

                if st.session_state.data_loaded:
                    # st.write("Loading and processing data...")
                    result = st.session_state.chat_system.load_data()
                    if result["success"]:
                        # st.write(
                        #     f"✅ System initialized with {len(result['data_names'])} datasets"
                        # )
                        status.update(
                            label=f"Ready to chat with {len(result['data_names'])} datasets!",
                            state="complete",
                        )
                    else:
                        st.error(f"Failed to load data: {result.get('error')}")
                        st.session_state.data_loaded = False
                        status.update(label="Error loading data", state="error")

                st.session_state.api_key_verified = True
                st.session_state.chat_history = []

                st.session_state.show_data_summary = False
            except Exception as e:
                st.error(f"Failed to initialize system: {str(e)}")
                st.session_state.api_key_verified = False
                status.update(label="System initialization failed", state="error")
        else:
            st.warning("Please enter your OpenAI API key")

main_container = st.container()

with main_container:
    col1, col2 = st.columns([5, 1])

    if not st.session_state.api_key_verified:
        st.info(
            "Please enter your OpenAI API key in the sidebar and upload your data files."
        )
    elif not st.session_state.data_loaded:
        st.info("Please upload your data files in the sidebar.")
    else:
        chat_container = st.container()

        with col2:
            if st.session_state.chat_system and st.session_state.chat_system.data_names:
                st.toggle("Show Data", key="show_data_summary")

        if (
            st.session_state.show_data_summary
            and st.session_state.chat_system
            and st.session_state.chat_system.data_names
        ):
            st.subheader("Data Overview", anchor=False)
            with st.expander("Available Datasets", expanded=True):
                if not st.session_state.chat_system.data_names:
                    st.info(
                        "No datasets currently available. All datasets have been removed."
                    )
                else:
                    tabs = st.tabs(st.session_state.chat_system.data_names)
                    for i, name in enumerate(st.session_state.chat_system.data_names):
                        with tabs[i]:
                            df = st.session_state.chat_system.dataframes[name]

                            # sterilization issues: best to convert to string representations
                            display_df = df.head().copy()
                            for col in display_df.columns:
                                if pd.api.types.is_integer_dtype(
                                    display_df[col]
                                ) or pd.api.types.is_float_dtype(display_df[col]):
                                    display_df[col] = display_df[col].astype(str)
                                elif pd.api.types.is_bool_dtype(display_df[col]):
                                    display_df[col] = display_df[col].astype(str)
                                elif pd.api.types.is_datetime64_any_dtype(
                                    display_df[col]
                                ):
                                    display_df[col] = display_df[col].astype(str)
                                elif isinstance(
                                    display_df[col].dtype, pd.CategoricalDtype
                                ):
                                    display_df[col] = display_df[col].astype(str)
                                else:
                                    display_df[col] = display_df[col].astype(str)

                            st.dataframe(display_df, use_container_width=True)
                            # st.write(
                            #     f"Shape: {df.shape[0]} rows, {df.shape[1]} columns"
                            # )
                            # st.write("Data Types:")
                            # st.write(
                            #     pd.DataFrame(
                            #         {
                            #             "Column": df.dtypes.index,
                            #             "Type": df.dtypes.values.astype(str),
                            #         }
                            #     )
                            # )
            st.markdown("---")

        chat_display = st.container()
        with chat_display:
            st.write("### Chat")
            chat_window = st.container()

            if st.session_state.chat_history:
                with chat_window:
                    for i, chat in enumerate(st.session_state.chat_history):
                        st.markdown(
                            f"""
                        <div class="user-message">
                            <div class="chat-header">
                                <span class="user-icon">👤</span> You
                            </div>
                            {chat["question"]}
                        </div>
                        """,
                            unsafe_allow_html=True,
                        )

                        result = chat["result"]
                        if result["success"]:
                            if isinstance(result["result"], go.Figure):
                                st.plotly_chart(
                                    result["result"], use_container_width=True
                                )
                                answer_content = """
                                <div class="assistant-message">
                                    <div class="chat-header">
                                        <span class="assistant-icon">🤖</span> Assistant
                                    </div>
                                    <div class="assistant-content">Here's the visualization you requested.</div>
                                </div>
                                """
                                st.markdown(answer_content, unsafe_allow_html=True)
                            else:
                                if isinstance(
                                    result["result"], (dict, list, tuple, set)
                                ):
                                    # Handle structured data types
                                    result_content = str(result["result"])
                                elif hasattr(result["result"], "strip"):
                                    # Handle string-like objects
                                    result_content = result["result"].strip()
                                else:
                                    # Handle any other type
                                    result_content = str(result["result"])

                                answer_content = f"""
                                <div class="assistant-message">
                                    <div class="chat-header">
                                        <span class="assistant-icon">🤖</span> Assistant
                                    </div>
                                    <div class="assistant-content">{result_content}</div>
                                </div>
                                """
                                st.markdown(answer_content, unsafe_allow_html=True)

                            with st.expander("View Code", expanded=False):
                                st.code(result["code"], language="python")
                        else:
                            error_content = f"""
                            <div class="assistant-message error-message">
                                <div class="chat-header">
                                    <span class="assistant-icon">⚠️</span> Error
                                </div>
                                <div class="assistant-content">
                                    <p>Failed to answer question after {result.get('correction_attempts', 0)} correction attempts.</p>
                                    <p>Error: {result['error']}</p>
                                </div>
                            </div>
                            """
                            st.markdown(error_content, unsafe_allow_html=True)

                            with st.expander("View Failing Code", expanded=False):
                                st.code(result["code"], language="python")

                    # st.write(st.session_state.chat_history)

        st.write("---")

        with st.form(key="chat_form", clear_on_submit=True):
            st.markdown(
                """
            <style>
            .chat-input-container {
                display: flex;
                align-items: flex-end;
                gap: 10px;
            }
            .chat-input-box {
                flex-grow: 1;
            }
            .chat-submit-button {
                margin-bottom: 0 !important;
                height: 38px;
            }
            div.row-widget.stButton {
                margin-bottom: 0 !important;
            }
            /* Make sure the text input is visible in both light and dark mode */
            .stTextInput > div > div > input {
                color: inherit !important;
                background-color: rgba(250, 250, 250, 0.05) !important;
            }
            </style>
            """,
                unsafe_allow_html=True,
            )

            col1, col2 = st.columns([6, 1])

            with col1:
                question = st.text_input(
                    "Ask a question about your data:",
                    key="current_question",
                    placeholder="e.g., What's the average price? or Plot a histogram of ages",
                    label_visibility="collapsed",
                )

            with col2:
                submit_button = st.form_submit_button(
                    "Send", type="primary", use_container_width=True
                )

        if submit_button and question:
            with st.spinner("Thinking..."):
                try:
                    result = st.session_state.chat_system.process_question(question)

                    st.session_state.chat_history.append(
                        {"question": question, "result": result}
                    )

                    if "hide_data_summary" not in st.session_state:
                        st.session_state.hide_data_summary = False
                    st.session_state.hide_data_summary = True

                    st.rerun()
                except Exception as e:
                    st.error(f"Error processing question: {str(e)}")
