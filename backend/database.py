"""
SQLite database for storing scraped educational content and generated quizzes.
"""
import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'studycoach.db')


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS content (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            topic TEXT NOT NULL UNIQUE,
            introduction TEXT,
            deep_dive TEXT,
            concepts TEXT,
            example TEXT,
            source_url TEXT,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS quizzes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT NOT NULL,
            questions TEXT NOT NULL,
            generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()


def save_content(subject, topic, introduction, deep_dive, concepts, example, source_url=''):
    """Save or update scraped content for a topic."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT OR REPLACE INTO content (subject, topic, introduction, deep_dive, concepts, example, source_url)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        subject,
        topic,
        introduction,
        json.dumps(deep_dive) if isinstance(deep_dive, list) else deep_dive,
        json.dumps(concepts) if isinstance(concepts, list) else concepts,
        json.dumps(example) if isinstance(example, (dict, list)) else example,
        source_url
    ))
    
    conn.commit()
    conn.close()


def get_content(topic):
    """Retrieve content for a topic. Returns dict or None."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM content WHERE LOWER(topic) = LOWER(?)', (topic,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return None
    
    return {
        'subject': row['subject'],
        'topic': row['topic'],
        'introduction': row['introduction'],
        'deep_dive': json.loads(row['deep_dive']) if row['deep_dive'] else [],
        'concepts': json.loads(row['concepts']) if row['concepts'] else [],
        'example': json.loads(row['example']) if row['example'] else '',
        'source_url': row['source_url']
    }


def get_all_content_for_subject(subject):
    """Get all topics for a subject."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT topic FROM content WHERE LOWER(subject) = LOWER(?)', (subject,))
    rows = cursor.fetchall()
    conn.close()
    return [row['topic'] for row in rows]


def save_quiz(topic, questions):
    """Save generated quiz questions for a topic."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Delete old quiz for this topic first
    cursor.execute('DELETE FROM quizzes WHERE LOWER(topic) = LOWER(?)', (topic,))
    
    cursor.execute('''
        INSERT INTO quizzes (topic, questions) VALUES (?, ?)
    ''', (topic, json.dumps(questions)))
    
    conn.commit()
    conn.close()


def get_quiz(topic):
    """Retrieve cached quiz for a topic. Returns list or None."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT questions FROM quizzes WHERE LOWER(topic) = LOWER(?) ORDER BY generated_at DESC LIMIT 1', (topic,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return None
    
    return json.loads(row['questions'])
