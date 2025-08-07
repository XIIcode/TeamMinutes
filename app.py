import streamlit as st
from supabase import create_client, Client
from datetime import datetime
import os
from typing import List, Dict, Optional

# Initialize connection
@st.cache_resource
def init_connection():
    url = st.secrets["SUPABASE"]["SUPABASE_URL"]
    key = st.secrets["SUPABASE"]["SUPABASE_KEY"]
    return create_client(url, key)


supabase = init_connection()

# Page config
st.set_page_config(
    page_title="Team Meeting Tracker",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for modern look
st.markdown("""
    <style>
    .main {
        background-color: #f8f9fa;
    }
    .stTextInput input, .stTextArea textarea, .stDateInput input, .stSelectbox select {
        background-color: white !important;
        border-radius: 8px !important;
    }
    .css-1v0mbdj {
        border-radius: 8px;
    }
    .block-container {
        padding-top: 2rem;
    }
    .stButton>button {
        background-color: #4f8bf9;
        color: white;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        border: none;
        transition: all 0.2s;
    }
    .stButton>button:hover {
        background-color: #3a7bf7;
        transform: translateY(-1px);
        box-shadow: 0 2px 6px rgba(0,0,0,0.1);
    }
    .meeting-card {
        background-color: white;
        border-radius: 10px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        transition: all 0.2s;
    }
    .meeting-card:hover {
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    .tag {
        display: inline-block;
        padding: 0.25rem 0.5rem;
        border-radius: 12px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-right: 0.5rem;
    }
    .tag-pending {
        background-color: #fff3cd;
        color: #856404;
    }
    .tag-completed {
        background-color: #d4edda;
        color: #155724;
    }
    </style>
""", unsafe_allow_html=True)

# Session state initialization
if 'current_meeting' not in st.session_state:
    st.session_state.current_meeting = None

# Helper functions
def fetch_meetings() -> List[Dict]:
    try:
        response = supabase.table('meetings').select('*').order('date', desc=True).execute()
        return response.data if response.data else []
    except Exception as e:
        st.error(f"Error fetching meetings: {e}")
        return []

def fetch_suggestions(meeting_id: int) -> List[Dict]:
    try:
        response = supabase.table('suggestions').select('*').eq('meeting_id', meeting_id).execute()
        return response.data if response.data else []
    except Exception as e:
        st.error(f"Error fetching suggestions: {e}")
        return []

def fetch_action_items(meeting_id: int) -> List[Dict]:
    try:
        response = supabase.table('action_items').select('*').eq('meeting_id', meeting_id).execute()
        return response.data if response.data else []
    except Exception as e:
        st.error(f"Error fetching action items: {e}")
        return []

def create_meeting_record(title: str, date: str, attendees: str) -> Optional[int]:
    try:
        response = supabase.table('meetings').insert({
            "title": title,
            "date": date,
            "attendees": attendees,
            "created_at": datetime.now().isoformat()
        }).execute()
        return response.data[0]['id'] if response.data else None
    except Exception as e:
        st.error(f"Error creating meeting: {e}")
        return None

def create_suggestion_record(meeting_id: int, member_name: str, suggestion: str):
    try:
        supabase.table('suggestions').insert({
            "meeting_id": meeting_id,
            "member_name": member_name,
            "suggestion": suggestion,
            "created_at": datetime.now().isoformat()
        }).execute()
    except Exception as e:
        st.error(f"Error creating suggestion: {e}")

def create_action_item(meeting_id: int, description: str, owner: str, due_date: str):
    try:
        supabase.table('action_items').insert({
            "meeting_id": meeting_id,
            "description": description,
            "owner": owner,
            "due_date": due_date,
            "status": "Pending",
            "created_at": datetime.now().isoformat()
        }).execute()
    except Exception as e:
        st.error(f"Error creating action item: {e}")

def update_action_item_status(item_id: int, status: str):
    try:
        supabase.table('action_items').update({
            "status": status
        }).eq('id', item_id).execute()
    except Exception as e:
        st.error(f"Error updating action item: {e}")

# App layout
def main():
    st.title("📝 Team Meeting Tracker")
    
    # Sidebar for meeting selection/creation
    with st.sidebar:
        st.header("Meetings")
        
        # New meeting form
        with st.expander("➕ Create New Meeting", expanded=False):
            with st.form("new_meeting"):
                title = st.text_input("Meeting Title*", placeholder="Weekly Team Sync")
                date = st.date_input("Meeting Date*")
                attendees = st.text_area("Attendees*", placeholder="John, Jane, Mike")
                submitted = st.form_submit_button("Create Meeting")
                
                if submitted:
                    if not title or not attendees:
                        st.error("Please fill all required fields (*)")
                    else:
                        meeting_id = create_meeting_record(title, str(date), attendees)
                        if meeting_id:
                            st.session_state.current_meeting = meeting_id
                            st.success(f"Meeting '{title}' created!")
                            st.rerun()
        
        # Existing meetings list
        st.subheader("Past Meetings")
        meetings = fetch_meetings()
        
        if not meetings:
            st.info("No meetings found")
        
        for meeting in meetings:
            btn = st.button(
                f"{meeting['title']} - {meeting['date']}", 
                key=f"meeting_{meeting['id']}",
                use_container_width=True
            )
            if btn:
                st.session_state.current_meeting = meeting['id']
                st.rerun()
    
    # Main content area
    if st.session_state.current_meeting:
        meetings = fetch_meetings()  # Refresh data
        current_meeting_data = next((m for m in meetings if m['id'] == st.session_state.current_meeting), None)
        
        if current_meeting_data:
            col1, col2 = st.columns([3, 2])
            
            with col1:
                st.header(current_meeting_data['title'])
                st.caption(f"Date: {current_meeting_data['date']} • Attendees: {current_meeting_data['attendees']}")
                
                # Meeting minutes section
                with st.expander("📋 Meeting Minutes", expanded=True):
                    minutes = st.text_area(
                        "Notes from the meeting",
                        value=current_meeting_data.get('minutes', ''),
                        height=200,
                        placeholder="Key discussion points, decisions made, etc.",
                        key=f"minutes_{current_meeting_data['id']}"
                    )
                    if st.button("Save Minutes", key=f"save_minutes_{current_meeting_data['id']}"):
                        try:
                            supabase.table('meetings').update({
                                "minutes": minutes
                            }).eq('id', st.session_state.current_meeting).execute()
                            st.success("Minutes saved!")
                        except Exception as e:
                            st.error(f"Error saving minutes: {e}")
                
                # Suggestions section
                st.subheader("💡 Team Suggestions")
                suggestions = fetch_suggestions(st.session_state.current_meeting)
                
                if not suggestions:
                    st.info("No suggestions yet")
                
                for suggestion in suggestions:
                    with st.container():
                        st.markdown(f"""
                            <div class="meeting-card">
                                <div style="display: flex; justify-content: space-between; align-items: center;">
                                    <strong>{suggestion['member_name']}</strong>
                                    <small style="color: #6c757d;">{suggestion['created_at'][:10]}</small>
                                </div>
                                <p style="margin-top: 0.5rem;">{suggestion['suggestion']}</p>
                            </div>
                        """, unsafe_allow_html=True)
                
                # New suggestion form
                with st.form("new_suggestion"):
                    member_name = st.text_input("Your Name*", placeholder="Enter your name")
                    suggestion_text = st.text_area("Your Suggestion*", placeholder="Share your idea or feedback")
                    submitted = st.form_submit_button("Submit Suggestion")
                    
                    if submitted:
                        if not member_name or not suggestion_text:
                            st.error("Please fill all required fields (*)")
                        else:
                            create_suggestion_record(st.session_state.current_meeting, member_name, suggestion_text)
                            st.rerun()
            
            with col2:
                # Action items section
                st.subheader("✅ Action Items")
                action_items = fetch_action_items(st.session_state.current_meeting)
                
                if not action_items:
                    st.info("No action items yet")
                
                for item in action_items:
                    with st.container():
                        status = item['status']
                        st.markdown(f"""
                            <div class="meeting-card">
                                <div style="display: flex; justify-content: space-between; align-items: center;">
                                    <strong>{item['description']}</strong>
                                    <span class="tag {'tag-completed' if status == 'Completed' else 'tag-pending'}">
                                        {status}
                                    </span>
                                </div>
                                <p style="margin: 0.5rem 0;">👤 Owner: {item['owner']}</p>
                                <p style="margin: 0.5rem 0 0;">📅 Due: {item['due_date']}</p>
                                <div style="margin-top: 1rem; display: flex; gap: 0.5rem;">
                        """, unsafe_allow_html=True)
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.button("Mark Complete", key=f"complete_{item['id']}"):
                                update_action_item_status(item['id'], "Completed")
                                st.rerun()
                        with col2:
                            if st.button("Mark Pending", key=f"pending_{item['id']}"):
                                update_action_item_status(item['id'], "Pending")
                                st.rerun()
                        
                        st.markdown("</div></div>", unsafe_allow_html=True)
                
                # New action item form
                with st.expander("➕ Add Action Item", expanded=True):
                    with st.form("new_action_item"):
                        description = st.text_input("Task Description*", placeholder="What needs to be done?")
                        owner = st.text_input("Owner*", placeholder="Who's responsible?")
                        due_date = st.date_input("Due Date*")
                        submitted = st.form_submit_button("Add Action Item")
                        
                        if submitted:
                            if not description or not owner:
                                st.error("Please fill all required fields (*)")
                            else:
                                create_action_item(
                                    st.session_state.current_meeting,
                                    description,
                                    owner,
                                    str(due_date)
                                )
                                st.rerun()
        else:
            st.warning("Meeting not found. Please select another meeting.")
            st.session_state.current_meeting = None
    else:
        st.info("Please select or create a meeting from the sidebar.")

if __name__ == "__main__":
    main()