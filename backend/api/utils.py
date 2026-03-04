def extract_text_from_file(file_path):
    # implement actual PDF / DOCX extraction
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()

def chunk_text(text, chunk_size=500):
    # Split text into chunks
    return [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]

def generate_embeddings(chunks):
    # Example: return a random vector for each chunk
    import numpy as np
    return [np.random.rand(768).tolist() for _ in chunks]

def generate_embedding(query):
    # single query vector
    import numpy as np
    return np.random.rand(768).tolist()