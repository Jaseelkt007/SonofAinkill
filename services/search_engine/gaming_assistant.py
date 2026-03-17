from services.search_engine.search_router import classify_query
from services.search_engine.perplexity_api import perplexity_search
from services.llm_service import generate_content

def ask_question(query: str) -> str:
    query = query.strip('"').strip()
    
    # Handle casual conversation (no web search needed)
    casual_keywords = ["hi", "hello", "hey", "how are you", "what's up", "who are you", "what are you"]
    query_lower = query.lower().strip()
    if query_lower in casual_keywords:
        return "Hi, How can I help you today?"
    
    # Classify query for safety and routing
    plan = classify_query(query)
    
    # Block unsafe queries
    if not plan.safe:
        if plan.label == "nsfw_block":
            return "Nice try, don't try again 🚫"
        elif plan.label == "violence_block":
            return "I can't help with that. If you're struggling, please reach out to a mental health professional."
        elif plan.label == "illegal_block":
            return "I can't assist with illegal activities."
        else:
            return "I can't process that request."
    
    # Send to Perplexity with instruction and model from RoutePlan
    response = perplexity_search(query, plan.instruction, plan.model)
    
    if response:
        # Clean up response formatting
        response = response.replace("\n\n\n", "\n\n").strip()
        return response[:1900]  # Discord message limit safety
    else:
        return "Sorry, I couldn't find relevant information right now. Try rephrasing your question."
