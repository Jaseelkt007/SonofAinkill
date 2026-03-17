import os
from dotenv import load_dotenv

load_dotenv()

# Configuration
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()  # Global default
PERSONAL_CHAT_PROVIDER = os.getenv("PERSONAL_CHAT_PROVIDER", "").lower()  # Personal chat override
GAMING_ASSISTANT_PROVIDER = os.getenv("GAMING_ASSISTANT_PROVIDER", "").lower()  # Gaming assistant override
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Lazy imports to avoid loading unnecessary dependencies
_genai = None
_openai_client = None

def _get_gemini():
    """Lazy load Gemini."""
    global _genai
    if _genai is None:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        _genai = genai
    return _genai

def _get_openai():
    """Lazy load OpenAI."""
    global _openai_client
    if _openai_client is None:
        from openai import OpenAI
        _openai_client = OpenAI(api_key=OPENAI_API_KEY)
    return _openai_client

def generate_content(prompt: str, model: str = None, feature: str = None) -> str:
    """
    Generate content using the configured LLM provider.
    
    Args:
        prompt: The prompt to send to the LLM
        model: Optional model name override
        feature: Feature name to determine provider (e.g., "personal_chat", "gaming_assistant")
        
    Returns:
        Generated text response
        
    Raises:
        Exception: If generation fails
    """
    # Determine which provider to use based on feature
    provider = LLM_PROVIDER  # Default
    
    if feature == "personal_chat" and PERSONAL_CHAT_PROVIDER:
        provider = PERSONAL_CHAT_PROVIDER
    elif feature == "gaming_assistant" and GAMING_ASSISTANT_PROVIDER:
        provider = GAMING_ASSISTANT_PROVIDER
    
    if provider == "openai":
        return _generate_openai(prompt, model)
    else:
        return _generate_gemini(prompt, model)

def _generate_gemini(prompt: str, model: str = "gemini-2.5-flash") -> str:
    """Generate content using Gemini."""
    genai = _get_gemini()
    model_name = model or 'gemini-2.5-flash'
    model_instance = genai.GenerativeModel(model_name=model_name)
    response = model_instance.generate_content(prompt)
    return response.text.strip()

def _generate_openai(prompt: str, model: str = "gpt-4o") -> str:
    """Generate content using OpenAI Responses API."""
    client = _get_openai()
     
    response = client.responses.create(
        model=model,  # Valid: gpt-4o, gpt-4o-mini, o1, o1-mini
        input=prompt,  # Simple string input (simpler than messages array)
        temperature=0.7,
        max_output_tokens=1000
    )
    return response.output_text.strip()

def analyze_image_with_query(image_url: str, query: str, provider: str = "openai") -> str:
    """
    Analyze an image with web search capability using either Gemini or OpenAI.
    
    Args:
        image_url: URL of the image to analyze
        query: User's question about the image
        provider: Provider to use ('gemini' or 'openai'). If None, uses LLM_PROVIDER
        
    Returns:
        Analysis result as text with citations
    """
    if provider == "openai":
        return _analyze_image_openai(image_url, query)
    else:
        return _analyze_image_gemini(image_url, query)

def _analyze_image_gemini(image_url: str, query: str, model: str = "gemini-2.5-flash") -> str:
    """Analyze image with Gemini Vision + Google Search grounding."""
    import requests
    from PIL import Image
    from io import BytesIO
    from google.generativeai.types import Tool, GoogleSearch
    
    try:
        genai = _get_gemini()
        
        # Download the image
        response = requests.get(image_url, timeout=10)
        response.raise_for_status()
        
        # Open image with PIL
        image = Image.open(BytesIO(response.content))
        
        # Configure grounding tool using typed objects
        grounding_tool = Tool(google_search=GoogleSearch())
        
        # Configure model with Google Search grounding tool
        model_instance = genai.GenerativeModel(
            model_name=model,
            tools=[grounding_tool]
        )
        
        # Create prompt with context
        prompt = f"""Analyze this image and answer the following question: {query}

Use web search to identify people, places, brands, or things in the image if needed. Be concise and direct. Provide factual information with sources when available."""
        
        # Generate content with image and grounding
        result = model_instance.generate_content([prompt, image])
        
        # Extract text response
        response_text = result.text.strip()
        
        # Try to add citations if available
        try:
            if hasattr(result, 'candidates') and result.candidates:
                candidate = result.candidates[0]
                if hasattr(candidate, 'grounding_metadata') and candidate.grounding_metadata:
                    chunks = candidate.grounding_metadata.grounding_chunks
                    if chunks:
                        # Add first source as citation
                        first_chunk = chunks[0]
                        if hasattr(first_chunk, 'web') and hasattr(first_chunk.web, 'uri'):
                            response_text += f"\n\n📎 **Source:** {first_chunk.web.uri}"
        except Exception as citation_error:
            print(f"Could not extract citations: {citation_error}")
        
        return response_text
        
    except Exception as e:
        print(f"Error in Gemini image analysis: {e}")
        return f"I couldn't analyze the image with Gemini. Error: {str(e)}"

def _analyze_image_openai(image_url: str, query: str, model: str = None) -> str:
    """Analyze image with OpenAI Vision + Web Search using Responses API."""
    try:
        client = _get_openai()
        
        # Use latest vision-capable model
        if model is None:
            model = "gpt-5-search-api"  # Latest stable GPT-4o snapshot with vision
        
        # Create prompt with context
        prompt = f"""Analyze this image and answer the following question: {query}

Use web search to identify people, places, brands, or things in the image if needed. Be concise and direct. Provide factual information with sources when available."""
        
        # Use Responses API with web_search tool and image
        response = client.responses.create(
            model=model,
            input=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": prompt},
                        {"type": "input_image", "image_url": image_url}
                    ]
                }
            ],
            tools=[{"type": "web_search"}]
        )
        
        # Extract text from response
        response_text = ""
        if hasattr(response, 'output') and response.output:
            for item in response.output:
                if hasattr(item, 'content') and item.content:
                    for content_item in item.content:
                        if hasattr(content_item, 'text'):
                            response_text += content_item.text
                        
                        # Extract citations from annotations
                        if hasattr(content_item, 'annotations') and content_item.annotations:
                            citations = []
                            for annotation in content_item.annotations:
                                if hasattr(annotation, 'type') and annotation.type == 'url_citation':
                                    if hasattr(annotation, 'url'):
                                        citations.append(annotation.url)
                            
                            # Add first citation if available
                            if citations and not any("📎 **Source:**" in response_text for _ in [1]):
                                response_text += f"\n\n📎 **Source:** {citations[0]}"
        
        return response_text.strip() if response_text else "No response generated."
        
    except Exception as e:
        print(f"Error in OpenAI image analysis: {e}")
        return f"I couldn't analyze the image , i am sorry man!!"

def get_provider_info() -> dict:
    """Get information about the current LLM provider."""
    return {
        "provider": LLM_PROVIDER,
        "gemini_configured": bool(GEMINI_API_KEY),
        "openai_configured": bool(OPENAI_API_KEY)
    }
