try:
    from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False
    print("scikit-learn not found. Using Jaccard Similarity fallback.")

import re
from app_utils.resume_parser_v2 import clean_text

def calculate_similarity(resume_text, job_description, resume_skills=[], jd_skills=[]):
    """
    Calculate textual similarity between resume and job description.
    Uses a hybrid approach:
    1. Cosine Similarity (via sklearn) or Jaccard for text overlap (30% weight)
    2. Skill Matching Score (70% weight)
    """
    if not resume_text or not job_description:
        return 0.0

    resume_cleaned = clean_text(resume_text)
    jd_cleaned = clean_text(job_description)

    # 1. Calculate Text Similarity (Base Score)
    text_similarity = 0.0
    if HAS_SKLEARN:
        try:
            text_list = [resume_cleaned, jd_cleaned]
            tfidf = TfidfVectorizer(stop_words='english')
            tfidf_matrix = tfidf.fit_transform(text_list)
            text_similarity = cosine_similarity(tfidf_matrix)[0][1] * 100
        except Exception as e:
            print(f"Error in sklearn similarity: {e}. Falling back to Jaccard.")
            # Fallback handled below if text_similarity remains 0 (or we can just reuse jaccard logic)
            
    if text_similarity == 0.0:
        # Jaccard Similarity Fallback
        resume_tokens = set(resume_cleaned.split())
        jd_tokens = set(jd_cleaned.split())
        intersection = resume_tokens.intersection(jd_tokens)
        union = resume_tokens.union(jd_tokens)
        if union:
            text_similarity = (len(intersection) / len(union)) * 100

    # 2. Calculate Skill Match Score
    # resume_skills is list of dicts {'skill': 'python', 'count': 1}. Need set of strings.
    # jd_skills is same.
    resume_skill_set = set([s['skill'].lower() for s in resume_skills])
    jd_skill_set = set([s['skill'].lower() for s in jd_skills])
    
    skill_similarity = 0.0
    if jd_skill_set:
        matching_skills = resume_skill_set.intersection(jd_skill_set)
        skill_similarity = (len(matching_skills) / len(jd_skill_set)) * 100
    else:
        # If JD has no extracted skills, rely 100% on text similarity
        return round(text_similarity, 2)

    # 3. Weighted Average
    # We give high priority to skills because that's what ATS cares about most.
    # But text similarity helps if the resume uses synonyms or related terms not in our skill DB.
    final_score = (0.7 * skill_similarity) + (0.3 * text_similarity)
    
    return round(final_score, 2)

# extract_keywords_from_jd removed. Use extract_skills from resume_parser.py instead.

def check_missing_skills(resume_skills, jd_skills):
    """
    Identify skills present in JD but missing in Resume.
    """
    resume_set = set([s['skill'] for s in resume_skills])
    jd_set = set([s['skill'] for s in jd_skills])
    missing = list(jd_set - resume_set)
    return missing

def generate_suggestions(missing_skills):
    """
    Generate actionable suggestions based on missing skills.
    """
    suggestions = []
    if missing_skills:
        suggestions.append(f"Consider adding the following skills to your resume: {', '.join(missing_skills)}.")
        suggestions.append("Highlight projects where you have used these skills.")
    else:
        suggestions.append("Great job! Your resume matches the job description skills well.")
        
    return suggestions
