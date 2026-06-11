# ══════════════════════════════════════════════════════
#  wikipedia_check.py
#  PURPOSE: Cross-check named entities (people, places,
#           organizations) mentioned in news against
#           Wikipedia to verify if facts are accurate
#  CALLED BY: app.py
# ══════════════════════════════════════════════════════

import wikipedia
import re
import spacy

# ── Setup ──
wikipedia.set_lang("en")   # default English

# Load spaCy for Named Entity Recognition
# Run first: python -m spacy download en_core_web_sm
try:
    nlp = spacy.load("en_core_web_sm")
    SPACY_AVAILABLE = True
except:
    print("⚠️  spaCy model not found. Run: python -m spacy download en_core_web_sm")
    SPACY_AVAILABLE = False


# ══════════════════════════════════════════════════════
#  STEP 1 — Extract Named Entities from news text
# ══════════════════════════════════════════════════════
def extract_entities(text, language='english'):
    """
    Extracts named entities from text using spaCy NER.
    
    Entity types we care about:
    - PERSON  → politicians, celebrities, people
    - ORG     → WHO, NASA, Government, companies
    - GPE     → countries, cities, states
    - EVENT   → elections, wars, disasters
    - LAW     → acts, bills, policies
    
    Returns:
        list of (entity_text, entity_type) tuples
    """
    if not SPACY_AVAILABLE:
        # Fallback: simple regex for capitalized words
        words = re.findall(r'\b[A-Z][a-z]+(?:\s[A-Z][a-z]+)*\b', text)
        return [(w, 'UNKNOWN') for w in words[:10]]

    if language == 'hindi':
        # spaCy English model won't work well on Hindi
        # Extract English words/names from Hindi text
        english_parts = re.findall(r'[A-Za-z]+(?:\s[A-Za-z]+)*', text)
        entities = [(e, 'UNKNOWN') for e in english_parts
                    if len(e) > 3][:8]
        return entities

    doc      = nlp(text)
    entities = []
    seen     = set()

    IMPORTANT_TYPES = ['PERSON','ORG','GPE','EVENT','LAW','NORP','FAC']

    for ent in doc.ents:
        if (ent.label_ in IMPORTANT_TYPES and
            ent.text not in seen and
            len(ent.text) > 2):
            entities.append((ent.text, ent.label_))
            seen.add(ent.text)

    return entities


# ══════════════════════════════════════════════════════
#  STEP 2 — Search Wikipedia for one entity
# ══════════════════════════════════════════════════════
def search_wikipedia(entity_name, sentences=3):
    """
    Searches Wikipedia for a single entity.
    
    Returns:
        dict with title, summary, url
        OR None if not found
    """
    try:
        # Search for the entity
        results = wikipedia.search(entity_name, results=3)

        if not results:
            return None

        # Try to get page for top results
        for result in results:
            try:
                page    = wikipedia.page(result, auto_suggest=False)
                summary = wikipedia.summary(result,
                                            sentences=sentences,
                                            auto_suggest=False)
                return {
                    'entity'   : entity_name,
                    'wiki_title': page.title,
                    'summary'  : summary,
                    'url'      : page.url,
                    'found'    : True
                }
            except wikipedia.DisambiguationError as e:
                # Multiple results — try first option
                try:
                    page    = wikipedia.page(e.options[0], auto_suggest=False)
                    summary = wikipedia.summary(e.options[0],
                                                sentences=sentences,
                                                auto_suggest=False)
                    return {
                        'entity'    : entity_name,
                        'wiki_title': page.title,
                        'summary'   : summary,
                        'url'       : page.url,
                        'found'     : True
                    }
                except:
                    continue
            except wikipedia.PageError:
                continue

        return None

    except Exception as e:
        return {'entity': entity_name, 'found': False, 'error': str(e)}


# ══════════════════════════════════════════════════════
#  STEP 3 — Check if news claim matches Wikipedia fact
# ══════════════════════════════════════════════════════
def check_claim_vs_wikipedia(news_text, wiki_summary, entity):
    """
    Simple keyword-based check.
    Compares what news says about entity
    vs what Wikipedia says.
    
    Returns:
        dict with match status and details
    """
    if not wiki_summary:
        return {'status': 'NOT_FOUND', 'entity': entity}

    news_lower = news_text.lower()
    wiki_lower = wiki_summary.lower()

    # Extract key facts from Wikipedia summary
    # (dates, positions, countries mentioned)
    wiki_words = set(re.findall(r'\b\w{4,}\b', wiki_lower))
    news_words = set(re.findall(r'\b\w{4,}\b', news_lower))

    # Find overlap
    common       = wiki_words & news_words
    overlap_pct  = len(common) / len(wiki_words) if wiki_words else 0

    if overlap_pct > 0.15:
        status = 'CONSISTENT'
    elif overlap_pct > 0.05:
        status = 'PARTIAL'
    else:
        status = 'NO_OVERLAP'

    return {
        'entity'      : entity,
        'status'      : status,
        'overlap_pct' : round(overlap_pct * 100, 1),
        'common_words': list(common)[:8]
    }


# ══════════════════════════════════════════════════════
#  STEP 4 — Hindi Wikipedia Support
# ══════════════════════════════════════════════════════
def search_hindi_wikipedia(entity_name, sentences=2):
    """
    Searches Hindi Wikipedia for entities in Hindi news.
    Falls back to English Wikipedia if not found.
    """
    # Try Hindi Wikipedia first
    try:
        wikipedia.set_lang("hi")
        summary = wikipedia.summary(entity_name,
                                    sentences=sentences,
                                    auto_suggest=True)
        page    = wikipedia.page(entity_name, auto_suggest=True)
        wikipedia.set_lang("en")   # reset to English
        return {
            'entity'    : entity_name,
            'wiki_title': page.title,
            'summary'   : summary,
            'url'       : page.url,
            'found'     : True,
            'lang'      : 'hindi'
        }
    except:
        # Fallback to English Wikipedia
        wikipedia.set_lang("en")
        return search_wikipedia(entity_name, sentences)


# ══════════════════════════════════════════════════════
#  MAIN FUNCTION — called by app.py
# ══════════════════════════════════════════════════════
def run_wikipedia_check(news_text, language='english'):
    """
    Full Wikipedia fact-check pipeline.
    
    1. Extract entities from news
    2. Search Wikipedia for each entity
    3. Compare news claims vs Wikipedia facts
    4. Return combined result
    
    Args:
        news_text : the news article text
        language  : 'english' or 'hindi'
    
    Returns:
        dict with all entity check results + summary
    """
    print("\n🔍 Extracting named entities...")
    entities = extract_entities(news_text, language)

    if not entities:
        return {
            'entities_found' : 0,
            'verified'       : [],
            'not_found'      : [],
            'summary'        : 'No named entities found in the text.',
            'credibility'    : 'UNCERTAIN'
        }

    print(f"   Found {len(entities)} entities: "
          f"{[e[0] for e in entities[:5]]}")

    verified   = []
    not_found  = []
    consistent = 0
    total      = 0

    # Check top 5 entities only (avoid rate limits)
    for entity_text, entity_type in entities[:5]:
        print(f"   📖 Checking: {entity_text} [{entity_type}]")

        # Search Wikipedia
        if language == 'hindi':
            wiki_result = search_hindi_wikipedia(entity_text)
        else:
            wiki_result = search_wikipedia(entity_text)

        if wiki_result and wiki_result.get('found'):
            # Check consistency
            claim_check = check_claim_vs_wikipedia(
                news_text,
                wiki_result.get('summary', ''),
                entity_text
            )

            result = {
                'entity'      : entity_text,
                'type'        : entity_type,
                'wiki_title'  : wiki_result['wiki_title'],
                'wiki_summary': wiki_result['summary'][:200] + '...',
                'wiki_url'    : wiki_result['url'],
                'consistency' : claim_check['status'],
                'overlap'     : claim_check['overlap_pct']
            }
            verified.append(result)

            if claim_check['status'] == 'CONSISTENT':
                consistent += 1
            total += 1

            print(f"      ✅ Found: {wiki_result['wiki_title']}"
                  f" | Consistency: {claim_check['status']}")
        else:
            not_found.append({
                'entity': entity_text,
                'type'  : entity_type,
                'note'  : 'Not found on Wikipedia'
            })
            print(f"      ❌ Not found on Wikipedia")

    # Overall credibility based on Wikipedia checks
    if total == 0:
        credibility = 'UNCERTAIN'
    elif consistent / total >= 0.7:
        credibility = 'CONSISTENT'
    elif consistent / total >= 0.4:
        credibility = 'PARTIAL'
    else:
        credibility = 'INCONSISTENT'

    summary = (f"{len(verified)} entities verified on Wikipedia. "
               f"{consistent}/{total} consistent with news claims.")

    return {
        'entities_found': len(entities),
        'verified'      : verified,
        'not_found'     : not_found,
        'consistent'    : consistent,
        'total_checked' : total,
        'credibility'   : credibility,
        'summary'       : summary
    }


# ══════════════════════════════════════════════════════
#  TEST — run this file directly to test
# ══════════════════════════════════════════════════════
if __name__ == "__main__":
    test_news = """
    NASA announced that astronaut Sunita Williams 
    has successfully returned to Earth after spending 
    months at the International Space Station.
    The mission was declared a success by WHO officials.
    """

    print("Testing Wikipedia Check...")
    print("="*50)

    result = run_wikipedia_check(test_news, language='english')

    print("\n── RESULTS ──")
    print(f"Entities found   : {result['entities_found']}")
    print(f"Verified         : {len(result['verified'])}")
    print(f"Overall          : {result['credibility']}")
    print(f"Summary          : {result['summary']}")

    print("\n── Entity Details ──")
    for v in result['verified']:
        print(f"\n  Entity   : {v['entity']} [{v['type']}]")
        print(f"  Wikipedia: {v['wiki_title']}")
        print(f"  URL      : {v['wiki_url']}")
        print(f"  Match    : {v['consistency']} ({v['overlap']}%)")
        print(f"  Wiki says: {v['wiki_summary'][:120]}...")