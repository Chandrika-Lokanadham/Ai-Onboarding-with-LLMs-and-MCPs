import os
import json
import uuid
from flask import Flask, render_template, request, jsonify, session

from resume_parser import extract_resume_text
from ollama_utils import (
    generate_initial_summary,
    generate_first_question,
    update_summary_and_generate_question,
    generate_final_analysis
)

app = Flask(__name__)
app.secret_key = os.urandom(24)  # Required for sessions

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Create uploads folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# In-memory storage for interview sessions (in production, use Redis or database)
interview_sessions = {}


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/start_interview", methods=["POST"])
def start_interview():
    """Initialize interview session with resume"""
    if "resume" not in request.files:
        return jsonify({"error": "No resume file provided"}), 400
    
    file = request.files["resume"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400
    
    # Save file
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
    file.save(filepath)
    
    # Extract resume text
    resume_text = extract_resume_text(filepath)
    
    # Generate initial summary
    resume_summary = generate_initial_summary(resume_text)
    
    # Generate first question
    first_question = generate_first_question(resume_summary)
    
    # Create interview session
    session_id = str(uuid.uuid4())
    interview_sessions[session_id] = {
        "resume_text": resume_text,
        "resume_summary": resume_summary,
        "current_summary": resume_summary,
        "conversation_history": [],
        "questions_asked": 0,
        "max_questions": 8,  # Target 6-10, set to 8 as middle
        "status": "in_progress"
    }
    
    # Add first question to history
    interview_sessions[session_id]["conversation_history"].append({
        "type": "question",
        "content": first_question,
        "question_number": 1
    })
    interview_sessions[session_id]["questions_asked"] = 1
    
    return jsonify({
        "session_id": session_id,
        "summary": resume_summary,
        "question": first_question,
        "question_number": 1,
        "total_questions": interview_sessions[session_id]["max_questions"]
    })


@app.route("/submit_answer", methods=["POST"])
def submit_answer():
    """Process answer and generate next question or final analysis"""
    data = request.json
    session_id = data.get("session_id")
    answer = data.get("answer", "").strip()
    
    if not session_id or session_id not in interview_sessions:
        return jsonify({"error": "Invalid session ID"}), 400
    
    if not answer:
        return jsonify({"error": "Answer cannot be empty"}), 400
    
    session_data = interview_sessions[session_id]
    
    # Add answer to conversation history
    session_data["conversation_history"].append({
        "type": "answer",
        "content": answer,
        "question_number": session_data["questions_asked"]
    })
    
    # Check if we've reached max questions
    if session_data["questions_asked"] >= session_data["max_questions"]:
        # Generate final analysis
        full_conversation = format_conversation_history(session_data["conversation_history"])
        final_analysis = generate_final_analysis(
            session_data["resume_summary"],
            full_conversation
        )
        session_data["status"] = "completed"
        session_data["final_analysis"] = final_analysis
        
        return jsonify({
            "status": "completed",
            "final_analysis": final_analysis,
            "total_questions": session_data["questions_asked"]
        })
    
    # Generate next question
    question_number = session_data["questions_asked"] + 1
    conversation_history = format_conversation_history(session_data["conversation_history"])
    
    response = update_summary_and_generate_question(
        session_data["current_summary"],
        conversation_history,
        question_number
    )
    
    # Parse response to extract updated summary and next question
    updated_summary, next_question = parse_summary_and_question(response)
    
    # Validate that we got a question
    if not next_question or len(next_question.strip()) < 10:
        # Fallback: generate a generic follow-up question
        next_question = f"Can you tell me more about that? (Question {question_number})"
    
    # Update session (only if summary was provided)
    if updated_summary:
        session_data["current_summary"] = updated_summary
    session_data["conversation_history"].append({
        "type": "question",
        "content": next_question,
        "question_number": question_number
    })
    session_data["questions_asked"] = question_number
    
    return jsonify({
        "status": "in_progress",
        "question": next_question,
        "question_number": question_number,
        "total_questions": session_data["max_questions"],
        "updated_summary": updated_summary
    })


def format_conversation_history(history):
    """Format conversation history as readable text"""
    formatted = []
    for item in history:
        if item["type"] == "question":
            formatted.append(f"Q{item['question_number']}: {item['content']}")
        else:
            formatted.append(f"A{item['question_number']}: {item['content']}")
    return "\n".join(formatted)


def parse_summary_and_question(response_text):
    """Parse the response to extract updated summary and next question"""
    # Try to split by the markers
    if "UPDATED_SUMMARY:" in response_text and "NEXT_QUESTION:" in response_text:
        parts = response_text.split("NEXT_QUESTION:")
        summary_part = parts[0].replace("UPDATED_SUMMARY:", "").strip()
        question_part = parts[1].strip() if len(parts) > 1 else ""
        return summary_part, question_part
    elif "NEXT_QUESTION:" in response_text:
        # If only question marker exists, extract question
        parts = response_text.split("NEXT_QUESTION:")
        question_part = parts[1].strip() if len(parts) > 1 else response_text.strip()
        return None, question_part
    else:
        # Fallback: assume the response is just the question
        # and keep the previous summary
        return None, response_text.strip()


@app.route("/get_session/<session_id>", methods=["GET"])
def get_session(session_id):
    """Get session information"""
    if session_id not in interview_sessions:
        return jsonify({"error": "Session not found"}), 404
    
    session_data = interview_sessions[session_id]
    return jsonify({
        "status": session_data["status"],
        "questions_asked": session_data["questions_asked"],
        "max_questions": session_data["max_questions"],
        "final_analysis": session_data.get("final_analysis")
    })


if __name__ == "__main__":
    app.run(debug=True)