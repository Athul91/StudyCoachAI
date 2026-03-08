"""
Rule-based quiz generator.
Generates multiple-choice questions from scraped content using NLP patterns.
No external AI service needed — runs 100% locally.
"""
import re
import random
import json


def extract_key_terms(text):
    """Extract potential key terms from text (capitalized phrases, formulas, etc.)."""
    terms = []
    
    # Find capitalized multi-word phrases (e.g., "Newton's Laws", "Linear Function")
    caps = re.findall(r'[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*(?:\'s)?', text)
    terms.extend([t for t in caps if len(t) > 3])
    
    # Find terms with equals signs (formulas)
    formulas = re.findall(r'[A-Za-z]\s*=\s*[A-Za-z0-9\s\+\-\*\/\^]+', text)
    terms.extend(formulas)
    
    return list(set(terms))


def extract_definitions(text):
    """Extract definition-like sentences: 'X is Y' patterns."""
    definitions = []
    
    # Pattern: "X is a/an/the Y" or "X refers to Y" or "X describes Y"
    patterns = [
        r'([A-Z][^.]*?)\s+is\s+(?:a|an|the)\s+([^.]+\.)',
        r'([A-Z][^.]*?)\s+refers?\s+to\s+([^.]+\.)',
        r'([A-Z][^.]*?)\s+describes?\s+([^.]+\.)',
        r'([A-Z][^.]*?)\s+represents?\s+([^.]+\.)',
        r'([A-Z][^.]*?)\s+measures?\s+([^.]+\.)',
        r'([A-Z][^.]*?)\s+is\s+defined\s+as\s+([^.]+\.)',
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text)
        for term, definition in matches:
            term = term.strip()
            definition = definition.strip()
            if 5 < len(term) < 100 and 10 < len(definition) < 300:
                definitions.append({
                    'term': term,
                    'definition': definition
                })
    
    return definitions


def generate_definition_question(definition, all_definitions, topic):
    """Generate a 'What is X?' MCQ from a definition."""
    term = definition['term']
    correct_def = definition['definition']
    
    # Truncate if too long
    if len(correct_def) > 120:
        correct_def = correct_def[:120].rsplit(' ', 1)[0] + '...'
    
    # Generate wrong answers from other definitions or generic distractors
    wrong_answers = []
    
    for other in all_definitions:
        if other['term'] != term:
            wrong = other['definition']
            if len(wrong) > 120:
                wrong = wrong[:120].rsplit(' ', 1)[0] + '...'
            wrong_answers.append(wrong)
            if len(wrong_answers) >= 5:
                break
    
    # Add generic distractors if needed
    generic_distractors = [
        f"A method for calculating the inverse of {topic}.",
        f"A measurement unit used in advanced {topic} calculations.",
        f"A theorem that contradicts the basic principles of {topic}.",
        f"An outdated concept no longer used in modern {topic}.",
        f"A graphical representation of unrelated data points.",
        f"A property that only applies in theoretical scenarios.",
    ]
    
    while len(wrong_answers) < 3:
        distractor = random.choice(generic_distractors)
        if distractor not in wrong_answers:
            wrong_answers.append(distractor)
    
    random.shuffle(wrong_answers)
    wrong_answers = wrong_answers[:3]
    
    # Build options
    options = wrong_answers[:3]
    correct_idx = random.randint(0, 3)
    options.insert(correct_idx, correct_def)
    
    return {
        "question": f"Which of the following best describes {term}?",
        "options": options,
        "correct": correct_idx,
        "explanation": f"{term} — {correct_def}"
    }


def generate_fill_blank_question(sentence, topic):
    """Turn a key sentence into a fill-in-the-blank MCQ."""
    # Find a key term in the sentence to blank out
    words = sentence.split()
    if len(words) < 5:
        return None
    
    # Find important words (longer words, not common)
    stop_words = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'of', 'in', 'to', 'for',
                  'and', 'or', 'but', 'it', 'its', 'this', 'that', 'by', 'on', 'at', 'as',
                  'with', 'from', 'be', 'has', 'have', 'had', 'can', 'will', 'which', 'not'}
    
    important_words = [w for w in words if len(w) > 3 and w.lower().strip('.,;:()') not in stop_words]
    
    if not important_words:
        return None
    
    target = random.choice(important_words[:5])  # Pick from first few important words
    clean_target = target.strip('.,;:()')
    
    if len(clean_target) < 3:
        return None
    
    # Create blanked sentence
    blanked = sentence.replace(clean_target, '_____', 1)
    
    if blanked == sentence:
        return None
    
    # Generate wrong options
    distractors = _get_distractors_for_word(clean_target, topic)
    
    if len(distractors) < 3:
        return None
    
    options = distractors[:3]
    correct_idx = random.randint(0, 3)
    options.insert(correct_idx, clean_target)
    
    # Truncate the blanked sentence if too long
    if len(blanked) > 200:
        blanked = blanked[:200] + '...'
    
    return {
        "question": f"Fill in the blank: {blanked}",
        "options": options,
        "correct": correct_idx,
        "explanation": f"The correct answer is '{clean_target}'."
    }


def _get_distractors_for_word(word, topic):
    """Generate plausible wrong answers for a fill-in-the-blank."""
    # Domain-specific distractor pools
    math_terms = ['derivative', 'integral', 'function', 'equation', 'variable', 'constant',
                  'polynomial', 'coefficient', 'exponent', 'matrix', 'vector', 'slope',
                  'intercept', 'asymptote', 'domain', 'range', 'limit', 'series', 'sequence']
    
    physics_terms = ['velocity', 'acceleration', 'momentum', 'force', 'energy', 'mass',
                     'charge', 'current', 'voltage', 'resistance', 'wavelength', 'frequency',
                     'amplitude', 'pressure', 'temperature', 'entropy', 'gravity', 'inertia']
    
    python_terms = ['variable', 'function', 'class', 'object', 'method', 'attribute',
                    'loop', 'iterator', 'string', 'integer', 'boolean', 'list',
                    'dictionary', 'tuple', 'module', 'import', 'exception', 'constructor']
    
    topic_lower = topic.lower()
    
    if any(t in topic_lower for t in ['math', 'equation', 'function', 'calculus', 'polynomial', 
                                       'linear', 'limit', 'derivative', 'integration']):
        pool = math_terms
    elif any(t in topic_lower for t in ['physics', 'motion', 'newton', 'thermo', 'electric', 
                                         'optics', 'vector', 'unit', 'measurement']):
        pool = physics_terms
    elif any(t in topic_lower for t in ['python', 'variable', 'loop', 'class', 'function']):
        pool = python_terms
    else:
        pool = math_terms + physics_terms + python_terms
    
    # Remove the correct answer and similar words
    distractors = [t for t in pool if t.lower() != word.lower() and t.lower() not in word.lower()]
    random.shuffle(distractors)
    return distractors[:5]


def generate_true_false_question(concept, topic):
    """Generate a True/False style MCQ from a concept statement."""
    # Modify the concept to create a wrong version
    modifications = [
        ("increases", "decreases"),
        ("decreases", "increases"),
        ("positive", "negative"),
        ("negative", "positive"),
        ("greater", "less"),
        ("less", "greater"),
        ("equal", "unequal"),
        ("always", "never"),
        ("never", "always"),
        ("can", "cannot"),
        ("first", "last"),
        ("maximum", "minimum"),
        ("minimum", "maximum"),
    ]
    
    wrong_concept = concept
    modified = False
    for orig, replacement in modifications:
        if orig in concept.lower():
            # Case-insensitive replacement
            pattern = re.compile(re.escape(orig), re.IGNORECASE)
            wrong_concept = pattern.sub(replacement, concept, count=1)
            modified = True
            break
    
    if not modified:
        return None
    
    # Randomly decide if the correct statement is the original or modified
    if random.random() > 0.5:
        # Original is correct (True)
        options = [
            concept[:150],
            wrong_concept[:150],
            f"This statement does not apply to {topic}.",
            f"None of the above is correct."
        ]
        correct_idx = 0
    else:
        # Modified is the question, original is the answer
        options = [
            wrong_concept[:150],
            concept[:150],
            f"Both statements are equally valid.",
            f"Neither statement is correct."
        ]
        correct_idx = 1
    
    return {
        "question": f"Which of the following statements about {topic} is correct?",
        "options": options,
        "correct": correct_idx,
        "explanation": f"The correct statement is: {concept[:200]}"
    }


def generate_concept_question(concepts, topic):
    """Generate a question about which concept belongs to a topic."""
    if len(concepts) < 2:
        return None
    
    correct_concept = random.choice(concepts)
    
    # Truncate
    if len(correct_concept) > 100:
        correct_concept = correct_concept[:100] + '...'
    
    wrong_concepts = [
        f"The study of celestial bodies and their orbits",
        f"Chemical bonding and molecular structure",
        f"DNA replication and genetic inheritance",
        f"Historical analysis of ancient civilizations",
        f"Musical theory and harmonic progression",
        f"Geological formation of sedimentary rocks",
        f"Botanical classification of flowering plants",
        f"Principles of architectural design",
    ]
    random.shuffle(wrong_concepts)
    
    options = wrong_concepts[:3]
    correct_idx = random.randint(0, 3)
    options.insert(correct_idx, correct_concept)
    
    return {
        "question": f"Which of the following is a key concept in {topic}?",
        "options": options,
        "correct": correct_idx,
        "explanation": f"'{correct_concept}' is a key concept in {topic}."
    }


def generate_quiz_from_content(topic, content_data, num_questions=10):
    """
    Generate a quiz from scraped content using rule-based NLP.
    
    Args:
        topic: Topic name string
        content_data: Dict with 'introduction', 'deep_dive', 'concepts', 'example'
        num_questions: Target number of questions
    
    Returns:
        List of question dicts with: question, options, correct, explanation
    """
    questions = []
    
    # Combine all text for analysis
    all_text = content_data.get('introduction', '')
    deep_dive = content_data.get('deep_dive', [])
    if isinstance(deep_dive, list):
        all_text += ' ' + ' '.join(deep_dive)
    
    concepts = content_data.get('concepts', [])
    if isinstance(concepts, list):
        all_text += ' ' + ' '.join(concepts)
    
    # 1. Generate definition-based questions
    definitions = extract_definitions(all_text)
    for defn in definitions[:4]:
        q = generate_definition_question(defn, definitions, topic)
        if q:
            questions.append(q)
    
    # 2. Generate fill-in-the-blank questions from key sentences
    sentences = re.split(r'(?<=[.!?])\s+', all_text)
    good_sentences = [s for s in sentences if 30 < len(s) < 250]
    random.shuffle(good_sentences)
    
    for sentence in good_sentences[:5]:
        q = generate_fill_blank_question(sentence, topic)
        if q and len(questions) < num_questions:
            questions.append(q)
    
    # 3. Generate true/false style questions from concepts
    if isinstance(concepts, list):
        for concept in concepts[:4]:
            q = generate_true_false_question(concept, topic)
            if q and len(questions) < num_questions:
                questions.append(q)
    
    # 4. Generate concept identification questions
    if isinstance(concepts, list) and len(concepts) >= 2:
        for _ in range(3):
            q = generate_concept_question(concepts, topic)
            if q and len(questions) < num_questions:
                questions.append(q)
    
    # Shuffle and trim to target
    random.shuffle(questions)
    questions = questions[:num_questions]
    
    # Number the questions
    for i, q in enumerate(questions):
        q['question_number'] = i + 1
    
    return questions


def generate_quiz_for_topic(topic):
    """
    Main entry point: Load content from DB and generate quiz.
    Falls back to hardcoded quiz_data if no content available.
    """
    from database import get_content, get_quiz, save_quiz
    
    # Check cache first
    cached = get_quiz(topic)
    if cached and len(cached) >= 5:
        return cached
    
    # Get scraped content from DB
    content_data = get_content(topic)
    
    if content_data:
        questions = generate_quiz_from_content(topic, content_data)
        
        if questions and len(questions) >= 3:
            # Cache the generated quiz
            save_quiz(topic, questions)
            return questions
    
    # Fallback to hardcoded data
    try:
        from quiz_data import get_quiz_data
        hardcoded = get_quiz_data()
        for key, data in hardcoded.items():
            if key.lower() in topic.lower() or topic.lower() in key.lower():
                return data
    except ImportError:
        pass
    
    return []
