import requests


def call_ollama(prompt):
    """Helper function to call Ollama API"""
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "qwen2.5:14b",
            "prompt": prompt,
            "stream": False
        }
    )
    data = response.json()
    return data.get("response", "No response from model")


def generate_initial_summary(resume_text):
    """Generate initial summary from resume"""
    prompt = f"""
    Analyze this resume and create a comprehensive summary. Focus on:
    - Key skills and experience
    - Education background
    - Notable achievements
    - Relevant work history
    
    Resume:
    {resume_text}
    
    Provide a clear, structured summary that will help generate relevant interview questions.
    """
    return call_ollama(prompt)


def generate_first_question(resume_summary):
    """Generate the first interview question based on resume summary"""
    prompt = f"""
    Based on this candidate's resume summary, generate ONE relevant interview question.
    The question should be:
    - Specific to their background
    - Open-ended to allow detailed response
    - Professional and appropriate for a job interview
    
    Resume Summary:
    {resume_summary}
    
    Return ONLY the question, nothing else.
    """
    return call_ollama(prompt)


def update_summary_and_generate_question(resume_summary, conversation_history, question_number):
    """Update summary with new answer and generate next question"""
    prompt = f"""
    You are conducting an interview. Here's the context:
    
    Original Resume Summary:
    {resume_summary}
    
    Conversation History:
    {conversation_history}
    
    Task:
    1. First, update the candidate summary by incorporating insights from their answers so far.
    2. Then, generate the next interview question (Question #{question_number}).
    
    The question should:
    - Build on previous answers
    - Explore different aspects not yet covered
    - Be relevant to their background
    - Be open-ended for detailed response
    
    Format your response as:
    UPDATED_SUMMARY:
    [updated summary here]
    
    NEXT_QUESTION:
    [the next question here]
    """
    return call_ollama(prompt)


def generate_final_analysis(resume_summary, full_conversation):
    """Generate final candidate analysis after interview"""
    prompt = f"""
    You are an HR professional analyzing a candidate after a complete interview.
    
    Original Resume Summary:
    {resume_summary}
    
    Complete Interview Conversation:
    {full_conversation}
    
    Provide a comprehensive final analysis including:
    1. Overall Assessment
    2. Strengths identified
    3. Areas of concern or gaps
    4. Communication skills evaluation
    5. Technical/Professional competency
    6. Cultural fit assessment
    7. Recommendation (Strong Candidate / Moderate / Needs Improvement)
    8. Suggested next steps
    
    Be professional, objective, and constructive in your analysis.
    """
    return call_ollama(prompt)


def analyze_resume(resume_text):
    """Legacy function for backward compatibility"""
    prompt = f"""
    Summarize this resume and generate interview questions.

    Resume:
    {resume_text}
    """
    return call_ollama(prompt)