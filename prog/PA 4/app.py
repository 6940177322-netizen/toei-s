import streamlit as st
import pandas as pd
import json
import html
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
    
if "passage_data" not in st.session_state:
    st.session_state.passage_data = None


#--------------------------------------------------------
#part ใส่คำ
st.title("Vocabulary Quiz Generator📚") 
st.write("made by Pitranaree Kittiwanitchawat")      
st.header("Enter your vocabulary🔽")    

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
        invalid_words = []
        for word in st.session_state.words:
            if not check_word(word):
                invalid_words.append(word)
        if invalid_words:
            st.error(f"The following words are not valid English words: {', '.join(invalid_words)}")
            st.stop()
            
        prompt = f""" 
            Create English fill in the blank questions using these vocab
        {st.session_state.words}
        
        Return Only valid json with this structure:
        {{
            "questions": [
                {{
                    "question": "Sentence with one blank ______",
                    "choice": ["option1", "option2", "option3", "option4", "option5"],
                    "answer": "correct word",
                    "explanation": "Explanation of the answer"
                }}
            ],
            "vocabulary": [
                {{
                    "word": "success",
                    "part_of_speech": "Noun",
                    "thai_meaning": "ความสำเร็จ",
                    "example":" Success requires hard work.",
                    "other_parts_of_speech": ["adjective: successful", "verb: succeed"],
                    "other_forms": ["past: succeeded", "past participle: succeeded", "present participle: succeeding"]
                    
                }}
            ]
            
        }}
        Requirements:
        1. use given vocab
        2. Each Q have one blank
        3. Make the sentences suitable for English learner
        4. Provide answer key at the end
        5. write the Q all in English
        6. other parts of speech should have many as possible
        7. if the word is a verb, provide the other forms of the verb (past, past participle, present participle)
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

        if data is not None and "questions" in data:
            for i, q in enumerate(data["questions"]):   
                st.write(f'**Question{i+1}**')
                st.write(f'{q["question"]}')
                choices = html.escape(", ".join(q["choice"]))
                st.markdown(
                    f'<div style="color: #854d0e; background-color: #fef9c3; '
                    f'padding: 10px 14px; border-left: 4px solid #eab308; '
                    f'border-radius: 6px;"><strong>Choices:</strong> {choices}</div>',
                    unsafe_allow_html=True,
                )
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
                        st.success("Correct!😁")
                    
                    else:
                        st.error("Incorrect😀")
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
    #part สร้าง passage สั้น ๆ ให้อ่าน
if data is not None and "vocabulary" in data:
    if st.session_state.passage_data is None:
        vocab_list = [vocab["word"] for vocab in data["vocabulary"]]
        vocab_str = ", ".join(vocab_list)
        prompt_passage = f"""
    Create a short passage using the following vocabulary words: {vocab_str}.
    The passage should be suitable for English learners and should be around 150-300 words.
     Provide:
        1. The passage text in English.
        2. Thai translation.
        3. Explanation in Thai with the vocabulary words numbered.
        4. give the part of speech for each vocabulary word in the explanation.
        5. try to use all of the given vocabulary words in the passage.
    Return only valid json with this structure:
    {{
        "passage": "The passage text here.",
        "thai_translation": "Thai translation of the passage here.",
        "explanation": "Additional explanation in Thai.",
    }}
    """
        with st.spinner("Generating passage..."):
            try:
                response = client.models.generate_content(
                    model=MODEL,
                    contents=prompt_passage,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json"
                    )
                )
                passage_data = json.loads(response.text)
                st.session_state.passage_data = passage_data
            except Exception as e:
                st.error(f"Error generating passage: {e}")

    passage_data = st.session_state.passage_data
#------------------------------------------------------
#part แสดง passage และ highlight คำศัพท์
    st.subheader("Short Passage for practice")
    if passage_data is not None:
        import re
        import html

        passage = passage_data["passage"]
        highlighted_passage = html.escape(passage)

        vocab_list = [vocab["word"] for vocab in data["vocabulary"]]
        for word in vocab_list:
            pattern = re.compile(
                r'\b(' + re.escape(word) + r')\b',
                re.IGNORECASE
            )

            highlighted_passage = pattern.sub(
                r'<mark style="background-color: #FFF176; color: #333; padding: 2px 4px; border-radius: 4px;">\1</mark>',
                highlighted_passage
            )

        st.markdown(
            highlighted_passage,
            unsafe_allow_html=True
        )

        st.markdown(f"**Thai translation of Passage:** {passage_data['thai_translation']}")
        st.markdown(f"**Explanation:** {passage_data['explanation']}")
    #--------------------------------------------------------
    #part reset
def reset():
        st.session_state.words = []
        st.session_state.quiz_data = None
        st.session_state.user_answers = {}
        st.session_state.checked = {}
        st.session_state.vocabulary_input = ""
        st.session_state.passage_data = None
        
        for key in list(st.session_state.keys()):
            if key.startswith("answer_"):
                del st.session_state[key]
                
st.button("Reset", on_click=reset)