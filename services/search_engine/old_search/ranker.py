# from sentence_transformers import SentenceTransformer
import numpy as np
# from datetime import datetime
from urllib.parse import urlparse # to parse url and checking domain
import nltk
from nltk.tokenize import word_tokenize
from rank_bm25 import BM25Okapi



# load lightweight sentence embedding model
# embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

# Download NLTK punkt tokenizer
nltk.download('punkt')

def bm25_similarity(query, documents): # calculate the relevence based on statistics like frequency btw query and a list of Documents
    tokenized_corpus = [word_tokenize(doc.lower()) for doc in documents]
    tokenized_query = word_tokenize(query.lower())

    bm25 = BM25Okapi(tokenized_corpus)
    raw_scores = bm25.get_scores(tokenized_query) #  # returns list of scores
    print("raw scores are : ", raw_scores)

    # using softmax for relative scoring
    max_score = np.max(raw_scores)
    exp_score = np.exp(raw_scores - max_score) # for numerical stability
    softmax_scores = exp_score / np.sum(exp_score)
    return softmax_scores

# Cosine similarity  => cos = (|q|.|s| / |q| *|s|)
def cosine_similarity(text1, text2):
    embedding1 = embedding_model.encode(text1)
    embedding2 = embedding_model.encode(text2)
    dot_product = np.dot(embedding1,embedding2)
    norm1 = np.linalg.norm(embedding1)
    norm2 = np.linalg.norm(embedding2)

    if norm1 == 0 or norm2 == 0:
        return 0.0

    cosine_sim = dot_product / (norm1 * norm2) # give results btw -1  to 1
    normalized_sim = (cosine_sim +1)/2 # to 0-1 , better for mixing with other scores
    return normalized_sim

def recency_score(publish_date_str, date_format="%Y-%m-%d"):
    # newer content scores close to 1, older contents gets lower score
    try:
        publish_date = datetime.strptime(publish_date_str, date_format) # parse datestring to datetime object
        today_date = datetime.now()
        days_old = (today_date - publish_date).days # extract only date info
        max_days = 365

        if days_old < 0: 
            return 0.2 # future dates are suspicious , low score
        
        if days_old > max_days:
            return -0.2 # too old , not that credible source.

        score = 1 - (days_old/max_days) # newer content get high score
        score = max(min(score, 1),0.0)
        return score
    except Exception as e:
        print(f"Error calculating recency score: {e}")
        return 0.2  # Return a neutral score if date format error

# Scores for reputed source
trusted_domains = [
    "wikipedia.org", "stanford.edu", "mit.edu", "harvard.edu", "nature.com"
]
trusted_youtube_channels = [
    "Thordan Smash","Grrt","Marques Brownlee",
]

def source_reputation_score(source_url_or_channel, is_youtube=False, channel_name=None):
    try:
        if is_youtube and channel_name:
            for trusted_channel in trusted_youtube_channels:
                if trusted_channel.lower() in channel_name.lower():
                    return 1.0 # fully trusted
            return 0.5
        else:
            domain = urlparse(source_url_or_channel).netloc.lower() # get the domain name 
            for trusted_domain in trusted_domains:
                if trusted_domain in domain:
                    return 1.0 
            return 0.5
    except Exception as e:
        print(f"Error calculating source reputation: {e}")
        return 0.5  # Neutral score on error
    
# score for snippet richness ,
def richness_score(snippet_text, ideal_word_count=300):
    try:
        word_counts = len(snippet_text.split())
        richness = word_counts/ideal_word_count
        richness = min(richness, 1.0)
        return richness
    except Exception as e:
        print(f"Error calculating snippet richness: {e}")
        return 0.5  # Neutral score if error
    
def rank_context(query, snippets, weights = None):
    # the snippet should have the following structure
    '''[
    {
        "content": "",
        "source": "https://wiki" the url or channel name,
        "publish_date": "2023-12-01" if available,
        "is_youtube": False,
        "manual_bonus": 0.0 optional bonus
    },
    ]
    '''
    if weights is None:
        weights = {
            "cosine_similarity": 1,
            "recency": 0.3,
            "reputation": 0.5,
            "richness": 0.1,
            "manual_bonus": 1.0  # manual_bonus is added directly, not multiplied
        }
    
    documents = [snippet.get("content","") for snippet in snippets]
    bms_sim_scores = bm25_similarity(query, documents)
    ranked_snippets = []
    for idx, snippet in enumerate(snippets):
        try:
            content = snippet.get("content", "")
            source = snippet.get("source", "")
            publish_date = snippet.get("publish_date", None)
            is_youtube = snippet.get("is_youtube", False)
            manual_bonus = snippet.get("manual_bonus", 0.0)
            channel_name = snippet.get("channel","") if is_youtube else None

            # Compute score:
            # # cos_sim = cosine_similarity(query, content)
            bms_sim = bms_sim_scores[idx]
            reputation = source_reputation_score(source,is_youtube,channel_name)
            richness = richness_score(content)
            
            # removed richness cause youtube always has more richneess
            final_score = (
                weights["cosine_similarity"] * bms_sim +
                weights["reputation"] * reputation +
                weights["manual_bonus"] * manual_bonus
            )
            # Debugging: 
            # print("="*60)
            # print(f"Source: {source}")
            # print(f"BMS25 Similarity: {bms_sim:.4f} (weight {weights['cosine_similarity']})") 
            # print(f"Reputation Score: {reputation:.4f} (weight {weights['reputation']})")
            # # print(f"Richness Score: {richness:.4f} (weight {weights['richness']})")
            # print(f"Manual Bonus: {manual_bonus:.4f} (weight {weights['manual_bonus']})")
            # print(f"➡️ Final Combined Score: {final_score:.4f}")

            ranked_snippets.append({
                "snippet" : snippet,
                "score": final_score
            })
        except Exception as e:
            print(f"Error ranking snippet: {e}")
            continue    
    # sort based on score
    ranked_snippets.sort(key=lambda x:x["score"], reverse=True)

    return ranked_snippets
