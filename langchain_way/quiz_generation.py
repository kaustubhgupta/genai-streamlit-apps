from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableParallel, RunnableSequence
from pydantic import BaseModel, Field
from typing import List, Literal
from dotenv import load_dotenv
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
import streamlit as st


def create_scorecard_pdf(quiz, answers, score):
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.75 * 72,
        leftMargin=0.75 * 72,
        topMargin=0.75 * 72,
        bottomMargin=0.75 * 72,
    )
    styles = getSampleStyleSheet()
    score_style = ParagraphStyle(
        "Score",
        parent=styles["Heading2"],
        textColor=colors.HexColor(
            "#15803d" if score == len(quiz.questions) else "#b91c1c"
        ),
    )
    content = [
        Paragraph(escape(quiz.title), styles["Title"]),
        Spacer(1, 12),
        Paragraph(f"Score: {score} / {len(quiz.questions)}", score_style),
        Spacer(1, 12),
    ]

    for index, question in enumerate(quiz.questions):
        selected = answers[index]
        choices = {
            "A": question.option_a,
            "B": question.option_b,
            "C": question.option_c,
        }
        status = "Correct" if selected == question.correct_answer else "Incorrect"
        content.append(
            Paragraph(
                f"<b>{index + 1}. {escape(question.question)}</b>",
                styles["BodyText"],
            )
        )
        for option_label, option in choices.items():
            markers = []
            if option_label == selected:
                markers.append("your answer")
            if option_label == question.correct_answer:
                markers.append("correct answer")
            marker_text = f" ({', '.join(markers)})" if markers else ""
            content.append(
                Paragraph(
                    f"{option_label}. {escape(option)}{marker_text}",
                    styles["BodyText"],
                )
            )
        content.extend(
            [
                Paragraph(
                    f"Your answer: {selected}. {escape(choices[selected])} ({status})",
                    styles["BodyText"],
                ),
                Paragraph(
                    f"Correct answer: {question.correct_answer}. "
                    f"{escape(choices[question.correct_answer])}",
                    styles["BodyText"],
                ),
                Spacer(1, 12),
            ]
        )

    document.build(content)
    return buffer.getvalue()


class QuizQuestion(BaseModel):
    question: str = Field(description="The quiz question")

    option_a: str = Field(description="Option A")
    option_b: str = Field(description="Option B")
    option_c: str = Field(description="Option C")

    correct_answer: Literal["A", "B", "C"] = Field(
        description="Correct answer: A, B, or C"
    )


class Quiz(BaseModel):
    title: str = Field(description="Title of the quiz")

    questions: List[QuizQuestion] = Field(
        min_length=5, max_length=5, description="Exactly 5 quiz questions"
    )


load_dotenv()

model = ChatOpenAI(model="gpt-6-luna")
model_quiz_structure = model.with_structured_output(Quiz)
gemini_model = ChatGoogleGenerativeAI(model="gemini-3.5-flash")

quiz_prompt = PromptTemplate(template="""
Generate exactly 5 multiple-choice quiz questions about this topic: {user_input}
Each question must have exactly 3 distinct choices (A, B, and C), one correct answer,
and no overlap with the other questions. Keep every question and answer focused
on the requested topic. Return the correct answer for each question.
""")
combination_prompt = PromptTemplate(template="""
Use these two drafts to create a polished quiz with exactly 5 distinct questions
about the requested topic. Each question must have 3 choices and exactly one
correct answer. Return the quiz title, questions, choices, and answer key.

Model 1: {model_1}

Model 2: {model_2}
""")
str_parser = StrOutputParser()

parallel_chain = RunnableParallel(
    {
        "model_1": RunnableSequence(quiz_prompt, model, str_parser),
        "model_2": RunnableSequence(quiz_prompt, gemini_model, str_parser),
    }
)

full_chain = parallel_chain | combination_prompt | model_quiz_structure


def clear_quiz_responses():
    quiz = st.session_state.get("quiz")
    question_count = len(quiz.questions) if quiz is not None else 0
    for index in range(question_count):
        st.session_state.pop(f"quiz_answer_{index}", None)
    st.session_state.quiz_answers = {}
    st.session_state.quiz_score = None
    st.session_state.quiz_submitted = False


st.set_page_config(page_title="Quiz Generator", page_icon="📝")
st.title("Quiz Generator")
st.write("Create a five-question multiple-choice quiz on any topic and test yourself.")

with st.form("quiz_topic_form"):
    topic = st.text_input("Quiz topic", placeholder="For example: Laptop basics")
    generate_quiz = st.form_submit_button("Generate quiz", type="primary")

if generate_quiz:
    if not topic.strip():
        st.warning("Enter a topic before generating a quiz.")
    else:
        st.session_state.pop("quiz", None)
        st.session_state.quiz_submitted = False
        st.session_state.quiz_score = None
        st.session_state.quiz_answers = {}
        for index in range(5):
            st.session_state.pop(f"quiz_answer_{index}", None)
        try:
            with st.spinner("Generating your quiz..."):
                st.session_state.quiz = full_chain.invoke({"user_input": topic.strip()})
        except Exception as exc:
            st.error(f"Could not generate the quiz: {exc}")

quiz = st.session_state.get("quiz")
if quiz is not None:
    st.header(quiz.title)
    st.button("Clear responses", on_click=clear_quiz_responses)

    with st.form("quiz_attempt_form"):
        answers = {}
        for index, question in enumerate(quiz.questions):
            st.markdown(f"**{index + 1}. {question.question}**")
            choices = {
                "A": question.option_a,
                "B": question.option_b,
                "C": question.option_c,
            }
            answers[index] = st.radio(
                f"Answer question {index + 1}",
                options=list(choices),
                format_func=lambda letter, choices=choices: (
                    f"{letter}. {choices[letter]}"
                ),
                index=None,
                key=f"quiz_answer_{index}",
                label_visibility="collapsed",
            )

        submitted = st.form_submit_button("Submit quiz", type="primary")

    if submitted:
        unanswered = [index + 1 for index, answer in answers.items() if answer is None]
        if unanswered:
            st.warning(
                "Answer all questions before submitting. "
                f"Unanswered: {', '.join(map(str, unanswered))}."
            )
        else:
            st.session_state.quiz_answers = answers
            st.session_state.quiz_score = sum(
                answers[index] == question.correct_answer
                for index, question in enumerate(quiz.questions)
            )
            st.session_state.quiz_submitted = True

    if st.session_state.get("quiz_submitted"):
        score = st.session_state.quiz_score
        score_message = f"Your score: {score} / {len(quiz.questions)}"
        if score == len(quiz.questions):
            st.success(score_message)
        else:
            st.error(score_message)

        for index, question in enumerate(quiz.questions):
            selected = st.session_state.quiz_answers[index]
            is_correct = selected == question.correct_answer
            status = "Correct" if is_correct else "Incorrect"
            choices = {
                "A": question.option_a,
                "B": question.option_b,
                "C": question.option_c,
            }
            st.markdown(
                f"**Question {index + 1}: {status}** — "
                f"Your answer: {selected}. {choices[selected]}  \n"
                f"Correct answer: {question.correct_answer}. "
                f"{choices[question.correct_answer]}"
            )

        st.download_button(
            "Download scorecard PDF",
            data=create_scorecard_pdf(
                quiz,
                st.session_state.quiz_answers,
                score,
            ),
            file_name="quiz-scorecard.pdf",
            mime="application/pdf",
        )
