"""
Web scraper for comprehensive educational content.
Targets actual educational sources: mathsisfun.com, physicsclassroom.com, w3schools.com
Extracts formulas, equations, derivations, worked examples — textbook-style content.
"""
import requests
from bs4 import BeautifulSoup
import re
import time
import json

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}

# ============================================================
# TOPIC SOURCE MAPPING — educational sites with real content
# ============================================================
TOPIC_SOURCES = {
    # --- MATH ---
    "Equations and Inequalities": {
        "urls": [
            "https://www.mathsisfun.com/algebra/equations-solving.html",
            "https://www.mathsisfun.com/algebra/inequality.html",
            "https://www.mathsisfun.com/algebra/systems-linear-equations.html",
        ],
        "subject": "math"
    },
    "Functions": {
        "urls": [
            "https://www.mathsisfun.com/sets/function.html",
            "https://www.mathsisfun.com/sets/domain-range-codomain.html",
            "https://www.mathsisfun.com/sets/injective-surjective-bijective.html",
        ],
        "subject": "math"
    },
    "Linear Functions": {
        "urls": [
            "https://www.mathsisfun.com/equation_of_line.html",
            "https://www.mathsisfun.com/algebra/line-equation-2points.html",
            "https://www.mathsisfun.com/gradient.html",
        ],
        "subject": "math"
    },
    "Polynomial and Rational Functions": {
        "urls": [
            "https://www.mathsisfun.com/algebra/polynomials.html",
            "https://www.mathsisfun.com/algebra/factoring.html",
            "https://www.mathsisfun.com/algebra/quadratic-equation.html",
        ],
        "subject": "math"
    },
    "Limits": {
        "urls": [
            "https://www.mathsisfun.com/calculus/limits.html",
            "https://www.mathsisfun.com/calculus/limits-formal.html",
            "https://www.mathsisfun.com/calculus/continuity.html",
        ],
        "subject": "math"
    },
    "Derivatives": {
        "urls": [
            "https://www.mathsisfun.com/calculus/derivatives-introduction.html",
            "https://www.mathsisfun.com/calculus/derivatives-rules.html",
            "https://www.mathsisfun.com/calculus/second-derivative.html",
        ],
        "subject": "math"
    },
    "Applications of Derivatives": {
        "urls": [
            "https://www.mathsisfun.com/calculus/maxima-minima.html",
            "https://www.mathsisfun.com/calculus/concavity.html",
            "https://www.mathsisfun.com/calculus/optimization.html",
        ],
        "subject": "math"
    },
    "Integration": {
        "urls": [
            "https://www.mathsisfun.com/calculus/integration-introduction.html",
            "https://www.mathsisfun.com/calculus/integration-rules.html",
            "https://www.mathsisfun.com/calculus/integration-definite.html",
        ],
        "subject": "math"
    },
    # --- PHYSICS (using mathsisfun.com — better for scraping) ---
    "Units and Measurement": {
        "urls": [
            "https://www.mathsisfun.com/measure/metric-system.html",
            "https://www.mathsisfun.com/measure/unit-conversion-table.html",
            "https://www.mathsisfun.com/accuracy-precision.html",
        ],
        "subject": "physics"
    },
    "Vectors": {
        "urls": [
            "https://www.mathsisfun.com/algebra/vectors.html",
            "https://www.mathsisfun.com/algebra/vectors-cross-product.html",
            "https://www.mathsisfun.com/algebra/vectors-dot-product.html",
        ],
        "subject": "physics"
    },
    "Motion Along a Straight Line": {
        "urls": [
            "https://www.mathsisfun.com/measure/speed-velocity.html",
            "https://www.mathsisfun.com/measure/speed-distance-time.html",
            "https://www.mathsisfun.com/physics/acceleration.html",
        ],
        "subject": "physics"
    },
    "Newton's Laws of Motion": {
        "urls": [
            "https://www.mathsisfun.com/physics/force.html",
            "https://www.mathsisfun.com/physics/gravity.html",
            "https://www.mathsisfun.com/physics/energy.html",
        ],
        "subject": "physics"
    },
    "Thermodynamics": {
        "urls": [
            "https://www.mathsisfun.com/temperature-conversion.html",
            "https://www.mathsisfun.com/physics/heat.html",
            "https://www.mathsisfun.com/physics/energy.html",
        ],
        "subject": "physics"
    },
    "Electricity and Magnetism": {
        "urls": [
            "https://www.mathsisfun.com/electricity.html",
            "https://www.mathsisfun.com/physics/electricity-circuits.html",
            "https://www.mathsisfun.com/physics/electricity-ohms-law.html",
        ],
        "subject": "physics"
    },
    "Optics": {
        "urls": [
            "https://www.mathsisfun.com/physics/light.html",
            "https://www.mathsisfun.com/physics/reflection.html",
            "https://www.mathsisfun.com/physics/refraction.html",
        ],
        "subject": "physics"
    },
    # --- PYTHON (using programiz.com — cleaner educational content) ---
    "Variables": {
        "urls": [
            "https://www.programiz.com/python-programming/variables-constants-literals",
            "https://www.programiz.com/python-programming/variables-datatypes",
            "https://www.programiz.com/python-programming/type-conversion-and-casting",
        ],
        "subject": "python"
    },
    "Loops": {
        "urls": [
            "https://www.programiz.com/python-programming/for-loop",
            "https://www.programiz.com/python-programming/while-loop",
            "https://www.programiz.com/python-programming/break-continue",
        ],
        "subject": "python"
    },
    "Functions": {
        "urls": [
            "https://www.programiz.com/python-programming/function",
            "https://www.programiz.com/python-programming/function-argument",
            "https://www.programiz.com/python-programming/recursion",
        ],
        "subject": "python"
    },
    "Classes": {
        "urls": [
            "https://www.programiz.com/python-programming/class",
            "https://www.programiz.com/python-programming/inheritance",
            "https://www.programiz.com/python-programming/object-oriented-programming",
        ],
        "subject": "python"
    },
}


# Boilerplate strings to filter out
BOILERPLATE = [
    'Contact Sales', 'Report Error', 'Get Certified', 'Log in',
    'Sign Up', 'My Learning', 'Track your progress', 'Newsletter',
    'Educational Institution', 'Pro access', 'Create a free account',
    'Start your free trial', 'Join our community', 'Follow Us',
    'Privacy Policy', 'Cookie Policy', 'Terms of Service',
    'Copyright', 'All Rights Reserved', '❯', 'Next ❯', '❮ Previous',
    'Try it Yourself', 'Run Example', 'ADVERTISEMENT', 'Toggle Dark Mode',
    'Top Tutorials', 'Top References', 'Top Examples', 'Get Certified',
    'COLOR PICKER', 'SPACES', 'W3Schools is optimized',
]


def clean_text(text):
    """Clean scraped text — remove noise but keep formulas and math."""
    text = re.sub(r'\[\d+\]', '', text)
    text = re.sub(r'\[edit\]', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'Advertisement\.?', '', text)
    text = re.sub(r'Try it Yourself\s*»?', '', text)
    return text.strip()


def is_boilerplate(text):
    """Check if text is site boilerplate junk."""
    for bp in BOILERPLATE:
        if bp.lower() in text.lower():
            return True
    # Skip very short fragments that are likely nav items
    if len(text) < 20 and not any(c in text for c in '=+-*/(){}[]'):
        return True
    return False


def scrape_educational_page(url):
    """
    Scrape a single educational page and extract ALL useful content.
    Returns a list of content sections (paragraphs, formulas, examples, etc.)
    """
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"    [ERROR] Failed to fetch {url}: {e}")
        return []

    soup = BeautifulSoup(response.text, 'html.parser')

    # --- Pre-process math notation before text extraction ---
    # MathsIsFun uses special HTML structures for fractions (stacked divs with border)
    # Insert "/" between numerator/denominator elements
    for frac_div in soup.find_all(['div', 'span'], class_=re.compile(r'frac|fraction', re.IGNORECASE)):
        # Insert a "/" separator
        frac_div.insert_before(' ')
        frac_div.insert_after(' ')
    
    # Convert <sup> tags to unicode superscript text
    sup_map = {'0':'⁰','1':'¹','2':'²','3':'³','4':'⁴','5':'⁵','6':'⁶','7':'⁷','8':'⁸','9':'⁹','n':'ⁿ'}
    for sup in soup.find_all('sup'):
        text_content = sup.get_text().strip()
        converted = ''.join(sup_map.get(c, c) for c in text_content)
        sup.replace_with(converted)
    
    # Convert <sub> tags to unicode subscript text
    sub_map = {'0':'₀','1':'₁','2':'₂','3':'₃','4':'₄','5':'₅','6':'₆','7':'₇','8':'₈','9':'₉','n':'ₙ'}
    for sub in soup.find_all('sub'):
        text_content = sub.get_text().strip()
        converted = ''.join(sub_map.get(c, c) for c in text_content)
        sub.replace_with(converted)
    
    # Insert "/" markers before border-bottom styled elements (visual fractions)
    for elem in soup.find_all(style=re.compile(r'border-bottom|border-top')):
        parent = elem.parent
        if parent:
            slash_text = soup.new_string(' / ')
            elem.insert_after(slash_text)

    # Remove script/style/nav/footer/header noise
    for tag in soup.find_all(['script', 'style', 'nav', 'footer', 'header', 'iframe',
                               'noscript', 'button', 'form', 'ins']):
        tag.decompose()

    # Remove ad/sidebar divs
    for div in soup.find_all(['div', 'aside'], class_=re.compile(
            r'ad|sidebar|menu|nav|footer|header|cookie|banner|social|share|comment',
            re.IGNORECASE)):
        div.decompose()

    sections = []

    # --- Detect site type and find content area ---
    content_area = None

    if 'mathsisfun' in url:
        content_area = soup.find('article') or soup.find('div', id='content') or soup.find('div', class_='content')
        if not content_area:
            content_area = soup.find('body')
    elif 'programiz' in url:
        content_area = soup.find('div', class_='page-content') or soup.find('article')
        if not content_area:
            content_area = soup.find('main') or soup.find('body')
    elif 'w3schools' in url:
        content_area = soup.find('div', id='main') or soup.find('div', class_='w3-main')
        if not content_area:
            content_area = soup.find('body')
        # Remove w3schools sidebar, top nav, bottom nav
        for junk in content_area.find_all(['div'], id=re.compile(r'right|left|topnav|footer|mypagemenu', re.IGNORECASE)):
            junk.decompose()
    else:
        content_area = soup.find('article') or soup.find('main') or soup.find('body')

    if not content_area:
        return []

    # --- Extract ALL content elements in order ---
    for element in content_area.find_all(['h1', 'h2', 'h3', 'h4', 'p', 'ul', 'ol',
                                           'table', 'pre', 'code', 'blockquote',
                                           'div'], recursive=True):
        # Skip nested divs that are just containers
        if element.name == 'div':
            # Only process divs that look like content blocks (examples, formulas)
            classes = ' '.join(element.get('class', []))
            if not any(kw in classes.lower() for kw in ['example', 'formula', 'equation',
                                                         'code', 'def', 'theorem', 'note',
                                                         'tip', 'warning', 'solution',
                                                         'w3-code', 'w3-example']):
                continue

        text = clean_text(element.get_text())
        if not text or len(text) < 10:
            continue
        if is_boilerplate(text):
            continue

        # Classify the content type
        if element.name in ['h1', 'h2', 'h3', 'h4']:
            sections.append({'type': 'heading', 'text': text, 'level': element.name})

        elif element.name in ['pre', 'code'] or (element.name == 'div' and
                any(kw in ' '.join(element.get('class', [])).lower() for kw in ['code', 'w3-code'])):
            # Code block
            code_text = element.get_text().strip()
            if code_text and len(code_text) > 5:
                sections.append({'type': 'code', 'text': code_text})

        elif element.name == 'table':
            # Extract table as formatted text
            rows = []
            for tr in element.find_all('tr'):
                cells = [clean_text(td.get_text()) for td in tr.find_all(['td', 'th'])]
                if cells and any(c for c in cells):
                    rows.append(' | '.join(cells))
            if rows:
                sections.append({'type': 'table', 'text': '\n'.join(rows)})

        elif element.name in ['ul', 'ol']:
            items = []
            for li in element.find_all('li', recursive=False):
                item_text = clean_text(li.get_text())
                if item_text and len(item_text) > 3:
                    items.append(item_text)
            if items:
                sections.append({'type': 'list', 'items': items})

        elif element.name == 'p':
            if len(text) > 15:
                # Check if paragraph contains math/formulas (look for special chars)
                has_math = bool(re.search(r'[=≤≥∫∑∏√±×÷∞∂∇∆πθ²³]', text))
                if has_math:
                    sections.append({'type': 'formula', 'text': text})
                else:
                    sections.append({'type': 'paragraph', 'text': text})

        elif element.name == 'blockquote':
            sections.append({'type': 'note', 'text': text})

        elif element.name == 'div':
            sections.append({'type': 'example', 'text': text})

    return sections


def build_content_from_sections(topic_name, all_sections):
    """
    Combine scraped sections into structured content suitable for the tutor.
    Produces: introduction, deep_dive (comprehensive), concepts, example, formulas
    """
    introduction = ''
    deep_dive = []
    concepts = []
    examples = []
    formulas = []
    code_blocks = []
    tables = []
    current_heading = ''

    for section in all_sections:
        stype = section.get('type', '')

        if stype == 'heading':
            current_heading = section['text']

        elif stype == 'paragraph':
            text = section['text']
            if not introduction and len(text) > 30:
                introduction = text
            else:
                # Add heading context
                if current_heading and not any(current_heading in dd for dd in deep_dive):
                    deep_dive.append(f"**{current_heading}**")
                deep_dive.append(text)

        elif stype == 'formula':
            formulas.append(section['text'])
            deep_dive.append(section['text'])

        elif stype == 'list':
            for item in section.get('items', []):
                if len(item) > 10:
                    concepts.append(item)

        elif stype == 'example':
            examples.append(section['text'])

        elif stype == 'code':
            code_blocks.append(section['text'])

        elif stype == 'table':
            tables.append(section['text'])

        elif stype == 'note':
            deep_dive.append(f"📌 {section['text']}")

    # Build a comprehensive example
    example = {"scenario": "", "steps": [], "solution": ""}
    if examples:
        example['scenario'] = examples[0][:300]
        example['steps'] = [e[:250] for e in examples[1:4]]
        example['solution'] = examples[-1][:300] if len(examples) > 1 else examples[0][:300]
    elif code_blocks:
        example['scenario'] = f"Code example for {topic_name}:"
        example['steps'] = [cb[:300] for cb in code_blocks[:3]]
        example['solution'] = "Run the code above to see the output."

    # Ensure introduction exists
    if not introduction:
        if deep_dive:
            introduction = deep_dive.pop(0)
            if introduction.startswith('**'):
                introduction = f"{topic_name} covers fundamental concepts in this subject area."

    # Add formulas section to deep_dive if we have formulas
    if formulas:
        deep_dive.append("**Key Formulas and Equations**")
        deep_dive.extend(formulas[:10])

    # Add tables to deep_dive
    if tables:
        deep_dive.append("**Reference Tables**")
        deep_dive.extend(tables[:5])

    # Add code examples for Python topics
    if code_blocks:
        deep_dive.append("**Code Examples**")
        for cb in code_blocks[:5]:
            deep_dive.append(f"```\n{cb}\n```")

    return {
        'introduction': introduction or f"{topic_name} is a key topic in this subject.",
        'deep_dive': deep_dive[:30],  # Keep lots of content
        'concepts': concepts[:15],     # Keep lots of concepts
        'example': example,
    }


def scrape_topic(topic_name, topic_config):
    """Scrape a single topic from all its configured URLs."""
    print(f"  Scraping: {topic_name}")

    all_sections = []

    for url in topic_config['urls']:
        print(f"    Fetching: {url}")
        sections = scrape_educational_page(url)
        print(f"    Got {len(sections)} content sections")
        all_sections.extend(sections)
        time.sleep(1.5)  # Be polite

    if not all_sections:
        print(f"    [WARNING] No content scraped for {topic_name}")
        return None

    content = build_content_from_sections(topic_name, all_sections)
    print(f"    ✓ Built: {len(content['deep_dive'])} paragraphs, {len(content['concepts'])} concepts")
    return content


def scrape_all():
    """Scrape all topics and save to database."""
    from database import init_db, save_content

    init_db()

    print("=" * 60)
    print("StudyCoachAI Content Scraper")
    print("Targeting: mathsisfun.com, physicsclassroom.com, w3schools.com")
    print("=" * 60)

    total = len(TOPIC_SOURCES)
    success = 0

    for i, (topic_name, config) in enumerate(TOPIC_SOURCES.items(), 1):
        subject = config['subject']
        print(f"\n[{i}/{total}] {subject.upper()} > {topic_name}")

        content = scrape_topic(topic_name, config)

        if content and content['introduction']:
            save_content(
                subject=subject,
                topic=topic_name,
                introduction=content['introduction'],
                deep_dive=content['deep_dive'],
                concepts=content['concepts'],
                example=content['example'],
                source_url=config['urls'][0]
            )
            success += 1
            print(f"    ✓ Saved to database")
        else:
            print(f"    ✗ No content scraped")

    print(f"\n{'=' * 60}")
    print(f"Scraping complete! {success}/{total} topics saved.")
    print("=" * 60)


if __name__ == '__main__':
    scrape_all()
