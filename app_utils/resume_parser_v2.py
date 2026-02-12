import re
from io import BytesIO
import PyPDF2
import docx

nlp = None
# try:
#     import spacy
#     from spacy.lang.en.stop_words import STOP_WORDS
#     try:
#         nlp = spacy.load("en_core_web_sm")
#     except OSError:
#         print("Spacy model 'en_core_web_sm' not found.")
#         try:
#             print("Attempting to download 'en_core_web_sm'...")
#             from spacy.cli import download
#             download("en_core_web_sm")
#             nlp = spacy.load("en_core_web_sm")
#         except Exception as e:
#             print(f"Could not download model: {e}. Switching to basic regex-based tokenization.")
#             nlp = None
# except Exception as e:
#     print(f"Error loading spaCy or its dependencies ({e}). Switching to basic regex-based tokenization.")
#     nlp = None

def get_pdf_text(file_stream):
    """
    Extract text from a PDF file stream.
    """
    text = ""
    try:
        # If it's a file path string, open it
        if isinstance(file_stream, str):
            with open(file_stream, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                for page in pdf_reader.pages:
                    content = page.extract_text()
                    if content:
                        text += content + "\n"
        else:
            # Assume it's a file object
            pdf_reader = PyPDF2.PdfReader(file_stream)
            for page in pdf_reader.pages:
                content = page.extract_text()
                if content:
                    text += content + "\n"
    except Exception as e:
        print(f"Error reading PDF: {e}")
    return text

def extract_text_from_docx(file_stream):
    """
    Extract text from a DOCX file stream.
    """
    text = ""
    try:
        if isinstance(file_stream, str):
            doc = docx.Document(file_stream)
        else:
            doc = docx.Document(file_stream)
            
        for para in doc.paragraphs:
            text += para.text + "\n"
    except Exception as e:
        print(f"Error reading DOCX: {e}")
    return text

def clean_text(text):
    """
    Clean text by removing special characters, lowercasing, and removing stopwords.
    Handles protected terms like C++, C#, .NET, Node.js by temporary placeholders.
    """
    text = text.lower()
    
    # Map protected terms to safe placeholders
    # Order matters: substring match prevention handled by length?
    # e.g. "c++" before "c".
    protected_map = {
        'c++': 'cplusplus',
        'c#': 'csharp',
        '.net': 'dotnet',
        'node.js': 'nodejs',
        'react.js': 'reactjs',
        'vue.js': 'vuejs'
    }
    
    for term, placeholder in protected_map.items():
        # Replace term with placeholder.
        # Use simple string replacement or regex with boundary?
        # string replacement risk: "music" -> "musi". But keys are special.
        # "c#" -> "csharp". "music#" unlikely.
        # "c++" -> "cplusplus". 
        # ".net" -> "dotnet".
        text = text.replace(term, placeholder)

    text = re.sub(r'http\S+\s*', ' ', text)  # remove URLs
    text = re.sub(r'RT|cc', ' ', text)  # remove RT and cc
    text = re.sub(r'#\S+', '', text)  # remove hashtags
    text = re.sub(r'@\S+', '  ', text)  # remove mentions
    # Standard Punctuation Removal - keep it aggressive
    text = re.sub(r'[%s]' % re.escape("""!"#$%&'()*+,-./:;<=>?@[\]^_`{|}~"""), ' ', text)  # remove punctuations
    text = re.sub(r'[^\x00-\x7f]', r' ', text) 
    text = re.sub(r'\s+', ' ', text)  # remove extra whitespace
    
    # Check if spaCy model is loaded
    if nlp:
        doc = nlp(text)
        tokens = [token.text for token in doc if not token.is_stop and not token.is_punct]
        return " ".join(tokens)
    else:
        # Fallback basic tokenization
        # Simple stopword list
        STOP_WORDS_FALLBACK = {
            'a', 'an', 'the', 'and', 'but', 'if', 'or', 'because', 'as', 'what', 'which', 'this', 'that', 'these', 'those', 'then',
            'just', 'so', 'than', 'such', 'both', 'through', 'about', 'for', 'is', 'of', 'while', 'during', 'to', 'from', 'in', 'out',
            'on', 'off', 'over', 'under', 'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how', 'all',
            'any', 'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same', 'so',
            'than', 'too', 'very', 's', 't', 'can', 'will', 'just', 'don', 'should', 'now', 'i', 'me', 'my', 'myself', 'we', 'our',
            'ours', 'ourselves', 'you', 'your', 'yours', 'yourself', 'yourselves', 'he', 'him', 'his', 'himself', 'she', 'her',
            'hers', 'herself', 'it', 'its', 'itself', 'they', 'them', 'their', 'theirs', 'themselves', 'what', 'which', 'who',
            'whom', 'this', 'that', 'these', 'those', 'am', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has',
            'had', 'having', 'do', 'does', 'did', 'doing', 'a', 'an', 'the', 'and', 'but', 'if', 'or', 'because', 'as', 'until',
            'while', 'of', 'at', 'by', 'for', 'with', 'about', 'against', 'between', 'into', 'through', 'during', 'before',
            'after', 'above', 'below', 'to', 'from', 'up', 'down', 'in', 'out', 'on', 'off', 'over', 'under', 'again', 'further'
        }
        
        # Remove punctuation manually
        import string
        translator = str.maketrans('', '', string.punctuation)
        text_no_punct = text.translate(translator)
        
        tokens = text_no_punct.lower().split()
        tokens = [word for word in tokens if word not in STOP_WORDS_FALLBACK]
        return " ".join(tokens)

def extract_skills(text):
    """
    Extract skills based on a predefined list.
    """
    # Extensive list of common technical skills
    skills_db_raw = [
        'python', 'java', 'c++', 'c#', 'javascript', 'typescript', 'html', 'css', 'react', 'angular', 'vue', 
        'node.js', 'express', 'django', 'flask', 'fastapi', 'ruby', 'rails', 'php', 'laravel', 'go', 'golang', 
        'rust', 'swift', 'kotlin', 'sql', 'mysql', 'postgresql', 'mongodb', 'cassandra', 'redis', 'elasticsearch', 
        'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform', 'ansible', 'jenkins', 'gitlab', 'github', 
        'git', 'jira', 'confluence', 'agile', 'scrum', 'kanban', 'machine learning', 'deep learning', 'nlp', 
        'computer vision', 'tensorflow', 'pytorch', 'keras', 'scikit-learn', 'pandas', 'numpy', 'matplotlib', 
        'seaborn', 'plotly', 'tableau', 'power bi', 'excel', 'word', 'powerpoint', 'linux', 'ubuntu', 'bash', 
        'shell scripting', 'hadoop', 'spark', 'hive', 'kafka', 'airflow', 'marketing', 'seo', 'sem', 
        'content writing', 'copywriting', 'sales', 'management', 'leadership', 'communication', 'teamwork', 
        'problem solving', 'critical thinking', 'project management', 'figma', 'sketch', 'adobe xd', 'photoshop', 
        'illustrator', 'premiere pro', '.net', 'react.js', 'vue.js'
    ]
    
    # Mapping for alignment with clean_text placeholders
    protected_map = {
        'c++': 'cplusplus',
        'c#': 'csharp',
        '.net': 'dotnet',
        'node.js': 'nodejs',
        'react.js': 'reactjs',
        'vue.js': 'vuejs'
    }

    found_skills = []
    cleaned_text = clean_text(text) # Already lowercased and protected
    
    # Check for direct matches
    for skill in skills_db_raw:
        # Determine search term (either original skill or placeholder)
        search_term = protected_map.get(skill, skill)
        
        # Use simple word boundary regex
        # We need raw string r'\b' to represent word boundary
        pattern = r'\b' + re.escape(search_term) + r'\b'
        
        if re.search(pattern, cleaned_text):
            # Count occurrences using regex
            count = len(re.findall(pattern, cleaned_text))
            if count > 0:
                found_skills.append({'skill': skill, 'count': count})
            
    return found_skills

def extract_entities(text):
    """
    Extract entities like ORG (Education, Companies) using spaCy NER.
    """
    entities = {}
    if nlp:
        doc = nlp(text)
        for ent in doc.ents:
            if ent.label_ in ["ORG", "GPE", "PERSON", "DATE"]:
                if ent.label_ not in entities:
                    entities[ent.label_] = []
                if ent.text not in entities[ent.label_]:
                    entities[ent.label_].append(ent.text)
    return entities
