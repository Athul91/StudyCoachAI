# agents/tutor_agent.py

from tools.tools import ResearchTool

class TutorAgent:
    def __init__(self):
        self.research = ResearchTool()
        self.current_topic = None

    def teach(self, plan):
        """Old helper: produce a combined content string for the full plan (kept for compatibility)."""
        content = "Here is your personalized study content:\n\n"
        for item in plan:
            content += f"- {item}: Explanation + example + mini quiz\n"
        return content

    def _render_deep_dive(self, paragraphs):
        """Render deep_dive paragraphs with proper formatting for formulas, code, headings."""
        html_parts = []
        for p in paragraphs:
            if not p:
                continue
            
            # Heading (bold markers)
            if p.startswith('**') and p.endswith('**'):
                heading_text = p.strip('*')
                html_parts.append(f"<h4 style='color: #a0a0ff; margin-top: 1.5rem; margin-bottom: 0.5rem;'>{heading_text}</h4>")
            
            # Code blocks
            elif p.startswith('```'):
                code = p.strip('`').strip()
                html_parts.append(f"""
                    <pre style="background: rgba(0,0,0,0.4); padding: 15px; border-radius: 8px; 
                                border-left: 3px solid #6c5ce7; overflow-x: auto; margin: 10px 0;
                                font-family: 'Courier New', monospace; font-size: 0.95rem; color: #55efc4;">
{code}</pre>""")
            
            # Note/tip markers
            elif p.startswith('📌'):
                html_parts.append(f"""
                    <div style="background: rgba(108, 99, 231, 0.15); border-left: 3px solid #6c5ce7;
                                padding: 12px 15px; border-radius: 0 8px 8px 0; margin: 10px 0;">
                        {p}
                    </div>""")
            
            # Table data (contains |)
            elif ' | ' in p and '\n' in p:
                rows = p.split('\n')
                table_html = '<table style="width: 100%; border-collapse: collapse; margin: 10px 0;">'
                for i, row in enumerate(rows):
                    cells = row.split(' | ')
                    tag = 'th' if i == 0 else 'td'
                    style = 'background: rgba(108,99,231,0.2); font-weight: bold;' if i == 0 else ''
                    table_html += '<tr>'
                    for cell in cells:
                        table_html += f'<{tag} style="padding: 8px 12px; border: 1px solid rgba(255,255,255,0.1); {style}">{cell}</{tag}>'
                    table_html += '</tr>'
                table_html += '</table>'
                html_parts.append(table_html)
            
            # Regular paragraph (may contain formulas)
            else:
                # Highlight formula-like content (only match standalone equations, not mid-word)
                styled = p
                # Match equations that start at word boundary: "F = ma", "Speed = Distance / Time"
                styled = re.sub(r'(?<!\w)([A-Za-z][A-Za-z_]*)\s*=\s*([^,.\n][^,.\n]*)', 
                              r'<span style="color: #55efc4; font-family: monospace;">\1 = \2</span>', 
                              styled)
                html_parts.append(f"<p style='margin-bottom: 0.8rem; line-height: 1.7;'>{styled}</p>")
        
        return '\n'.join(html_parts)

    def teach_topic(self, topic):
        """Teach a single topic with comprehensive content."""
        self.current_topic = topic
        data = self.research.search(topic)
        
        # Render deep dive with proper formatting
        deep_dive_html = self._render_deep_dive(data.get('deep_dive', []))
        
        # Render example
        example_data = data.get('example', {})
        if isinstance(example_data, dict) and example_data.get('steps'):
            steps_html = "".join([f"<li style='margin-bottom: 0.5rem;'>{s}</li>" for s in example_data['steps']])
            example_html = f"""
                <p><strong>Scenario:</strong> {example_data.get('scenario', '')}</p>
                <ol style="margin-left: 20px; margin-top: 10px; color: #ccc;">{steps_html}</ol>
                <p style="margin-top: 10px; color: #55efc4;"><strong>Solution:</strong> {example_data.get('solution', '')}</p>
            """
        elif isinstance(example_data, dict):
            example_html = f"<p>{example_data.get('scenario', str(example_data))}</p>"
        else:
            example_html = f"<p>{example_data}</p>"

        # Render concepts as a styled list
        concepts = data.get('concepts', [])
        concepts_html = ""
        for c in concepts:
            # Split concept into term and description if possible
            if ':' in c and len(c.split(':')[0]) < 60:
                term, desc = c.split(':', 1)
                concepts_html += f"""<li style="margin-bottom: 0.5rem;">
                    <strong style="color: #a0a0ff;">{term}:</strong> {desc}
                </li>"""
            else:
                concepts_html += f"<li style='margin-bottom: 0.5rem;'>{c}</li>"

        html_content = f"""
        <div class="lesson-content">
            <h3 style="color: #fff; margin-bottom: 0.5rem;">Introduction</h3>
            <p class="intro" style="font-size: 1.1rem; margin-bottom: 1.5rem;">{data.get('introduction', '')}</p>
            
            <h4 style="color: #a0a0ff; margin-bottom: 0.5rem;">Deep Dive Analysis</h4>
            <div style="line-height: 1.6; color: #ddd; margin-bottom: 1.5rem;">
                {deep_dive_html}
            </div>
            
            <h4 style="color: #a0a0ff; margin-bottom: 0.5rem;">Key Concepts</h4>
            <ul style="margin-left: 20px; list-style-type: disc; margin-bottom: 1.5rem;">
                {concepts_html}
            </ul>
            
            <h4 style="color: #a0a0ff; margin-bottom: 0.5rem;">Worked Example</h4>
            <div class="example-box" style="background: rgba(255,255,255,0.05); padding: 15px; border-left: 3px solid #6c5ce7; border-radius: 8px;">
                {example_html}
            </div>
        </div>
        """
        
        quiz_data = data.get('quiz', [])
        
        return {
            "explanation": html_content,
            "quiz": quiz_data
        }

    def generate_quiz(self):
        if not self.current_topic:
            return []
        quiz = [
            f"What is the main idea of {self.current_topic}?",
            f"Give one short example of {self.current_topic}.",
            f"Solve a small practice related to {self.current_topic}."
        ]
        return quiz


# Need re for formula highlighting
import re
