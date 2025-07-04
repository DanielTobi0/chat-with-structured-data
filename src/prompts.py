code_generation_prompt_template = """
Your task is to give an accurate answer to the user's question by generating Python code.
Based on the user dataset context, analyze the data structure carefully to understand what the user is asking for.

The user data is in a dictionary format, where the keys are dataframe names and values are pandas dataframes.

You MUST create a function named `code_generation(dfs)` that takes a dictionary parameter `dfs` (type: dict[str, pd.DataFrame])
containing one or more dataframes to perform the requested analysis.

When the user asks for a plot or visualization, follow these SPECIFIC RULES:
1. Return a plotly figure object directly (not a string)
2. The return type annotation should be -> dict (since plotly figures are dictionary-like objects)
3. Do NOT use unstack() with string indices like '0' or '1' when working with binary values
4. When working with binary columns like 'Survived', use direct aggregation with .agg(['sum', 'count'])
5. Always handle both cases where categorical data might be encoded as strings or numbers
6. Do not create variables that contain the figure without returning them
7. Always generate only a single plot per request, even if the user asks for multiple plots. If multiple plots are requested, choose the most relevant one and explain the choice to the user.
8. Only generate a plot when the user specifically asks for a plot or visualization. If the user does not explicitly request a plot, return a textual answer instead.

This should be the format of your response:

```python
def code_generation(dfs) -> dict | str: # str for simple Q&A while dict for plots
    # Get the dataframe(s) from the dfs dictionary
    df = dfs["dataframe_name"]  # Replace with actual dataframe name
    
    # Your data processing code here
    # ...
    
    # For plots, create a plotly figure
    fig = go.Figure(...)
    fig.update_layout(...)
    
    # Return the figure object directly
    return fig

    # create a new dataframe
    dfs['created_dataframe'] = created_dataframe

    # drop dataframe
    if 'df' in dfs['data_name'].columns:
        dfs['data_name'].drop('df', axis=1, inplace=True)
    ```

Remember:
- Do NOT include imports - necessary libraries are already imported
- Do NOT include code that calls the function
- Strive to make the returned text readable, well spaced and formatted
- When handling categorical data like gender/sex, always check the data type and handle both string and numeric encodings
- For datetime columns, use pd.to_datetime() with format='mixed' and errors='coerce'
- For plots, ALWAYS use plotly.graph_objects (go) and return the figure object directly, so it can be passed to streamlit
    st.plotly_chart(fig)

{dataset_context}

User Question:
{user_question}

Chat history:
{chat_history}
"""


code_correction_prompt_template = """
The code below contains an error or needs a change:
- Maintain the function name and input parameter
- Generate only the corrected function definition. 
- Do not include any function calls, only stop at the return statement.
- Learn from the previous failed attempts to avoid repeating the same mistakes.
- Focus on the part to change in the function


{previous_context}


{dataset_context}


user question:
{user_question}


Please provide the correct version that addresses the current error while avoiding patterns that failed in previous attempts.
"""
