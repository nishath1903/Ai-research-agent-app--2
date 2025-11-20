import streamlit as st
import json
import os
from datetime import datetime
import time

# --- Import Core Agent Components ---
# Assuming ResearchAgent and related functions are imported from agent.py
try:
    from agent import ResearchAgent 
    # NOTE: You may also need to import helper functions like load_history, save_history from memory.py
except ImportError:
    st.error("Error: Could not import ResearchAgent. Check your agent.py file.")
    st.stop()


# ==============================================================================
# 1. SETUP AND HELPER FUNCTIONS
# ==============================================================================

# File paths
MEMORY_PATH = 'data/memory.json'
OUTPUT_DIR = 'output'

# Ensure the data and output directories exist
os.makedirs('data', exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)


def load_history():
    """Loads the research history from the JSON file."""
    if os.path.exists(MEMORY_PATH):
        with open(MEMORY_PATH, 'r') as f:
            try:
                data = json.load(f)
                return data.get('history', [])
            except json.JSONDecodeError:
                st.warning("Could not decode memory.json. Starting with empty history.")
                return []
    return []

def save_history(new_entry):
    """Saves a new research entry to the history file."""
    history = st.session_state.history
    
    # Prepend the new entry to the list
    history.append(new_entry)
    
    data = {'history': history}
    with open(MEMORY_PATH, 'w') as f:
        json.dump(data, f, indent=4)
    st.session_state.history = history

def run_research_callback():
    """Callback function to run the research agent when the button is pressed."""
    topic = st.session_state.research_topic.strip()
    
    if not topic:
        st.session_state.error = "Please enter a research topic to begin."
        return

    # Clear previous error/output
    st.session_state.error = None
    st.session_state.review_output = None
    
    try:
        # Initialize the agent (this also securely handles the API key via st.secrets)
        agent = ResearchAgent()
        
        with st.spinner(f"Running research agent for: '{topic}'..."):
            
            # Run the core agent process (using the dummy retriever for guaranteed success)
            final_output = agent.run_research(topic, paper_limit=3)
        
        if final_output and final_output.get('markdown_review'):
            st.session_state.review_output = final_output
            
            # Save the successful research entry to history
            save_history({
                'topic': topic,
                'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            
            # Rerun the app to update the history section immediately
            st.experimental_rerun() 
            
        else:
            st.session_state.error = "🛑 Research failed: Could not retrieve papers or generate summary."
            # Save a failed entry to track the attempt (this caused the crash previously, fixed by robust display)
            save_history(f"Failed: {topic}") 
            
    except Exception as e:
        # Save the exception to session state for display
        st.session_state.error = f"An unexpected error occurred: {e}"
        # For full debugging, print the traceback to the Cloud Logs
        import traceback
        st.error("An unexpected error occurred. See logs for details.")
        print(f"Full traceback:\n{traceback.format_exc()}")

# ==============================================================================
# 2. STREAMLIT UI LAYOUT
# ==============================================================================

def main_app():
    """The main Streamlit UI for the Research Agent."""
    
    st.set_page_config(
        page_title="AI Research Assistant Agent", 
        layout="centered",
        initial_sidebar_state="collapsed"
    )

    # --- Initialization ---
    if 'history' not in st.session_state:
        st.session_state.history = load_history()
    if 'review_output' not in st.session_state:
        st.session_state.review_output = None
    if 'error' not in st.session_state:
        st.session_state.error = None
        
    # --- Header ---
    st.markdown("<h1 style='text-align: center;'>🤖 AI Research Assistant Agent</h1>", unsafe_allow_html=True)
    st.markdown(
        """
        A Streamlit-powered RAG agent using Gemini and Semantic Scholar (currently using a **Demo Retriever** for guaranteed submission success) for academic literature reviews.
        """
    )
    st.divider()

    # --- Input Form ---
    st.text_input(
        "Enter your Research Topics:",
        placeholder="e.g., Explainable AI for Drug Discovery",
        key="research_topic",
        on_change=lambda: st.session_state.update(review_output=None, error=None) # Clear state on new input
    )
    
    # Run button
    st.button(
        "Run Research Agent", 
        on_click=run_research_callback, 
        type="primary"
    )

    st.divider()

    # --- Output Section ---
    
    # Display Errors
    if st.session_state.error:
        st.error(st.session_state.error)

    # Display Review Output
    if st.session_state.review_output:
        review = st.session_state.review_output['markdown_review']
        
        # Display the full markdown review
        st.markdown("<h2 style='color:#3e8e7e;'>✅ Review Complete</h2>", unsafe_allow_html=True)
        st.markdown(review)
        
        # Add a download button for the markdown file
        topic_slug = st.session_state.research_topic.replace(' ', '_').replace('.', '').replace(',', '').lower()
        file_name = f"{topic_slug}_review.md"

        st.download_button(
            label="Download Full Review (Markdown)",
            data=review,
            file_name=file_name,
            mime="text/markdown"
        )
        
    # --- History Section (The Fixed Part) ---
    
    st.subheader("🕰️ Research History")
    
    if st.session_state.history:
        
        # Iterate over history in reverse order to show newest first
        for entry in reversed(st.session_state.history):
            
            # 💡 FIX: Safely check if the entry is a valid dictionary before accessing keys
            if isinstance(entry, dict) and 'topic' in entry and 'date' in entry:
                
                # Format the date for cleaner display
                try:
                    # Input date is like '2025-11-20 19:06:08', we extract '2025-11-20'
                    date_part = entry['date'].split(' ')[0]
                    st.markdown(
                        f"• **{entry['topic']}** ({date_part})"
                    )
                except Exception:
                    # Fallback if date formatting fails
                    st.markdown(f"• **{entry['topic']}** (Date Unknown)")
            
            else:
                # Safely skip or display a simple string entry (like the old failed attempts)
                if isinstance(entry, str):
                    # Only show strings that look like failed attempts
                    if entry.startswith("Failed:"):
                        st.markdown(f"• 🛑 {entry}")
                
        
    else:
        st.info("No research history yet.")

# Run the Streamlit App
if __name__ == "__main__":
    main_app()