import streamlit as st
import pandas as pd
from quantumrunner import run_quantum_notebook
import os
import time
from io import StringIO
import csv

def preprocess_csv_data(uploaded_file):
    """
    Tries to read the CSV file robustly, handling common parsing errors.
    Returns a cleaned pandas DataFrame or None if preprocessing fails.
    """
    
    # Attempt 1: Read with default settings
    try:
        # Decode the file and read it into a DataFrame
        string_data = StringIO(uploaded_file.getvalue().decode("utf-8"))
        df = pd.read_csv(string_data, header=None)
        st.success("✅ CSV file read with default settings.")
        return df
    except pd.errors.ParserError as e:
        print(f"ParserError: {e}")
        
    # Attempt 2: Skip bad lines
    try:
        string_data = StringIO(uploaded_file.getvalue().decode("utf-8"))
        df = pd.read_csv(string_data, header=None, on_bad_lines='skip')
        return df
    except Exception as e:
        st.error(f"❌ Could not fix by skipping lines: {e}")

    # Attempt 3: Try different common delimiters
    try:
        string_data = StringIO(uploaded_file.getvalue().decode("utf-8"))
        # Try a semicolon
        df = pd.read_csv(string_data, header=None, sep=';')
        st.success("✅ Corrected by using a semicolon as a separator.")
        return df
    except Exception as e:
        st.error(f"❌ Could not fix with different delimiters: {e}")

    st.error("❌ Preprocessing failed. Please check your CSV file for inconsistencies.")
    return None

# Streamlit page setup
st.set_page_config(page_title="Quantum Apriori Algorithm Dashboard", layout="wide")

st.title("⚛️ Quantum Apriori Algorithm Dashboard")
st.markdown("""
Upload your **Transaction Dataset (CSV)** and run the **Quantum Apriori Algorithm** using the IBM Quantum backend.  
""")

# File uploader
uploaded_file = st.file_uploader("📂 Upload your transaction dataset", type=["csv"])

if uploaded_file is not None:
    
    df_preview = preprocess_csv_data(uploaded_file)
    
    if df_preview is not None:
        # Save uploaded file to a temporary path
        temp_path = "uploaded_dataset.csv"
        df_preview.to_csv(temp_path, header=False, index=False)
    
        st.success("✅ File uploaded and preprocessed successfully!")
        st.subheader("🔍 Preview of Uploaded Dataset (Cleaned)")
        st.dataframe(df_preview.head())

        # Run button
        if st.button("🚀 Run Quantum Apriori Algorithm"):
            with st.spinner("Running Quantum Apriori on IBM backend... this may take several minutes ⏳"):
                try:
                    start_time = time.time()
                    
                    # Pass both the notebook path and the uploaded CSV path to the runner
                    notebook_path = "new.ipynb"
                    df_results, diagnostics = run_quantum_notebook(notebook_path, temp_path)
                    
                    end_time = time.time()
                    duration = end_time - start_time

                    if df_results is not None:
                        st.success(f"✅ Quantum computation completed in {duration:.2f} seconds!")
                        st.subheader("📊 Frequent Itemsets (Quantum Results)")
                        st.dataframe(df_results, use_container_width=True)

                        # Provide download button for results
                        csv = df_results.to_csv(index=False).encode("utf-8")
                        st.download_button(
                            label="⬇️ Download Quantum Results (CSV)",
                            data=csv,
                            file_name="quantum_results.csv",
                            mime="text/csv"
                        )
                    else:
                        st.error("❌ An error occurred during the quantum computation.")
                        st.text("Diagnostics:")
                        st.json(diagnostics)


                except Exception as e:
                    st.error(f"❌ Error during execution: {str(e)}")

    else:
        st.warning("Please upload a valid CSV file.")
else:
    st.info("👆 Please upload a transaction dataset to begin.")