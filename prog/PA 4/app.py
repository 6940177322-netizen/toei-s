import streamlit as st
import pandas as pd
import json
import requests
from google import genai
from google.genai import types


MODEL = "gemini-3.5-flash-lite"

client = genai.Client(
    api_key= st.secrets["GEMINI_API_KEY"]
)

def check_word(word):
    url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
    response = requests.get(url)
    if response.status_code == 200:
        return True
    else:
        return False
    
        
#-------------------------------
#part ตั้งค่าเริ่มต้น session state
if "words" not in st.session_state:
    st.session_state.words = []

if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
    
if "user_answers" not in st.session_state:
    st.session_state.user_answers = {}
    
if "checked" not in st.session_state:
    st.session_state.checked = {}


#--------------------------------------------------------
#part ใส่คำ
st.title(" Vocabulary Quiz Generator") 
st.write("made by Pitranaree Kiitwanitchawat")      
st.header("Enter your vocabulary")    

with st.form("vocabulary_form"):
    vocabulary = st.text_area(
        "Enter up to 10 words:",
        key="vocabulary_input",
        placeholder= "success\nencounter\ntribe\nvisual"
    )
    submit = st.form_submit_button("Submit")
    
if submit:
    words = vocabulary.splitlines()
    words = [word.strip() for word in words if word.strip()]

    if len(words) > 10:
        st.error("Please enter no more than 10 words.")
    
    elif len(words) == 0:
        st.warning("Please enter some vocabulary.")
    
    else: 
        st.session_state.words = words
        st.session_state.quiz_data = None
        st.session_state.user_answers = {}
        st.session_state.checked = {}
        
        st.success(f"Vocabulary submitted: {', '.join(words)}")
        
        
        
if st.session_state.words:
    if st.button("Generate Quiz"):
        words =vocabulary.split(",")
        invalid_words = []
        for word in st.session_state.words:
            if not check_word(word):
                invalid_words.append(word)
        if invalid_words:
            st.error(f"The following words are not valid English words: {', '.join(invalid_words)}")
        prompt = f""" 
            Create English fill in the blank questions using these vocab
        {st.session_state.words}
        
        Return Only valid json with this structure:
        {{
            "questions": [
                {{
                    "question": "Sentence with one blank ______",
                    "answer": "correct word",
                    "explanation": "Explanation of the answer"
                }}
            ],
            "vocabulary": [
                {{
                    "word": "success",
                    "part_of_speech": "Noun",
                    "thai_meaning": "ความสำเร็จ",
                    "example":" Success requires hard work."
                }}
            ]
            
        }}
        Requirements:
        1. use given vocab
        2. Each Q have one blank
        3. Make the sentences suitable for English learner
        4. Provide answer key at the end
        5. write the Q all in English
        """
        with st.spinner("We are preparing your quiz...."):
                try:
                    response = client.models.generate_content(
                        model=MODEL,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json"
                        )
                    )
                    data = json.loads(response.text)
                
                    st.session_state.quiz_data = data
                    st.session_state.user_answers = {}
                    st.session_state.checked = {}
                except Exception as e:
                    st.error(f"Error: {e}")
                    
else:
    st.info("Please submit your vocabulary first.")
                           
#--------------------------------------------------------
#part ตรวจคำตอบ
if "quiz_data" in st.session_state:
        data = st.session_state.quiz_data
        st.subheader("Your Vocabulary Quiz")
        
        #if "user_answers" not in st.session_state:
            #st.session_state.user_answers = {}
            
        #if "checked" not in st.session_state:
            #st.session_state.checked = {}
        if data is not None and "questions" in data:
            for i, q in enumerate(data["questions"]):   
                st.write(f'**Question{i+1}**')
                st.write(q["question"])
            
                answer = st.text_input(
                    f"your answer for Quiz{i+1}"
            )
            
                if st.button("Check Answer", key= f"check_{i}"):
                    correct_answer = q["answer"].strip().lower()
                    user_answer = answer.strip().lower()
                
                    st.session_state.user_answers[i] = user_answer
                    st.session_state.checked[i] = True

                if st.session_state.checked.get(i, False):
                    user_answer = st.session_state.user_answers[i]
                    correct_answer = q["answer"].strip().lower()
                
                    if user_answer == correct_answer:
                        st.success("Correct!")
                    
                    else:
                        st.error("Incorrect")
                        st.write(
                        f"Correct answer: **{q['answer']}**"
                    )
                    st.info(
                    f"Explanation: {q['explanation']}"
                )
                
                st.divider()
            
            
    #--------------------------------------------------------
    #part สรุปคำศัพท์
if data is not None and "vocabulary" in data:
    st.subheader("Vocabulary Summary")
    df = pd.DataFrame(data["vocabulary"])
    st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
    )
    
    #--------------------------------------------------------
    #part reset
def reset():
        st.session_state.words = []
        st.session_state.quiz_data = None
        st.session_state.user_answers = {}
        st.session_state.checked = {}
        st.session_state.vocabulary_input = ""
        
        for key in list(st.session_state.keys()):
            if key.startswith("answer_"):
                del st.session_state[key]
                
st.button("Reset", on_click=reset)