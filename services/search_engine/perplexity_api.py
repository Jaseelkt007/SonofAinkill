import os
import requests
from dotenv import load_dotenv

load_dotenv()
PPL_API_KEY = os.getenv("PPL_API_KEY")

def perplexity_search(query: str, system_instruction: str = None, model: str = "sonar") -> str:
    """
    Send a query to Perplexity API and return the response.
    
    Args:
        query: The user's search query
        system_instruction: Optional instruction to prepend to the query
        model: Perplexity model to use (sonar, sonar-pro, sonar-reasoning)
        
    Returns:
        str: The formatted response from Perplexity with citations
    """
    url = "https://api.perplexity.ai/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {PPL_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Build the final query with instruction if provided
    if system_instruction:
        final_query = f"{system_instruction}\n\nUser query: {query}"
    else:
        final_query = query
    
    payload = {
        "model": model,  # Dynamic model selection based on query type
        "messages": [
            {
                "role": "system",
                "content": """You are a Discord bot assistant. Provide SHORT, CONCISE, and PRECISE answers.

CRITICAL RULES:
- Keep answers BRIEF
- Use bullet points for clarity
- Be direct and to the point
- Avoid long explanations or filler text
- Focus only on the most important information
- Skip introductions like "Here's what I found" or "According to sources"
- Just give the answer directly"""
            },
            {
                "role": "user",
                "content": final_query
            }
        ],
        "temperature": 0.2,
        "top_p": 0.9,
        "return_citations": True,
        "search_recency_filter": "month",
        "stream": False,
        "max_tokens": 750  # Limit response length for concise Discord answers
    }
    
    # Log which model is being used
    print(f" Using model: {model}")
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=15)
        
        if response.status_code != 200:
            print(f"Perplexity API error: {response.status_code} - {response.text}")
            return None
        
        data = response.json()
        
        # Extract the content from the response
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        
        # Extract citations if available
        citations = data.get("citations", [])
        
        # Format the response
        formatted_response = content.strip()
        
        # Add citations at the end if available (only the most relevant one)
        if citations:
            formatted_response += f"\n\n📎 **Source:** {citations[0]}"
        
        return formatted_response
        
    except requests.Timeout:
        print("Perplexity API timeout")
        return "Search timed out. Please try again."
    except Exception as e:
        print(f"Perplexity API exception: {e}")
        return None
