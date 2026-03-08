/* ============================================================
   Math Notation Converter — post-processes DOM to fix unicode
   math symbols and render them as proper notation
   ============================================================ */
function convertMathNotation(container) {
    if (!container) return;
    
    // Walk all text nodes inside the container
    const walker = document.createTreeWalker(
        container, NodeFilter.SHOW_TEXT, null, false
    );
    
    const textNodes = [];
    let node;
    while (node = walker.nextNode()) {
        // Skip code/pre blocks
        if (node.parentElement && ['PRE', 'CODE'].includes(node.parentElement.tagName)) continue;
        textNodes.push(node);
    }
    
    textNodes.forEach(textNode => {
        let text = textNode.textContent;
        let changed = false;
        
        // Unicode superscripts → HTML <sup>
        const supMap = {'⁰':'0','¹':'1','²':'2','³':'3','⁴':'4','⁵':'5','⁶':'6','⁷':'7','⁸':'8','⁹':'9','ⁿ':'n'};
        const supChars = Object.keys(supMap);
        if (supChars.some(c => text.includes(c))) {
            // Group consecutive superscript chars
            let re = new RegExp('[' + supChars.join('').replace(/[-[\]{}()*+?.,\\^$|#\s]/g, '\\$&') + ']+', 'g');
            text = text.replace(re, match => {
                let digits = match.split('').map(c => supMap[c] || c).join('');
                return `<sup class="math-sup">${digits}</sup>`;
            });
            changed = true;
        }
        
        // Unicode subscripts → HTML <sub>
        const subMap = {'₀':'0','₁':'1','₂':'2','₃':'3','₄':'4','₅':'5','₆':'6','₇':'7','₈':'8','₉':'9','ₙ':'n'};
        const subChars = Object.keys(subMap);
        if (subChars.some(c => text.includes(c))) {
            let re = new RegExp('[' + subChars.join('').replace(/[-[\]{}()*+?.,\\^$|#\s]/g, '\\$&') + ']+', 'g');
            text = text.replace(re, match => {
                let digits = match.split('').map(c => subMap[c] || c).join('');
                return `<sub class="math-sub">${digits}</sub>`;
            });
            changed = true;
        }
        
        // Math operators → styled symbols
        const opMap = {
            '×': '×', '÷': '÷', '±': '±', '≤': '≤', '≥': '≥',
            '≠': '≠', '≈': '≈', '∞': '∞', '∑': '∑', '∏': '∏',
            '∫': '∫', '∂': '∂', '∇': '∇', '∆': 'Δ',
            '→': '→', '←': '←', '⇒': '⇒',
            '∈': '∈', '∉': '∉', '⊂': '⊂', '∪': '∪', '∩': '∩',
            '−': '−', '·': '·', 'π': 'π', 'θ': 'θ', 'α': 'α',
            'β': 'β', 'γ': 'γ', 'δ': 'δ', 'ε': 'ε', 'λ': 'λ',
            'μ': 'μ', 'σ': 'σ', 'φ': 'φ', 'ω': 'ω', 'Ω': 'Ω',
            'Δ': 'Δ', 'Σ': 'Σ', 'Θ': 'Θ',
        };
        for (const [sym, html] of Object.entries(opMap)) {
            if (text.includes(sym)) {
                text = text.replaceAll(sym, `<span class="math-sym">${html}</span>`);
                changed = true;
            }
        }
        
        // √ followed by content → √(content)
        text = text.replace(/√\s*(\w+)/g, '<span class="math-sym">√</span><span class="math-radical">$1</span>');
        
        // Fraction patterns: "word / word" (with spaces around slash) → styled fraction
        // Only match when slash has spaces around it and words are 2+ chars (avoids breaking text)
        text = text.replace(/(?<=^|\s)([A-Za-z0-9]{2,})\s+\/\s+([A-Za-z0-9]{2,})(?=\s|$|[.,;:])/g, (match, num, den) => {
            // Don't convert file paths or URLs
            if (match.includes('http') || match.includes('www') || match.includes('.com')) return match;
            return `<span class="math-frac"><span class="math-num">${num}</span><span class="math-den">${den}</span></span>`;
        });
        if (text !== textNode.textContent) changed = true;
        
        if (changed) {
            const span = document.createElement('span');
            span.innerHTML = text;
            textNode.parentNode.replaceChild(span, textNode);
        }
    });
    
    // Also trigger MathJax if available (for \( \) delimited content)
    if (window.typesetMath) window.typesetMath();
}

const api = {
    getSubjects: async () => {
        const res = await fetch('/api/subjects');
        return res.json();
    },
    getTopics: async (subject) => {
        const res = await fetch(`/api/topics/${subject}`);
        return res.json();
    },
    teach: async (topic) => {
        const res = await fetch('/api/teach', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ topic })
        });
        return res.json();
    },
    generateFreshQuiz: async (topic) => {
        const res = await fetch(`/api/generate-quiz/${encodeURIComponent(topic)}`);
        return res.json();
    }
};

function showSection(id) {
    document.querySelectorAll('section').forEach(s => {
        s.classList.remove('active-section');
        s.classList.add('hidden-section');
        s.style.display = ''; // Clear inline styles that might override classes
    });

    document.getElementById(`${id}-section`).classList.remove('hidden-section');
    document.getElementById(`${id}-section`).classList.add('active-section');

    document.querySelectorAll('.nav-links li').forEach(l => l.classList.remove('active'));
    if (id === 'home') document.querySelector('.nav-links li:nth-child(1)').classList.add('active');
    if (id === 'subjects' || id === 'topics') document.querySelector('.nav-links li:nth-child(2)').classList.add('active');
    if (id === 'progress') document.querySelector('.nav-links li:nth-child(3)').classList.add('active');

    if (id === 'home' && typeof loadRecentTopics === 'function') {
        loadRecentTopics();
    }
    
    if (id === 'progress' && typeof renderProgressDashboard === 'function') {
        // Force layout reflow so browser processes display:none → display:block
        const sec = document.getElementById('progress-section');
        sec.offsetHeight; // triggers reflow
        // Wait for fade-in animation to expose canvas before Chart.js measures it
        setTimeout(() => renderProgressDashboard(), 300);
    }
}

// Load and render recent topics list
function loadRecentTopics() {
    let recentTopics = [];
    try {
        recentTopics = JSON.parse(localStorage.getItem('recentTopics') || '[]');
    } catch (e) {
        recentTopics = [];
    }

    const wrapper = document.getElementById('recent-topics-wrapper');
    const list = document.getElementById('recent-list');

    if (recentTopics.length > 0) {
        list.innerHTML = '';
        recentTopics.forEach(topic => {
            const item = document.createElement('div');
            item.className = 'glass-card';
            item.style.padding = '10px 15px';
            item.style.cursor = 'pointer';
            item.style.display = 'flex';
            item.style.justifyContent = 'space-between';
            item.style.alignItems = 'center';
            item.style.background = 'rgba(255, 255, 255, 0.05)';

            item.innerHTML = `
                <span style="color: #fff; font-weight: 500;">${topic}</span>
                <span style="color: var(--primary-color);font-size: 0.9rem;">Continue &rarr;</span>
            `;
            item.onclick = () => startLearning(topic);
            list.appendChild(item);
        });
        wrapper.style.display = 'block';
    } else {
        wrapper.style.display = 'none';
    }
}

// Initialize on load
document.addEventListener('DOMContentLoaded', () => {
    loadRecentTopics();
    // Default show home
    showSection('home');
});

async function loadSubjects() {

    // Already static in HTML for now, but could be dynamic
    // const subjects = await api.getSubjects();
    showSection('subjects');
}

async function loadTopicsForSubject(subject) {
    document.getElementById('selected-subject-title').innerText = subject.charAt(0).toUpperCase() + subject.slice(1) + " Topics";

    const container = document.getElementById('topic-list-container');
    container.innerHTML = '<p>Loading topics...</p>';
    showSection('topics');

    try {
        const units = await api.getTopics(subject);
        container.innerHTML = '';

        if (units.length === 0) {
            container.innerHTML = '<p>No topics found.</p>';
            return;
        }

        units.forEach(unit => {
            const card = document.createElement('div');
            card.className = 'glass-card full-width'; // Use card style

            let topicsHtml = '<ul style="margin-top: 10px; margin-left: 20px;">';
            unit.topics.forEach(t => {
                topicsHtml += `<li style="margin-bottom: 5px; color: #ccc;">${t}</li>`;
            });
            topicsHtml += '</ul>';

            card.innerHTML = `
                <h3 style="color: #a0a0ff;">${unit.title}</h3>
                ${topicsHtml}
            `;

            // Add click handlers to list items
            const listItems = card.querySelectorAll('li');
            listItems.forEach(li => {
                li.style.cursor = 'pointer';
                li.style.textDecoration = 'underline';
                li.onclick = () => startLearning(li.innerText);
            });

            container.appendChild(card);
        });
    } catch (e) {
        console.error(e);
        container.innerHTML = '<p>Error loading topics.</p>';
    }
}

// Global variable to store current quiz data
let currentQuizData = [];
let currentTopicName = '';

async function startLearning(topic) {
    currentTopicName = topic;
    // Hide all sections
    document.querySelectorAll('section').forEach(el => {
        el.classList.remove('active-section');
        el.classList.add('hidden-section');
        // fallback if styles were set directly
        el.style.display = '';
    });

    // Show learning section
    const learningSec = document.getElementById('learning-section');
    learningSec.classList.remove('hidden-section');
    learningSec.classList.add('active-section');
    learningSec.style.display = 'block';

    // Reset state
    document.getElementById('learning-topic-title').innerText = topic;
    document.getElementById('learning-content').innerHTML = '<div class="loading-spinner"></div>';
    document.getElementById('quiz-container').innerHTML = ''; // Clear previous quiz
    currentQuizData = []; // Clear data

    // Save as recent (manage array of 3)
    let recentTopics = [];
    try {
        recentTopics = JSON.parse(localStorage.getItem('recentTopics') || '[]');
    } catch (e) {
        recentTopics = [];
    }

    // Remove if exists (to move to top)
    recentTopics = recentTopics.filter(t => t !== topic);

    // Add to top
    recentTopics.unshift(topic);

    // Keep max 3
    if (recentTopics.length > 3) {
        recentTopics = recentTopics.slice(0, 3);
    }

    localStorage.setItem('recentTopics', JSON.stringify(recentTopics));

    try {
        const data = await api.teach(topic);
        document.getElementById('learning-content').innerHTML = data.explanation;

        // Convert unicode math symbols to proper rendered notation
        convertMathNotation(document.getElementById('learning-content'));

        // Store quiz data for later use
        currentQuizData = data.quiz || [];

        // Show Take Quiz Button
        document.getElementById('take-quiz-btn-container').innerHTML = `
            <button class="btn-primary" onclick="showQuiz()">Take Quiz</button>
        `;

    } catch (e) {
        document.getElementById('learning-content').innerText = "Error generating content.";
        console.error(e);
    }
}

function showQuiz() {
    // Hide all sections
    document.querySelectorAll('section').forEach(el => {
        el.classList.remove('active-section');
        el.classList.add('hidden-section');
        el.style.display = '';
    });

    // Show quiz section
    const quizSec = document.getElementById('quiz-section');
    quizSec.classList.remove('hidden-section');
    quizSec.classList.add('active-section');
    quizSec.style.display = 'block';

    renderQuiz();
}

async function regenerateQuiz() {
    if (!currentTopicName) return;

    const quizContainer = document.getElementById('quiz-container');
    quizContainer.innerHTML = `
        <div style="text-align: center; padding: 3rem;">
            <div class="loading-spinner"></div>
            <p style="color: var(--text-muted); margin-top: 1rem;">🤖 Generating fresh quiz questions...</p>
        </div>
    `;

    try {
        const data = await api.generateFreshQuiz(currentTopicName);
        if (data.quiz && data.quiz.length > 0) {
            currentQuizData = data.quiz;
            renderQuiz();
        } else {
            quizContainer.innerHTML = '<p>Could not generate new questions. Try again later.</p>';
        }
    } catch (e) {
        console.error(e);
        quizContainer.innerHTML = '<p>Error generating quiz. Please try again.</p>';
    }
}

function backToLesson() {
    // Hide all sections
    document.querySelectorAll('section').forEach(el => {
        el.classList.remove('active-section');
        el.classList.add('hidden-section');
        el.style.display = '';
    });

    // Show learning section
    const learningSec = document.getElementById('learning-section');
    learningSec.classList.remove('hidden-section');
    learningSec.classList.add('active-section');
    learningSec.style.display = 'block';
}

function renderQuiz() {
    const quizContainer = document.getElementById('quiz-container');
    quizContainer.innerHTML = '';

    if (currentQuizData && currentQuizData.length > 0) {
        // Add regenerate button at top
        quizContainer.innerHTML += `
            <div style="text-align: right; margin-bottom: 1rem;">
                <button onclick="regenerateQuiz()" class="btn-secondary" style="padding: 0.5rem 1.5rem; font-size: 0.9rem;">🔄 New Questions</button>
            </div>
        `;

        currentQuizData.forEach((q, index) => {
            const questionId = `q${index}`;
            let optionsHtml = '';
            q.options.forEach((opt, optIndex) => {
                optionsHtml += `
                    <label class="quiz-option-label">
                        <input type="radio" name="${questionId}" value="${optIndex}" style="accent-color: #6c5ce7;">
                        <span>${opt}</span>
                    </label>
                `;
            });

            quizContainer.innerHTML += `
                <div class="quiz-question-card" id="card_${questionId}">
                    <div class="quiz-question-number">Question ${index + 1} of ${currentQuizData.length}</div>
                    <p style="font-weight: 600; color: #fff; margin-bottom: 0.8rem; font-size: 1.05rem;">${q.question}</p>
                    <div id="form_${questionId}">
                        ${optionsHtml}
                    </div>
                    <div id="warning_${questionId}" style="color: #ff7675; font-size: 0.85rem; margin-top: 0.5rem; display: none;">⚠️ Please select an answer</div>
                </div>
            `;
        });

        // Single submit button at the end
        quizContainer.innerHTML += `
            <button class="submit-quiz-btn" onclick="submitQuiz()">
                ✨ Submit Quiz
            </button>
        `;
    } else {
        quizContainer.innerHTML = '<p>No quiz available for this topic.</p>';
    }
}

function submitQuiz() {
    let allAnswered = true;
    const results = [];

    // Check all questions answered
    currentQuizData.forEach((q, index) => {
        const questionId = `q${index}`;
        const selected = document.querySelector(`input[name="${questionId}"]:checked`);
        const warning = document.getElementById(`warning_${questionId}`);
        const card = document.getElementById(`card_${questionId}`);
        
        if (!selected) {
            allAnswered = false;
            if (warning) warning.style.display = 'block';
            if (card) {
                card.style.borderColor = 'rgba(255, 118, 117, 0.5)';
                card.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
        } else {
            if (warning) warning.style.display = 'none';
            if (card) card.style.borderColor = '';
            const selectedValue = parseInt(selected.value);
            const isCorrect = selectedValue === q.correct;
            results.push({
                question: q.question,
                selectedIndex: selectedValue,
                selectedAnswer: q.options[selectedValue],
                correctIndex: q.correct,
                correctAnswer: q.options[q.correct],
                isCorrect: isCorrect,
                explanation: q.explanation || ''
            });
        }
    });

    if (!allAnswered) return;

    // Track all results
    const correctCount = results.filter(r => r.isCorrect).length;
    let history = getQuizHistory();
    const entry = {
        topic: currentTopicName,
        correct: correctCount,
        total: results.length,
        date: getTodayStr(),
        timestamp: Date.now()
    };
    
    // Find existing entry for this topic today or add new
    const existingIdx = history.findIndex(h => h.topic === currentTopicName && h.date === getTodayStr());
    if (existingIdx >= 0) {
        history[existingIdx].correct += correctCount;
        history[existingIdx].total += results.length;
        history[existingIdx].timestamp = Date.now();
    } else {
        history.unshift(entry);
    }
    
    // Track streak
    let streak = parseInt(localStorage.getItem('quizStreak') || '0');
    let bestStreak = parseInt(localStorage.getItem('quizBestStreak') || '0');
    results.forEach(r => {
        if (r.isCorrect) {
            streak++;
            if (streak > bestStreak) { bestStreak = streak; }
        } else {
            streak = 0;
        }
    });
    localStorage.setItem('quizStreak', streak.toString());
    localStorage.setItem('quizBestStreak', bestStreak.toString());
    
    if (history.length > 50) history = history.slice(0, 50);
    localStorage.setItem('quizHistory', JSON.stringify(history));

    // Show results page
    showQuizResults(results);
}

function showQuizResults(results) {
    // Hide all, show results
    document.querySelectorAll('section').forEach(el => {
        el.classList.remove('active-section');
        el.classList.add('hidden-section');
        el.style.display = '';
    });

    const resultsSec = document.getElementById('quiz-results-section');
    resultsSec.classList.remove('hidden-section');
    resultsSec.classList.add('active-section');
    resultsSec.style.display = 'block';

    const correct = results.filter(r => r.isCorrect).length;
    const total = results.length;
    const pct = Math.round((correct / total) * 100);

    // Set header based on score
    const emoji = document.getElementById('results-emoji');
    const title = document.getElementById('results-title');
    const subtitle = document.getElementById('results-subtitle');

    if (pct >= 80) {
        emoji.textContent = '🎉';
        title.textContent = 'Outstanding!';
        subtitle.textContent = `You nailed it! ${correct} out of ${total} correct.`;
    } else if (pct >= 60) {
        emoji.textContent = '👏';
        title.textContent = 'Good Job!';
        subtitle.textContent = `Solid performance! ${correct} out of ${total} correct.`;
    } else if (pct >= 40) {
        emoji.textContent = '💪';
        title.textContent = 'Keep Going!';
        subtitle.textContent = `You got ${correct} out of ${total}. Keep practicing!`;
    } else {
        emoji.textContent = '📚';
        title.textContent = 'Time to Study!';
        subtitle.textContent = `${correct} out of ${total} correct. Review the material and try again!`;
    }

    // Animated score ring
    const scoreCircle = document.getElementById('score-circle');
    const scoreText = document.getElementById('score-text');
    const circumference = 2 * Math.PI * 52; // r=52
    const offset = circumference - (pct / 100) * circumference;
    
    // Add SVG gradient definition
    const svg = scoreCircle.closest('svg');
    let defs = svg.querySelector('defs');
    if (!defs) {
        defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
        const gradient = document.createElementNS('http://www.w3.org/2000/svg', 'linearGradient');
        gradient.setAttribute('id', 'scoreGradient');
        gradient.setAttribute('x1', '0%'); gradient.setAttribute('y1', '0%');
        gradient.setAttribute('x2', '100%'); gradient.setAttribute('y2', '100%');
        const stop1 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
        stop1.setAttribute('offset', '0%'); stop1.setAttribute('stop-color', '#55efc4');
        const stop2 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
        stop2.setAttribute('offset', '100%'); stop2.setAttribute('stop-color', '#6c5ce7');
        gradient.appendChild(stop1);
        gradient.appendChild(stop2);
        defs.appendChild(gradient);
        svg.prepend(defs);
    }
    
    // Reset circle to empty
    scoreCircle.classList.remove('animate');
    scoreCircle.style.strokeDashoffset = circumference;
    scoreText.textContent = '0%';
    
    // Use CSS animation to draw the circle
    requestAnimationFrame(() => {
        // Set the target dashoffset as the animation endpoint via a dynamic style
        const styleTag = document.getElementById('dynamic-circle-anim') || document.createElement('style');
        styleTag.id = 'dynamic-circle-anim';
        styleTag.textContent = `
            @keyframes drawCircle {
                from { stroke-dashoffset: ${circumference}; }
                to { stroke-dashoffset: ${offset}; }
            }
        `;
        if (!styleTag.parentNode) document.head.appendChild(styleTag);
        
        requestAnimationFrame(() => {
            scoreCircle.classList.add('animate');
            scoreCircle.style.strokeDashoffset = offset;
            
            // Animate percentage counter
            let current = 0;
            const duration = 1800; // match CSS animation
            const startTime = performance.now();
            
            function updateCounter(now) {
                const elapsed = now - startTime;
                const progress = Math.min(elapsed / duration, 1);
                const eased = 1 - Math.pow(1 - progress, 3);
                current = Math.round(pct * eased);
                scoreText.textContent = current + '%';
                if (progress < 1) requestAnimationFrame(updateCounter);
            }
            requestAnimationFrame(updateCounter);
        });
    });

    // Build result cards with staggered animation
    const cardsContainer = document.getElementById('results-cards-container');
    cardsContainer.innerHTML = '';

    results.forEach((r, idx) => {
        const cardClass = r.isCorrect ? 'correct' : 'incorrect';
        const icon = r.isCorrect ? '✅' : '❌';
        const statusText = r.isCorrect ? 'Correct' : 'Incorrect';
        const badgeClass = r.isCorrect ? 'correct-badge' : 'incorrect-badge';
        
        let answerDetails = '';
        if (r.isCorrect) {
            answerDetails = `
                <div class="answer-row">
                    <span class="answer-badge correct-badge">Your Answer</span>
                    <span style="color: #55efc4;">${r.selectedAnswer}</span>
                </div>
            `;
        } else {
            answerDetails = `
                <div class="answer-row">
                    <span class="answer-badge incorrect-badge">Your Answer</span>
                    <span style="color: #ff7675; text-decoration: line-through;">${r.selectedAnswer}</span>
                </div>
                <div class="answer-row">
                    <span class="answer-badge correct-badge">Correct</span>
                    <span style="color: #55efc4;">${r.correctAnswer}</span>
                </div>
            `;
        }
        
        const card = document.createElement('div');
        card.className = `result-card ${cardClass}`;
        card.style.animationDelay = `${idx * 0.15}s`;
        card.innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                <div class="question-text">${icon} Q${idx + 1}: ${r.question}</div>
                <span class="answer-badge ${badgeClass}">${statusText}</span>
            </div>
            ${answerDetails}
            ${r.explanation ? `<div class="explanation-text">💡 ${r.explanation}</div>` : ''}
        `;
        cardsContainer.appendChild(card);
    });

    // Launch confetti if good score
    if (pct >= 50) {
        launchConfetti();
    }

    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function launchConfetti() {
    const overlay = document.getElementById('celebration-overlay');
    overlay.innerHTML = '';
    
    const colors = ['#55efc4', '#6c5ce7', '#fd79a8', '#fdcb6e', '#00cec9', '#e17055', '#a29bfe'];
    const shapes = ['circle', 'square', 'triangle'];
    
    for (let i = 0; i < 60; i++) {
        const confetti = document.createElement('div');
        confetti.className = 'confetti';
        
        const color = colors[Math.floor(Math.random() * colors.length)];
        const shape = shapes[Math.floor(Math.random() * shapes.length)];
        const size = Math.random() * 10 + 6;
        const left = Math.random() * 100;
        const delay = Math.random() * 1.5;
        const duration = Math.random() * 2 + 2;
        
        confetti.style.left = left + '%';
        confetti.style.top = '-10px';
        confetti.style.width = size + 'px';
        confetti.style.height = size + 'px';
        confetti.style.background = color;
        confetti.style.animationDelay = delay + 's';
        confetti.style.animationDuration = duration + 's';
        
        if (shape === 'circle') {
            confetti.style.borderRadius = '50%';
        } else if (shape === 'triangle') {
            confetti.style.width = '0';
            confetti.style.height = '0';
            confetti.style.background = 'none';
            confetti.style.borderLeft = (size/2) + 'px solid transparent';
            confetti.style.borderRight = (size/2) + 'px solid transparent';
            confetti.style.borderBottom = size + 'px solid ' + color;
        }
        
        overlay.appendChild(confetti);
    }
    
    // Clean up confetti after animation
    setTimeout(() => { overlay.innerHTML = ''; }, 5000);
}

function retakeQuiz() {
    showQuiz();
}

// Keep legacy checkAnswer for backwards compatibility (no longer used with submit flow)
function checkAnswer(questionIndex, correctIndex) {
    // No-op — replaced by submitQuiz()
}

/* ============================================================
   Quiz History Helpers
   ============================================================ */

function getQuizHistory() {
    try {
        return JSON.parse(localStorage.getItem('quizHistory') || '[]');
    } catch (e) {
        return [];
    }
}

function getTodayStr() {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
}

function clearQuizData() {
    localStorage.removeItem('quizHistory');
    localStorage.removeItem('quizStreak');
    localStorage.removeItem('quizBestStreak');
    renderProgressDashboard();
}

/* ============================================================
   Progress Dashboard — animated pie chart + horizontal bar chart
   ============================================================ */
let pieChartInstance = null;
let barChartInstance = null;

function renderProgressDashboard() {
    const history = getQuizHistory();
    
    // Calculate totals
    let totalCorrect = 0;
    let totalQuestions = 0;
    const topicScores = {};
    
    history.forEach(h => {
        totalCorrect += h.correct;
        totalQuestions += h.total;
        
        if (!topicScores[h.topic]) {
            topicScores[h.topic] = { correct: 0, total: 0 };
        }
        topicScores[h.topic].correct += h.correct;
        topicScores[h.topic].total += h.total;
    });
    
    const totalIncorrect = totalQuestions - totalCorrect;
    const accuracy = totalQuestions > 0 ? Math.round((totalCorrect / totalQuestions) * 100) : 0;
    const bestStreak = parseInt(localStorage.getItem('quizBestStreak') || '0');
    
    // Update stat boxes with counter animation
    animateCounter('stat-total-quizzes', history.length);
    animateCounter('stat-correct', totalCorrect);
    document.getElementById('stat-accuracy').textContent = accuracy + '%';
    animateCounter('stat-streak', bestStreak);
    
    // Update pie center label
    document.getElementById('pie-center-label').textContent = accuracy + '%';
    
    // --- Animated Doughnut Pie Chart ---
    // Reset canvas to force fresh Chart.js animation every time
    if (pieChartInstance) { pieChartInstance.destroy(); pieChartInstance = null; }
    const oldPie = document.getElementById('pieChart');
    const newPie = document.createElement('canvas');
    newPie.id = 'pieChart';
    oldPie.parentNode.replaceChild(newPie, oldPie);
    const pieCtx = newPie;
    
    if (totalQuestions > 0) {
        pieChartInstance = new Chart(pieCtx, {
            type: 'doughnut',
            data: {
                labels: ['Correct', 'Incorrect'],
                datasets: [{
                    data: [totalCorrect, totalIncorrect],
                    backgroundColor: [
                        'rgba(85, 239, 196, 0.8)',
                        'rgba(255, 118, 117, 0.8)'
                    ],
                    borderColor: [
                        'rgba(85, 239, 196, 1)',
                        'rgba(255, 118, 117, 1)'
                    ],
                    borderWidth: 2,
                    hoverBorderWidth: 4,
                    hoverOffset: 8
                }]
            },
            options: {
                responsive: true,
                cutout: '65%',
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: 'rgba(20, 20, 40, 0.9)',
                        titleColor: '#fff',
                        bodyColor: '#ccc',
                        borderColor: 'rgba(108, 92, 231, 0.5)',
                        borderWidth: 1,
                        padding: 12,
                        displayColors: true
                    }
                },
                animation: {
                    animateRotate: true,
                    animateScale: true,
                    duration: 1800,
                    easing: 'easeOutQuart'
                }
            }
        });
        
        // Custom legend
        document.getElementById('pie-legend').innerHTML = `
            <span><div class="legend-dot" style="background: rgba(85, 239, 196, 0.8);"></div> Correct (${totalCorrect})</span>
            <span><div class="legend-dot" style="background: rgba(255, 118, 117, 0.8);"></div> Incorrect (${totalIncorrect})</span>
        `;
    } else {
        // Empty state pie
        pieChartInstance = new Chart(pieCtx, {
            type: 'doughnut',
            data: {
                labels: ['No Data'],
                datasets: [{
                    data: [1],
                    backgroundColor: ['rgba(255,255,255,0.05)'],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                cutout: '65%',
                plugins: { legend: { display: false }, tooltip: { enabled: false } }
            }
        });
        document.getElementById('pie-legend').innerHTML = '<span style="color: var(--text-muted);">No quiz data yet</span>';
    }
    
    // --- Horizontal Bar Chart (per topic) ---
    // Reset canvas to force fresh Chart.js animation every time
    if (barChartInstance) { barChartInstance.destroy(); barChartInstance = null; }
    const oldBar = document.getElementById('barChart');
    const newBar = document.createElement('canvas');
    newBar.id = 'barChart';
    oldBar.parentNode.replaceChild(newBar, oldBar);
    const barCtx = newBar;
    
    const topics = Object.keys(topicScores);
    
    if (topics.length > 0) {
        const topicLabels = topics.map(t => t.length > 20 ? t.substring(0, 18) + '...' : t);
        const correctData = topics.map(t => topicScores[t].correct);
        const incorrectData = topics.map(t => topicScores[t].total - topicScores[t].correct);
        
        barChartInstance = new Chart(barCtx, {
            type: 'bar',
            data: {
                labels: topicLabels,
                datasets: [
                    {
                        label: 'Correct',
                        data: correctData,
                        backgroundColor: 'rgba(85, 239, 196, 0.7)',
                        borderColor: 'rgba(85, 239, 196, 1)',
                        borderWidth: 1,
                        borderRadius: 4,
                        borderSkipped: false
                    },
                    {
                        label: 'Incorrect',
                        data: incorrectData,
                        backgroundColor: 'rgba(255, 118, 117, 0.5)',
                        borderColor: 'rgba(255, 118, 117, 1)',
                        borderWidth: 1,
                        borderRadius: 4,
                        borderSkipped: false
                    }
                ]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: {
                        stacked: true,
                        beginAtZero: true,
                        ticks: { color: 'rgba(255,255,255,0.6)', stepSize: 1 },
                        grid: { color: 'rgba(255,255,255,0.05)' }
                    },
                    y: {
                        stacked: true,
                        ticks: { color: 'rgba(255,255,255,0.8)', font: { size: 12 } },
                        grid: { display: false }
                    }
                },
                plugins: {
                    legend: {
                        labels: { color: 'rgba(255,255,255,0.7)', padding: 15, usePointStyle: true, pointStyle: 'circle' }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(20, 20, 40, 0.9)',
                        titleColor: '#fff',
                        bodyColor: '#ccc',
                        borderColor: 'rgba(108, 92, 231, 0.5)',
                        borderWidth: 1,
                        padding: 12
                    }
                },
                animation: {
                    duration: 1800,
                    easing: 'easeOutQuart',
                    delay: (ctx) => ctx.dataIndex * 200 + ctx.datasetIndex * 100
                }
            }
        });
    } else {
        barChartInstance = new Chart(barCtx, {
            type: 'bar',
            data: { labels: ['No Data'], datasets: [{ data: [0], backgroundColor: 'rgba(255,255,255,0.05)' }] },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                scales: { x: { display: false }, y: { ticks: { color: 'rgba(255,255,255,0.3)' }, grid: { display: false } } },
                plugins: { legend: { display: false }, tooltip: { enabled: false } }
            }
        });
    }
    
    // --- Quiz History List ---
    const historyList = document.getElementById('quiz-history-list');
    if (history.length > 0) {
        historyList.innerHTML = history.slice(0, 10).map(h => {
            const pct = h.total > 0 ? Math.round((h.correct / h.total) * 100) : 0;
            const badgeClass = pct >= 70 ? 'high' : pct >= 40 ? 'mid' : 'low';
            return `
                <div class="quiz-history-item">
                    <div>
                        <div style="color: #fff; font-weight: 600;">${h.topic}</div>
                        <div style="color: var(--text-muted); font-size: 0.8rem;">${h.date} · ${h.correct}/${h.total} correct</div>
                    </div>
                    <div class="quiz-score-badge ${badgeClass}">${pct}%</div>
                </div>
            `;
        }).join('');
    } else {
        historyList.innerHTML = '<p style="color: var(--text-muted); text-align: center; padding: 2rem;">No quiz history yet. Take a quiz to see your results!</p>';
    }
}

function animateCounter(elementId, target) {
    const el = document.getElementById(elementId);
    if (!el) return;
    
    const duration = 800;
    const start = parseInt(el.textContent) || 0;
    const diff = target - start;
    const startTime = performance.now();
    
    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        // Ease out cubic
        const eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = Math.round(start + diff * eased);
        
        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }
    
    requestAnimationFrame(update);
}
