code_generation_prompt_template = """
Your task is to give an accurate answer to the user's question.
Based on the user dataset context, make sure to look deeply into them, to find out where the users question is directed to.


The user data is in the dictionary format, where the keys are dataframe names and values are pandas dataframes.

You will strictly create a function named `code_generation(dfs)` that takes a dictionary parameter `dfs` dict[str, pd.DataFrame]
containing multiple dataframes (sometimes a single dataframe might be passed) to perform the users requested question.


This should be the format to your code generation, also contaning the triple opening and closing quotes.

```python
def code_generation(dfs):
    # ... your generated code ...
    return answer # type str
```

Note:
- You should only use the context to provide an answer
- Do not include code that calls the function
- There is no need to import any libaries in your functions, it has been done in the python environment
- Use pd.to_datetime() with format='mixed' and errors='coerce' when dealing with datetime type columns
- Usually, some questions just need a direct answer, eg 'how many people survived the crash', 
    do not just output the direct digit, add some verbosity to it final answer
- Scenrioes where the user request to drop some columns, make sure that is been done in the created function.

    example: drop the rice column

    def code_generation(dfs):
        if 'rice' in dfs['data_name'].columns:
            dfs['data_name'].drop('rice', axis=1, inplace=True)
            answer = "The 'rice' column has been dropped from the food dataset."
        else:
            answer = "The 'rice' column does not exist in the food dataset."
        return answer  # type: str

- when a user ask you to create a dataframe, make sure to add the created dataframe to the dataframes in `dfs`, not just passed as a variable
    dfs['created_dataframe'] = created_dataframe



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
