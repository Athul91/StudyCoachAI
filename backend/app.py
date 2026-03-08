from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
import content_service
import os
import sys

base_dir = os.path.abspath(os.path.dirname(__file__))
# Add parent dir to path to allow importing agents
sys.path.append(os.path.join(base_dir, '..'))

app = Flask(__name__, 
            static_folder=os.path.join(base_dir, 'static'), 
            template_folder=os.path.join(base_dir, 'templates'))
app.config['JSON_AS_ASCII'] = False  # Properly serve unicode math symbols (Δ, π, ², etc.)
CORS(app)

# Initialize database on startup
try:
    from database import init_db
    init_db()
    print("[APP] Database initialized.")
except Exception as e:
    print(f"[APP] Database init warning: {e}")

# Initialize Agents
try:
    from agents.tutor_agent import TutorAgent
    tutor = TutorAgent()
except ImportError:
    class MockTutor:
        def teach_topic(self, t): return f"Mock explanation for {t}"
        def generate_quiz(self): return ["Q1?", "Q2?"]
    tutor = MockTutor()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/subjects', methods=['GET'])
def get_subjects():
    return jsonify(content_service.get_subjects())


@app.route('/api/topics/<subject>', methods=['GET'])
def get_topics(subject):
    topics = content_service.get_topics_by_subject(subject)
    if not topics:
        return jsonify({"error": "Subject not found"}), 404
    return jsonify(topics)


@app.route('/api/teach', methods=['POST'])
def teach_topic():
    data = request.json
    topic = data.get('topic')
    if not topic:
        return jsonify({"error": "No topic provided"}), 400
    
    # result contains both explanation HTML and structured quiz data
    result = tutor.teach_topic(topic)
    
    # Check if result is dict (new agent) or string (mock/old agent)
    if isinstance(result, dict):
        explanation = result.get('explanation', '')
        quiz = result.get('quiz', [])
    else:
        explanation = result
        quiz = tutor.generate_quiz()
    
    return jsonify({
        "topic": topic,
        "explanation": explanation,
        "quiz": quiz
    })


@app.route('/api/generate-quiz/<topic>', methods=['GET'])
def generate_quiz_endpoint(topic):
    """Generate a fresh quiz for a topic using the rule-based generator."""
    try:
        from quiz_generator import generate_quiz_for_topic
        from database import save_quiz
        
        # Force regeneration by generating new questions
        from database import get_content
        content = get_content(topic)
        
        if content:
            from quiz_generator import generate_quiz_from_content
            questions = generate_quiz_from_content(topic, content)
            if questions:
                save_quiz(topic, questions)
                return jsonify({"topic": topic, "quiz": questions})
        
        # Fallback
        quiz = generate_quiz_for_topic(topic)
        return jsonify({"topic": topic, "quiz": quiz})
    except Exception as e:
        return jsonify({"error": str(e), "quiz": []}), 500


@app.route('/api/db-status', methods=['GET'])
def db_status():
    """Check how many topics have scraped content."""
    try:
        from database import get_connection
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) as count FROM content')
        content_count = cursor.fetchone()['count']
        cursor.execute('SELECT COUNT(*) as count FROM quizzes')
        quiz_count = cursor.fetchone()['count']
        conn.close()
        return jsonify({
            "content_topics": content_count,
            "cached_quizzes": quiz_count,
            "status": "ready" if content_count > 0 else "empty"
        })
    except Exception as e:
        return jsonify({"error": str(e), "status": "unavailable"})


if __name__ == '__main__':
    app.run(debug=True, port=5000)
